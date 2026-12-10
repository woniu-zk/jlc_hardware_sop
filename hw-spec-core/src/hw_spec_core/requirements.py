"""Track each sourced obligation through to the design rule that checks it."""

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .models import (
    BootStrap,
    Decoupling,
    PcbConstraint,
    PcbConstraints,
    RequirementRule,
)
from .phase0 import DatasheetPart
from .report import digest

if TYPE_CHECKING:
    from .lint import Circuit

ESP32_VARIANT = "esp32-s3-wroom-1-n16r8"


@dataclass(frozen=True)
class SourceRequirement:
    id: str
    ref: str
    kind: str
    target: str
    source: str
    pin: str | None = None
    rail_pins: frozenset[str] = frozenset()
    purpose: str | None = None
    minimum_region_mm: tuple[int, int] | None = None
    optional: bool = False
    inapplicable_reason: str | None = None

    @property
    def topic(self) -> str:
        return "pcb" if self.kind in {"cutout", "antenna_keepout"} else self.kind

    @property
    def match_by_target(self) -> bool:
        return self.inapplicable_reason is None and (self.pin is not None or self.kind == "antenna_keepout")

    def matches(self, kind: str, refs: set[str], rule: RequirementRule) -> bool:
        if self.kind != kind or self.ref not in refs:
            return False
        if isinstance(rule, BootStrap) and self.pin is not None:
            return rule.pin.pin == self.pin
        if isinstance(rule, Decoupling):
            if self.pin is not None:
                return (rule.purpose == self.purpose
                        and any(pin.ref == self.ref and pin.pin == self.pin for pin in rule.pins))
            if self.rail_pins:
                return any(pin.ref == self.ref and pin.pin in self.rail_pins for pin in rule.pins)
        return True

    def meets_region(self, rule: RequirementRule) -> bool:
        if self.minimum_region_mm is not None and isinstance(rule, PcbConstraint):
            region = rule.antenna_keepout
            width, depth = self.minimum_region_mm
            return region is not None and region.width_mm >= width and region.depth_mm >= depth
        return True


def source_requirements(ref: str, part: DatasheetPart) -> list[SourceRequirement]:
    result = []
    variant = part.manifest.get("selected_variant") or part.manifest["part_number"]
    esp32 = variant.casefold() == ESP32_VARIANT

    def add(kind: str, target: str, pointer: str, evidence, **details):
        document = "pcb_spec.json" if kind in {"cutout", "antenna_keepout"} else "schematic_spec.json"
        identity = json.dumps([part.slug, pointer, evidence, target], sort_keys=True, ensure_ascii=False)
        requirement_id = f"{ref}/{kind}/{digest(identity.encode('utf-8'))[:16]}"
        result.append(SourceRequirement(requirement_id, ref, kind, target,
                                        part.source(f"spec/{document}#{pointer}"), **details))

    for index, note in enumerate(part.schematic.get("strapping_and_boot_pins", [])):
        text = note["text"]
        pointer = f"/strapping_and_boot_pins/{index}"
        if esp32 and "GPIO0 (Pin 27" in text and "GPIO46 (Pin 16" in text:
            add("boot", "GPIO0 reset sampling (pin 27)", pointer, note, pin="27")
            add("boot", "GPIO46 reset sampling (pin 16)", pointer, note, pin="16")
        elif esp32 and "GPIO45 (Pin 26" in text and "eFuse" in text and "不受 GPIO45" in text:
            add("boot", "GPIO45 VDD_SPI selection (pin 26)", pointer, note, pin="26",
                inapplicable_reason="The verified N16R8 variant fixes VDD_SPI with its factory eFuse.")
        elif esp32 and "GPIO3 (Pin 15" in text and "EFUSE_STRAP_JTAG_SEL" in text:
            add("boot", "GPIO3 JTAG selection (pin 15)", pointer, note, pin="15", optional=True)
        else:
            add("boot", text, pointer, note, optional=True)

    for index, rail in enumerate(part.schematic.get("power_rails", [])):
        requirement = (rail.get("decoupling_requirement") or "").strip()
        if not requirement:
            continue
        pointer = f"/power_rails/{index}/decoupling_requirement"
        if esp32 and "Pin 2" in requirement and "0.1 µF" in requirement and "22 µF" in requirement:
            add("decoupling", "3V3 pin 2 bulk decoupling", pointer, rail, pin="2", purpose="bulk")
            add("decoupling", "3V3 pin 2 high-frequency decoupling", pointer, rail, pin="2", purpose="high_frequency")
        else:
            name = rail["rail_name"]
            label = name.split("(", 1)[0].strip().casefold()
            pins = frozenset(pin["pin_number"] for pin in part.pin_spec["pins"]
                             if pin["io_type"] == "Power" and label in {
                                 (pin.get(field) or "").strip().casefold() for field in ("pin_name", "power_domain")
                             })
            add("decoupling", name, pointer, rail, rail_pins=pins)

    for index, interface in enumerate(part.schematic.get("interfaces", [])):
        name = interface["interface_name"]
        if re.search(r"i[²2]c|\btwi\b", name, re.IGNORECASE):
            add("i2c", name, f"/interfaces/{index}", interface, optional=True)

    for index, cutout in enumerate(part.pcb.get("pcb_cutouts_and_holes", [])):
        text = cutout["text"]
        reason = None
        if "NOT PCB HOLE" in text.upper():
            reason = "The verified note describes a component aperture rather than a hole in the PCB."
        add("cutout", text, f"/pcb_cutouts_and_holes/{index}", cutout, inapplicable_reason=reason)
    if (part.pcb.get("dfm_facts") or {}).get("antenna_keepout_required"):
        if esp32:
            for index, note in enumerate(part.pcb.get("keepout_and_mechanical_clearance", [])):
                if "18.0 mm × 6.0 mm" in note["text"]:
                    add("antenna_keepout", "18 × 6 mm module antenna region",
                        f"/keepout_and_mechanical_clearance/{index}", note, minimum_region_mm=(18, 6))
                    break
            else:
                add("antenna_keepout", "Module antenna region", "/dfm_facts/antenna_keepout_required", True,
                    minimum_region_mm=(18, 6))
        else:
            add("antenna_keepout", "Module antenna region", "/dfm_facts/antenna_keepout_required", True)
    return result


