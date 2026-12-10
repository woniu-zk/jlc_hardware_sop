"""Read portable Phase 0 v3 artifacts without importing the extractor."""

from dataclasses import dataclass
from pathlib import Path

from .models import Component, PinFact
from .report import Report, read_json

PIN_ROLES = {
    "Power": "power", "Ground": "ground", "Input": "input", "Output": "output",
    "Bidirectional": "bidirectional", "NC": "nc", "ThermalPad": "thermal", "Passive": "passive",
}
PIN_ACTIONS = {"must_leave_floating": "nc", "see_note": "review"}
TIE_ACTIONS = {"tie_to_gnd": "ground", "tie_to_vdd": "supply"}
DEFAULT_PIN_DISPOSITIONS = {"nc": "nc", "ground": "ground", "power": "supply", "thermal": "connect"}

# Resolve board-dependent Phase 0 notes using the verified variant and physical pin.
# Apply a policy only when the source action and supporting note still match.
PIN_POLICIES = {
    "tp4056-42-esop8": {
        "1": ("tie_to_gnd", "temperature monitoring is NOT used", "signal", "ground"),
        "6": ("tie_to_gnd", "If status indication is unused", "signal", "ground"),
        "7": ("tie_to_gnd", "If status indication is unused", "signal", "ground"),
        "8": ("tie_to_vdd", "or drive with TTL/CMOS logic", "signal", "supply"),
        "EP": ("tie_to_gnd", "Connect to GND copper plane", "ground", None),
    },
    "esp32-s3-wroom-1-n16r8": {"41": ("tie_to_gnd", "EPAD 可以不焊接到底板", "ground", "nc")},
}


def same_identity(first: str, second: str) -> bool:
    return first.strip().casefold() == second.strip().casefold()


@dataclass(frozen=True)
class DatasheetPart:
    slug: str
    manifest: dict
    pin_spec: dict
    schematic: dict
    pcb: dict

    def source(self, path: str) -> str:
        return f"extracted/{self.slug}/{path}"

    def pins(self) -> list[PinFact]:
        facts = []
        variant = self.manifest.get("selected_variant") or self.manifest["part_number"]
        policies = PIN_POLICIES.get(variant.casefold(), {})
        for pin in self.pin_spec["pins"]:
            role = PIN_ROLES.get(pin["io_type"], "other")
            default = DEFAULT_PIN_DISPOSITIONS.get(role, "either")
            raw_action = pin.get("unconnected_action")
            policy = policies.get(pin["pin_number"])
            unused = None
            if policy and raw_action == policy[0] and policy[1] in (pin.get("schematic_note") or ""):
                _, _, action, unused = policy
            elif raw_action in TIE_ACTIONS:
                target = TIE_ACTIONS[raw_action]
                action = target if default == target else "review"
            else:
                action = PIN_ACTIONS.get(raw_action, default)
            source = self.source("spec/pins.json")
            if pin.get("source_page") is not None:
                source += f"#p{pin['source_page']}"
            facts.append(PinFact(pin=pin["pin_number"], role=role, disposition=action,
                                 unused_disposition=unused, source=source))
        return facts


class Phase0:
    def __init__(self, root: Path | None, report: Report):
        self.root = root.resolve() if root else None
        self.report = report
        self.index: dict = {}
        self.parts: dict[str, DatasheetPart] = {}
        if self.root is not None:
            self.index = self.read("project_index.json")[0]
            for field in ("parts", "by_designator", "by_lcsc_id"):
                if not isinstance(self.index.get(field), dict):
                    raise ValueError(f"invalid Phase 0 project index field {field!r}")

    def read(self, relative: str) -> tuple[dict, str]:
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError(f"Phase 0 artifact leaves extracted root: {relative}")
        result, checksum = read_json(path)
        if not isinstance(result, dict) or result.get("schema_version") != "3.0":
            raise ValueError(f"expected Phase 0 schema v3.0 in {relative}")
        self.report.inputs[f"extracted/{relative}"] = checksum
        return result, checksum

    def resolve(self, component: Component) -> DatasheetPart | None:
        explicit = component.part_slug
        if self.root is None:
            if explicit:
                self.report.add("SRC_MISSING", "incomplete", component.ref, "Pass --extracted to resolve part_slug")
            return None

        parts = self.index["parts"]
        by_code = self.index["by_lcsc_id"].get(component.lcsc_id, {})
        by_ref = self.index["by_designator"].get(component.ref, {})
        slug = explicit or by_code.get("part_slug")
        if slug is None and by_ref:
            ref_slug = by_ref.get("part_slug")
            ref_entry = parts.get(ref_slug, {})
            known_models = (ref_entry.get("part_number"), ref_entry.get("selected_variant"))
            if not component.pinout or any(model and same_identity(model, component.mpn) for model in known_models):
                slug = ref_slug
        if slug is None:
            return None
        entry = parts.get(slug, {})
        if entry.get("status") != "verified":
            self.report.add("SRC_UNVERIFIED", "incomplete", component.ref, f"No verified Phase 0 entry for {slug}",
                            "extracted/project_index.json")
            return None
        if any(char in slug for char in "/\\:") or slug in {".", ".."}:
            raise ValueError(f"invalid Phase 0 part_slug: {slug}")

        if slug not in self.parts:
            try:
                part = self.load_part(slug)
            except FileNotFoundError:
                self.report.add("SRC_MISSING", "incomplete", component.ref, f"Missing Phase 0 files for {slug}",
                                "extracted/project_index.json")
                return None
            if part is None:
                self.report.add("SRC_CHANGED", "incomplete", component.ref, f"Phase 0 files do not match the manifest for {slug}",
                                f"extracted/{slug}/manifest.json")
                return None
            self.parts[slug] = part

        part = self.parts[slug]
        manifest = part.manifest
        expected_mpn = manifest["part_number"]
        variant = manifest.get("selected_variant")
        if (not same_identity(expected_mpn, component.mpn)
                and not (variant and same_identity(variant, component.mpn))):
            self.report.add("SRC_MPN", "error", component.ref, f"Phase 0 MPN is {expected_mpn}, design declares {component.mpn}",
                            part.source("manifest.json"))
            return None
        if component.variant and not same_identity(component.variant, variant or expected_mpn):
            self.report.add("SRC_VARIANT", "error", component.ref, f"Phase 0 variant is {variant or expected_mpn}",
                            part.source("manifest.json"))
            return None
        if variant and not component.variant and not same_identity(variant, component.mpn):
            self.report.add("SRC_VARIANT", "incomplete", component.ref, f"Declare selected variant {variant}",
                            part.source("manifest.json"))
        code = manifest.get("lcsc_id")
        if code and component.lcsc_id and code != component.lcsc_id:
            self.report.add("SRC_LCSC_ID", "error", component.ref, f"Phase 0 C number is {code}", part.source("manifest.json"))
            return None
        return part

    def load_part(self, slug: str) -> DatasheetPart | None:
        manifest, _ = self.read(f"{slug}/manifest.json")
        hashes = manifest.get("spec_hashes", {})
        if manifest.get("status") != "verified" or not isinstance(hashes, dict):
            return None
        documents = []
        for relative in ("spec/pins.json", "spec/schematic_spec.json", "spec/pcb_spec.json"):
            value, checksum = self.read(f"{slug}/{relative}")
            if checksum != hashes.get(relative):
                return None
            documents.append(value)
        return DatasheetPart(slug, manifest, *documents)