def check_source_coverage(circuit: "Circuit", pcb: PcbConstraints, valid_rules: set[int]) -> list[dict]:
    spec, report = circuit.spec, circuit.report
    requirements = {item.id: item for ref, part in circuit.parts.items() if part and circuit.fitted(ref)
                    for item in source_requirements(ref, part)}
    rules = [
        *(("boot", {rule.pin.ref}, rule) for rule in spec.boot_straps),
        *(("decoupling", {pin.ref for pin in rule.pins}, rule) for rule in spec.decoupling),
        *(("i2c", {rule.ref}, rule) for segment in spec.i2c_segments for rule in segment.devices),
        *((f"pcb_{rule.kind}" if rule.kind == "decoupling" else rule.kind, set(rule.refs), rule)
          for rule in pcb.constraints),
    ]
    attached = defaultdict(list)
    for kind, refs, rule in rules:
        for requirement_id in set(rule.requirement_ids):
            if requirement_id in requirements:
                attached[requirement_id].append((kind, refs, rule))
            else:
                report.add("SRC_REQUIREMENT_UNKNOWN", "error", requirement_id, "Unknown or changed source requirement", rule.source)

    waivers = defaultdict(list)
    for review in spec.reviewed_not_applicable:
        requirement = requirements.get(review.requirement_id)
        if review.requirement_id is None:
            report.add("SRC_REVIEW_ID_MISSING", "incomplete", review.ref,
                       "Use the individual requirement ID from the lint report", review.source)
        elif requirement is None or (review.ref, review.topic) != (requirement.ref, requirement.topic):
            report.add("SRC_REVIEW_ID", "error", review.requirement_id,
                       "Review must identify a current requirement for this component and topic", review.source)
        else:
            waivers[requirement.id].append(review)

    coverage = []
    for requirement in requirements.values():
        candidates = attached[requirement.id]
        if requirement.match_by_target:
            candidates.extend((kind, refs, rule) for kind, refs, rule in rules
                              if not rule.requirement_ids and requirement.matches(kind, refs, rule))
        reviews = waivers[requirement.id]
        entry = {"id": requirement.id, "ref": requirement.ref, "topic": requirement.topic,
                 "kind": requirement.kind, "target": requirement.target, "source": requirement.source}
        pins = [requirement.pin] if requirement.pin is not None else sorted(requirement.rail_pins)
        if pins:
            entry["pins"] = pins
        if requirement.purpose:
            entry["purpose"] = requirement.purpose
        if requirement.inapplicable_reason and not candidates and not reviews:
            entry.update(status="not_applicable", reason=requirement.inapplicable_reason)
        elif reviews and len(reviews) == 1 and requirement.optional and not candidates:
            entry.update(status="not_applicable", reason=reviews[0].reason, review_source=reviews[0].source)
        elif requirement.inapplicable_reason or reviews or any(
                not requirement.matches(kind, refs, rule) or not requirement.meets_region(rule)
                or id(rule) not in valid_rules for kind, refs, rule in candidates):
            entry["status"] = "conflict"
            report.add("SRC_INTENT_CONFLICT", "error", requirement.id,
                       f"Design rule or review conflicts with {requirement.target}", requirement.source)
        elif candidates:
            entry.update(status="passed", rule_sources=sorted({rule.source for _, _, rule in candidates}))
        else:
            entry["status"] = "missing"
            report.add("SRC_INTENT_UNREVIEWED", "incomplete", requirement.id,
                       f"Missing checked design rule for {requirement.target}", requirement.source)
        coverage.append(entry)
    return coverage
