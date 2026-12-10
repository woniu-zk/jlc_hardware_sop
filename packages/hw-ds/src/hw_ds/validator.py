"""Deterministic two-tier validation gates (E01-E12 Errors, W01-W11 Warnings)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from hw_ds import SCHEMA_VERSION
from hw_ds.pua_normalize import find_pua_or_unmapped
from hw_ds.schemas import FiguresNotesFile, PinoutResult, PcbSpec, SchematicSpec, SourcedNote

SPEC_RELATIVE_FILES: tuple[str, ...] = (
    "spec/pins.json",
    "spec/schematic_spec.json",
    "spec/pcb_spec.json",
    "spec/figures.json",
)
GUIDE_RELATIVE_FILES: tuple[str, ...] = (
    "guides/pins.csv",
    "guides/schematic_guide.md",
    "guides/pcb_guide.md",
)

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MERGED_PIN_DELIM_RE = re.compile(r"[,/\s]")
NUMERIC_PIN_RANGE_RE = re.compile(r"^\d+\s*[-~–—]\s*\d+$")
IMPERIAL_UNIT_RE = re.compile(r"\b(mil|mils|inch|inches|in)\b", re.IGNORECASE)
FILENAME_PART_DECORATION_RE = re.compile(r"(?:^[A-Z]{1,4}\d+(?:-[A-Z]{0,4}\d+)?_|_C\d{4,}$)")
CONCRETE_LOCATION_RE = re.compile(
    r"(?:p\.?\s*\d+|page\s*\d+|§\s*\d+|sec(?:tion)?\.?\s*\d+|table\s*\d+|fig(?:ure)?\.?\s*\d+|sheet[:\s]|表\s*\d+|图\s*\d+|第\s*\d+\s*页|line\s*\d+)",
    re.IGNORECASE,
)
_THOUSANDS_COMMA_RE = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_PM_NUM_RE = re.compile(r"(?:±|\+\s*/\s*-)\s*(\d+(?:\.\d+)?|\.\d+)")
_SIGNED_NUM_RE = re.compile(r"([+-])?\s*(\d+(?:\.\d+)?|\.\d+)")
_STRICT_DEVICE_CLASSES = {"ic", "module"}


def _normalize_numeric_text(text: str) -> str:
    s = text.replace("−", "-").replace("–", "-").replace("—", "-").replace("－", "-")
    return _THOUSANDS_COMMA_RE.sub("", s)


def _parse_decimal(num_str: str) -> Decimal | None:
    try:
        return Decimal(num_str)
    except InvalidOperation:
        return None


def _is_range_dash(norm: str, match_start: int, matched_text: str) -> bool:
    if not matched_text.startswith("-"):
        return False
    if match_start > 0 and norm[match_start - 1].isdigit():
        return True
    prefix_stripped = norm[:match_start].rstrip()
    if prefix_stripped and prefix_stripped[-1].isdigit() and len(matched_text) > 1 and matched_text[1].isspace():
        return True
    return False


def _extract_corpus_numbers(text: str) -> set[tuple[str, Decimal]]:
    """Extract normalized (sign, Decimal) pairs from a datasheet page corpus."""
    norm = _normalize_numeric_text(text)
    nums: set[tuple[str, Decimal]] = set()
    for pm in _PM_NUM_RE.finditer(norm):
        dec = _parse_decimal(pm.group(1))
        if dec is not None:
            nums.add(("+", dec))
            nums.add(("-", dec))
    for m in _SIGNED_NUM_RE.finditer(norm):
        sign_ch, digits = m.group(1), m.group(2)
        dec = _parse_decimal(digits)
        if dec is None:
            continue
        if sign_ch == "-" and not _is_range_dash(norm, m.start(), m.group(0)):
            nums.add(("-", dec))
        else:
            nums.add(("+", dec))
    return nums


def _extract_field_numbers(val: str) -> list[tuple[str, Decimal]]:
    """Extract normalized (sign, Decimal) tokens from a single extracted JSON field."""
    if not val or not val.strip():
        return []
    norm = _normalize_numeric_text(val)
    # Strip ± so ±0.10 checks magnitude 0.10 cleanly
    norm_no_pm = norm.replace("±", " ")
    out: list[tuple[str, Decimal]] = []
    for m in _SIGNED_NUM_RE.finditer(norm_no_pm):
        sign_ch, digits = m.group(1), m.group(2)
        dec = _parse_decimal(digits)
        if dec is None:
            continue
        if sign_ch == "-" and not _is_range_dash(norm_no_pm, m.start(), m.group(0)):
            out.append(("-", dec))
        else:
            out.append(("+", dec))
    return out


def _find_missing_items(missing_items: list[Any], *field_names: str) -> list[Any]:
    targets = {f.lower() for f in field_names}
    return [m for m in missing_items if getattr(m, "field", "").strip().lower() in targets]


@dataclass
class ValidationIssue:
    code: str
    severity: str  # "ERROR" | "WARNING"
    message: str
    fix_hint: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "fix_hint": self.fix_hint,
        }


@dataclass
class ValidationReport:
    pins: PinoutResult | None = None
    schematic: SchematicSpec | None = None
    pcb: PcbSpec | None = None
    figures: FiguresNotesFile | None = None
    errors: list[ValidationIssue] = field(default_factory=list)
    warnings: list[ValidationIssue] = field(default_factory=list)
    inspect_data: dict[str, Any] = field(default_factory=dict)
    rendered_pages: list[dict[str, Any]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


@dataclass
class SyncCheckResult:
    ok: bool
    reason: str = "ok"
    drift_files: list[dict[str, str]] = field(default_factory=list)
    manifest: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "reason": self.reason,
            "drift_files": list(self.drift_files),
        }


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_part_sync(part_dir: Path) -> SyncCheckResult:
    """Verify dual-track SHA-256 integrity between manifest.json, spec/*, and guides/*."""
    manifest_path = part_dir / "manifest.json"
    if not manifest_path.exists() or not manifest_path.is_file():
        return SyncCheckResult(
            ok=False,
            reason="missing_manifest",
            drift_files=[{"file": "manifest.json", "reason": "missing"}],
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("manifest.json root is not an object")
    except Exception:
        return SyncCheckResult(
            ok=False,
            reason="invalid_manifest",
            drift_files=[{"file": "manifest.json", "reason": "invalid_json"}],
        )

    sv = str(manifest.get("schema_version", "") or "")
    if sv != SCHEMA_VERSION:
        return SyncCheckResult(
            ok=False,
            reason="schema_version_mismatch",
            drift_files=[{"file": "manifest.json", "reason": f"schema_version_mismatch:{sv}"}],
            manifest=manifest,
        )

    status = str(manifest.get("status", "") or "")
    if status != "verified":
        return SyncCheckResult(
            ok=False,
            reason=f"status_{status or 'unverified'}",
            drift_files=[],
            manifest=manifest,
        )

    spec_hashes = manifest.get("spec_hashes")
    guide_hashes = manifest.get("guide_hashes")
    if not isinstance(spec_hashes, dict):
        spec_hashes = {}
    if not isinstance(guide_hashes, dict):
        guide_hashes = {}

    drift: list[dict[str, str]] = []

    def _check_group(required_rels: tuple[str, ...], recorded: dict[str, Any]) -> None:
        checked: set[str] = set()
        for rel in list(required_rels) + [k for k in recorded.keys() if k not in required_rels]:
            if rel in checked:
                continue
            checked.add(rel)
            expected_hash = str(recorded.get(rel, "") or "").strip()
            fpath = part_dir / rel
            if not fpath.exists() or not fpath.is_file():
                drift.append({"file": rel, "reason": "missing"})
                continue
            if not expected_hash:
                drift.append({"file": rel, "reason": "hash_missing_in_manifest"})
                continue
            actual_hash = _file_sha256(fpath)
            if actual_hash != expected_hash:
                drift.append({"file": rel, "reason": "hash_mismatch"})

    _check_group(SPEC_RELATIVE_FILES, spec_hashes)
    _check_group(GUIDE_RELATIVE_FILES, guide_hashes)

    if drift:
        return SyncCheckResult(
            ok=False,
            reason="stale_guides",
            drift_files=drift,
            manifest=manifest,
        )
    return SyncCheckResult(ok=True, reason="ok", drift_files=[], manifest=manifest)


def _collect_strings(obj: Any, path: str = "") -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(obj, str):
        out.append((path, obj))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            out.extend(_collect_strings(v, f"{path}.{k}" if path else str(k)))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            out.extend(_collect_strings(item, f"{path}[{idx}]"))
    return out


def _collect_source_pages(obj: Any) -> set[int]:
    pages: set[int] = set()
    if isinstance(obj, dict):
        sp = obj.get("source_page")
        if isinstance(sp, int) and sp > 0:
            pages.add(sp)
        for v in obj.values():
            pages.update(_collect_source_pages(v))
    elif isinstance(obj, list):
        for item in obj:
            pages.update(_collect_source_pages(item))
    return pages


def _has_missing_field(missing_items: list[Any], *field_names: str) -> bool:
    targets = {f.lower() for f in field_names}
    return any(getattr(m, "field", "").strip().lower() in targets for m in missing_items)


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_part_dir(part_dir: Path) -> ValidationReport:
    """Validate the 4 Schema v3 JSON files in part_dir/spec/ and _work/ evidence."""
    report = ValidationReport()

    work_dir = part_dir / "_work"
    inspect_path = work_dir / "inspect.json"
    rendered_path = work_dir / "rendered_pages.json"
    if inspect_path.exists():
        report.inspect_data = _load_json(inspect_path)
    if rendered_path.exists():
        report.rendered_pages = _load_json(rendered_path)

    spec_dir = part_dir / "spec"
    required_files = {
        "pins": spec_dir / "pins.json",
        "schematic": spec_dir / "schematic_spec.json",
        "pcb": spec_dir / "pcb_spec.json",
        "figures": spec_dir / "figures.json",
    }

    raw_data: dict[str, Any] = {}
    for key, fpath in required_files.items():
        rel_name = f"spec/{fpath.name}"
        if not fpath.exists():
            report.errors.append(
                ValidationIssue(
                    code="E00_MISSING_FILE",
                    severity="ERROR",
                    message=f"Required file missing: {rel_name}",
                    fix_hint=f"Write valid Schema v3 JSON to {rel_name}",
                )
            )
            continue
        try:
            raw_data[key] = _load_json(fpath)
        except Exception as exc:
            report.errors.append(
                ValidationIssue(
                    code="E00_INVALID_JSON",
                    severity="ERROR",
                    message=f"Invalid JSON in {rel_name}: {exc}",
                    fix_hint=f"Fix JSON syntax in {rel_name}",
                )
            )

    if len(raw_data) < 4:
        return report

    # Normalize spec/figures.json if root is a list
    fig_raw = raw_data["figures"]
    if isinstance(fig_raw, list):
        fig_raw = {"figures": fig_raw}

    # Pydantic v2 validation
    try:
        report.pins = PinoutResult.model_validate(raw_data["pins"])
    except ValidationError as exc:
        report.errors.append(
            ValidationIssue("E00_SCHEMA_PINS", "ERROR", f"spec/pins.json schema error: {exc}")
        )
    try:
        report.schematic = SchematicSpec.model_validate(raw_data["schematic"])
    except ValidationError as exc:
        report.errors.append(
            ValidationIssue("E00_SCHEMA_SCHEMATIC", "ERROR", f"spec/schematic_spec.json schema error: {exc}")
        )
    try:
        report.pcb = PcbSpec.model_validate(raw_data["pcb"])
    except ValidationError as exc:
        report.errors.append(
            ValidationIssue("E00_SCHEMA_PCB", "ERROR", f"spec/pcb_spec.json schema error: {exc}")
        )
    try:
        report.figures = FiguresNotesFile.model_validate(fig_raw)
    except ValidationError as exc:
        report.errors.append(
            ValidationIssue("E00_SCHEMA_FIGURES", "ERROR", f"spec/figures.json schema error: {exc}")
        )

    # E03_NO_PUA_GARBAGE (run on raw JSON regardless of Pydantic errors)
    for key, obj in raw_data.items():
        for jpath, text_val in _collect_strings(obj, key):
            hits = find_pua_or_unmapped(text_val)
            if hits:
                report.errors.append(
                    ValidationIssue(
                        code="E03_NO_PUA_GARBAGE",
                        severity="ERROR",
                        message=f"PUA/unmapped glyph {hits[:3]} found at {jpath}",
                        fix_hint="Replace with verified symbol from visually inspected page PNG",
                    )
                )

    if not (report.pins and report.schematic and report.pcb and report.figures):
        return report

    pins = report.pins
    sch = report.schematic
    pcb = report.pcb
    figs = report.figures

    # E01_PROVENANCE (expanded coverage + page range + concrete source_location)
    total_pages = int(report.inspect_data.get("total_pages", 0) or 0)

    def _check_prov(items: list[Any], label: str) -> None:
        for idx, item in enumerate(items):
            if not hasattr(item, "source_page") and not hasattr(item, "source_location"):
                continue
            sp = getattr(item, "source_page", None)
            sl = (getattr(item, "source_location", "") or "").strip()
            if sp is not None:
                if sp < 1 or (total_pages > 0 and sp > total_pages):
                    report.errors.append(
                        ValidationIssue(
                            code="E01_PROVENANCE",
                            severity="ERROR",
                            message=f"{label}[{idx}] source_page={sp} is out of range (1..{total_pages})",
                            fix_hint=f"Set source_page between 1 and {total_pages}",
                        )
                    )
            elif not sl:
                report.errors.append(
                    ValidationIssue(
                        code="E01_PROVENANCE",
                        severity="ERROR",
                        message=f"{label}[{idx}] missing both source_page and source_location",
                        fix_hint="Provide source_page (1-indexed) or concrete source_location (e.g. 'p.5 §6.2')",
                    )
                )
            elif not CONCRETE_LOCATION_RE.search(sl):
                report.errors.append(
                    ValidationIssue(
                        code="E01_PROVENANCE",
                        severity="ERROR",
                        message=f"{label}[{idx}] source_location '{sl}' lacks a concrete page/section/table/figure locator",
                        fix_hint="Provide source_page (1-indexed) or a concrete locator like 'p.5 §6.2' / 'Table 3' / 'sheet:Pins'",
                    )
                )

    _check_prov(pins.pins, "pins.pins")
    _check_prov(sch.power_rails, "schematic.power_rails")
    _check_prov(sch.absolute_maximum_ratings, "schematic.absolute_maximum_ratings")
    _check_prov(sch.key_electrical_characteristics, "schematic.key_electrical_characteristics")
    _check_prov(sch.thermal_parameters, "schematic.thermal_parameters")
    _check_prov(sch.design_formulas, "schematic.design_formulas")
    _check_prov(sch.external_components, "schematic.external_components")
    _check_prov(sch.interfaces, "schematic.interfaces")
    _check_prov(sch.schematic_rules, "schematic.schematic_rules")
    _check_prov(pcb.dimensions, "pcb.dimensions")
    _check_prov(pcb.pcb_layout_rules, "pcb.pcb_layout_rules")
    if pcb.dfm_facts is not None and (pcb.dfm_facts.source_page is not None or pcb.dfm_facts.source_location.strip()):
        _check_prov([pcb.dfm_facts], "pcb.dfm_facts")
    for note_label, note_list in (
        ("pins.notes", pins.notes),
        ("schematic.power_sequence", sch.power_sequence),
        ("schematic.strapping_and_boot_pins", sch.strapping_and_boot_pins),
        ("schematic.unused_pin_handling", sch.unused_pin_handling),
        ("pcb.pcb_cutouts_and_holes", pcb.pcb_cutouts_and_holes),
        ("pcb.land_pattern_and_pad_notes", pcb.land_pattern_and_pad_notes),
        ("pcb.stencil_and_solder_mask_notes", pcb.stencil_and_solder_mask_notes),
        ("pcb.thermal_and_via_requirements", pcb.thermal_and_via_requirements),
        ("pcb.high_speed_or_impedance_rules", pcb.high_speed_or_impedance_rules),
        ("pcb.keepout_and_mechanical_clearance", pcb.keepout_and_mechanical_clearance),
        ("pcb.lceda_footprint_verify_points", pcb.lceda_footprint_verify_points),
        ("pcb.soldering_and_msl_notes", pcb.soldering_and_msl_notes),
    ):
        sourced_only = [n for n in note_list if isinstance(n, SourcedNote)]
        if sourced_only:
            _check_prov(sourced_only, note_label)

    # E02_PIN_INTEGRITY
    if not pins.pins:
        report.errors.append(
            ValidationIssue("E02_PIN_INTEGRITY", "ERROR", "pins list cannot be empty")
        )
    if pins.pin_count != len(pins.pins):
        report.errors.append(
            ValidationIssue(
                "E02_PIN_INTEGRITY",
                "ERROR",
                f"pin_count ({pins.pin_count}) != len(pins) ({len(pins.pins)})",
                fix_hint="Set pin_count equal to actual number of entries in pins",
            )
        )

    seen_pins: set[str] = set()
    thermal_pad_count = 0
    numeric_pins: list[int] = []
    for p in pins.pins:
        pn = p.pin_number.strip()
        if not pn:
            report.errors.append(
                ValidationIssue("E02_PIN_INTEGRITY", "ERROR", "Empty pin_number found")
            )
            continue
        if MERGED_PIN_DELIM_RE.search(pn) or NUMERIC_PIN_RANGE_RE.match(pn):
            report.errors.append(
                ValidationIssue(
                    "E02_PIN_INTEGRITY",
                    "ERROR",
                    f"Merged/range pin_number '{pn}' is forbidden; split into individual PinEntry rows",
                )
            )
        if pn in seen_pins:
            report.errors.append(
                ValidationIssue("E02_PIN_INTEGRITY", "ERROR", f"Duplicate pin_number '{pn}'")
            )
        seen_pins.add(pn)
        if p.io_type == "ThermalPad":
            thermal_pad_count += 1
        if pn.isdigit():
            numeric_pins.append(int(pn))

    if pins.has_exposed_pad and thermal_pad_count == 0:
        report.errors.append(
            ValidationIssue(
                "E02_PIN_INTEGRITY",
                "ERROR",
                "has_exposed_pad=True but no pin has io_type=='ThermalPad'",
                fix_hint="Add the exposed pad PinEntry with io_type='ThermalPad' or set has_exposed_pad=False",
            )
        )
    if not pins.has_exposed_pad and thermal_pad_count > 0:
        report.errors.append(
            ValidationIssue(
                "E02_PIN_INTEGRITY",
                "ERROR",
                "has_exposed_pad=False but a pin has io_type=='ThermalPad'",
                fix_hint="Set has_exposed_pad=True or change io_type",
            )
        )

    # E04_UNIT_TOLERANCE_SANITY
    for idx, dim in enumerate(pcb.dimensions):
        if dim.unit.strip().lower() == "mm" and IMPERIAL_UNIT_RE.search(dim.tolerance):
            report.errors.append(
                ValidationIssue(
                    "E04_UNIT_TOLERANCE_SANITY",
                    "ERROR",
                    f"pcb.dimensions[{idx}] ({dim.feature}) has imperial unit in tolerance '{dim.tolerance}' while unit='mm'",
                    fix_hint="Move imperial reference value to alt_unit_note",
                )
            )
        if not (dim.min_val.strip() or dim.nominal.strip() or dim.max_val.strip()):
            report.errors.append(
                ValidationIssue(
                    "E04_UNIT_TOLERANCE_SANITY",
                    "ERROR",
                    f"pcb.dimensions[{idx}] ({dim.feature}) has empty min_val, nominal, and max_val",
                )
            )

    # E05_ABS_MAX_REQUIRED
    if pins.device_class in ("ic", "module", "discrete"):
        if not sch.absolute_maximum_ratings and not _has_missing_field(
            sch.missing_source_data, "abs_max_ratings", "absolute_maximum_ratings"
        ):
            report.errors.append(
                ValidationIssue(
                    "E05_ABS_MAX_REQUIRED",
                    "ERROR",
                    f"absolute_maximum_ratings cannot be empty for device_class='{pins.device_class}'",
                    fix_hint="Extract Abs Max ratings or declare field='abs_max_ratings' in missing_source_data",
                )
            )

    # E06_POWER_RAIL_BOUNDS
    if pins.device_class in ("ic", "module"):
        exempt_rails = _has_missing_field(sch.missing_source_data, "power_rails", "power_rail_bounds")
        if not exempt_rails:
            if not sch.power_rails:
                report.errors.append(
                    ValidationIssue(
                        "E06_POWER_RAIL_BOUNDS",
                        "ERROR",
                        f"power_rails cannot be empty for device_class='{pins.device_class}'",
                    )
                )
            else:
                primary = sch.power_rails[0]
                if not primary.voltage_min.strip() and not primary.voltage_max.strip():
                    report.errors.append(
                        ValidationIssue(
                            "E06_POWER_RAIL_BOUNDS",
                            "ERROR",
                            f"Primary power rail '{primary.rail_name}' has both voltage_min and voltage_max empty",
                        )
                    )

    # E07_ELECTRICAL_SPECS
    if not sch.key_electrical_characteristics and not _has_missing_field(
        sch.missing_source_data, "key_electrical_characteristics", "electrical_characteristics"
    ):
        report.errors.append(
            ValidationIssue(
                "E07_ELECTRICAL_SPECS",
                "ERROR",
                "key_electrical_characteristics cannot be empty unless declared in missing_source_data",
            )
        )

    # E08_PCB_DIMS_OR_DECLARED
    if not pcb.dimensions and not _has_missing_field(
        pcb.missing_source_data, "package_mechanical_outline", "dimensions"
    ):
        report.errors.append(
            ValidationIssue(
                "E08_PCB_DIMS_OR_DECLARED",
                "ERROR",
                "pcb_spec.dimensions is empty without declaring 'package_mechanical_outline' in missing_source_data",
            )
        )

    # E09_FIGURE_INTEGRITY
    figures_dir = part_dir / "figures"
    indexed_files: set[Path] = set()
    for fig in figs.figures:
        fpath = (part_dir / fig.file_name).resolve()
        if not fpath.exists() or not fpath.is_file():
            report.errors.append(
                ValidationIssue(
                    "E09_FIGURE_INTEGRITY",
                    "ERROR",
                    f"Figure '{fig.figure_id}' file not found: {fig.file_name}",
                )
            )
            continue
        data = fpath.read_bytes()
        if len(data) == 0 or not data.startswith(PNG_MAGIC):
            report.errors.append(
                ValidationIssue(
                    "E09_FIGURE_INTEGRITY",
                    "ERROR",
                    f"Figure '{fig.figure_id}' is empty or not a valid PNG: {fig.file_name}",
                )
            )
        indexed_files.add(fpath)

    if figures_dir.exists():
        seen_hashes: dict[str, str] = {}
        for png_path in sorted(figures_dir.glob("*.png")):
            resolved = png_path.resolve()
            if resolved not in indexed_files:
                report.errors.append(
                    ValidationIssue(
                        "E09_FIGURE_INTEGRITY",
                        "ERROR",
                        f"Orphan PNG in figures/ not indexed in spec/figures.json: {png_path.name}",
                    )
                )
            digest = hashlib.sha256(png_path.read_bytes()).hexdigest()
            if digest in seen_hashes:
                report.errors.append(
                    ValidationIssue(
                        "E09_FIGURE_INTEGRITY",
                        "ERROR",
                        f"Duplicate PNG SHA-256 in figures/: {png_path.name} == {seen_hashes[digest]}",
                    )
                )
            else:
                seen_hashes[digest] = png_path.name

    # E10_CROSS_CHECK_GATE
    cc = sch.cross_check
    status_fields = {
        "pinout_vs_schematic_status": cc.pinout_vs_schematic_status,
        "dimensions_vs_drawing_status": cc.dimensions_vs_drawing_status,
        "units_and_magnitude_status": cc.units_and_magnitude_status,
    }
    for sfield, sval in status_fields.items():
        short_key = sfield.removesuffix("_status")
        if sval == "not_applicable_no_source":
            reason = cc.na_reasons.get(sfield) or cc.na_reasons.get(short_key) or ""
            if not reason.strip():
                report.errors.append(
                    ValidationIssue(
                        "E10_CROSS_CHECK_GATE",
                        "ERROR",
                        f"cross_check.{sfield} is 'not_applicable_no_source' but na_reasons['{sfield}'] is missing",
                    )
                )

    rendered_set = {int(r["page"]) for r in report.rendered_pages if r.get("page") is not None}
    source_type = report.inspect_data.get("source_type", "pdf" if report.rendered_pages else "")
    if source_type in ("pdf", "image", "mixed") or report.rendered_pages:
        if not cc.pages_visually_inspected:
            report.errors.append(
                ValidationIssue(
                    "E10_CROSS_CHECK_GATE",
                    "ERROR",
                    "cross_check.pages_visually_inspected cannot be empty",
                )
            )
        else:
            unrendered = sorted(set(cc.pages_visually_inspected) - rendered_set)
            if unrendered:
                report.errors.append(
                    ValidationIssue(
                        "E10_CROSS_CHECK_GATE",
                        "ERROR",
                        f"pages_visually_inspected contains pages not in _work/rendered_pages.json: {unrendered}",
                        fix_hint="Run hw-ds render-pages for those pages before claiming inspection",
                    )
                )

    # Check scanned / unmapped pages referenced by source_page
    pages_meta = {int(p["page"]): p for p in report.inspect_data.get("pages", []) if "page" in p}
    referenced_pages = set()
    for obj in raw_data.values():
        referenced_pages.update(_collect_source_pages(obj))

    for rp in sorted(referenced_pages):
        pmeta = pages_meta.get(rp)
        if pmeta and (pmeta.get("is_scanned_like") or pmeta.get("has_unmapped_glyphs")):
            if rp not in rendered_set:
                report.errors.append(
                    ValidationIssue(
                        "E10_CROSS_CHECK_GATE",
                        "ERROR",
                        f"Referenced page {rp} is scanned or has unmapped PUA glyphs but was never rendered",
                        fix_hint=f"Run hw-ds render-pages --pages {rp} and visually verify",
                    )
                )

    # E11_VALUE_GROUNDING (ERROR on digital trusted pages; W09 WARNING on scanned/unmapped/untrusted-font pages)
    page_corpus_cache: dict[int, set[tuple[str, Decimal]] | None] = {}

    def _get_page_corpus(pnum: int) -> set[tuple[str, Decimal]] | None:
        if pnum in page_corpus_cache:
            return page_corpus_cache[pnum]
        parts_txt: list[str] = []
        txt_file = work_dir / "pages_text" / f"p{pnum:03d}.txt"
        tbl_file = work_dir / "pages_tables" / f"p{pnum:03d}_tables.md"
        if txt_file.exists():
            parts_txt.append(txt_file.read_text(encoding="utf-8", errors="replace"))
        if tbl_file.exists():
            parts_txt.append(tbl_file.read_text(encoding="utf-8", errors="replace"))
        if not parts_txt:
            page_corpus_cache[pnum] = None
            return None
        nums = _extract_corpus_numbers("\n".join(parts_txt))
        page_corpus_cache[pnum] = nums
        return nums

    grounding_targets: list[tuple[str, list[Any], tuple[str, ...]]] = [
        ("schematic.absolute_maximum_ratings", sch.absolute_maximum_ratings, ("min_val", "max_val")),
        ("schematic.power_rails", sch.power_rails, ("voltage_min", "voltage_typ", "voltage_max", "abs_max", "max_current")),
        ("schematic.key_electrical_characteristics", sch.key_electrical_characteristics, ("min_val", "typ_val", "max_val")),
        ("schematic.thermal_parameters", sch.thermal_parameters, ("min_val", "typ_val", "max_val")),
        ("pcb.dimensions", pcb.dimensions, ("min_val", "nominal", "max_val", "tolerance")),
    ]
    unverified_grounding_by_page: dict[int, list[str]] = {}

    for group_label, items, attr_names in grounding_targets:
        for idx, item in enumerate(items):
            sp = getattr(item, "source_page", None)
            if not isinstance(sp, int) or sp < 1:
                continue
            corpus_nums = _get_page_corpus(sp)
            if corpus_nums is None:
                continue
            pmeta = pages_meta.get(sp, {})
            is_untrusted = bool(
                pmeta.get("is_scanned_like")
                or pmeta.get("has_unmapped_glyphs")
                or pmeta.get("untrusted_text_font")
            )
            for attr in attr_names:
                raw_val = getattr(item, attr, "") or ""
                field_nums = _extract_field_numbers(raw_val)
                if not field_nums:
                    continue
                missing_tokens = [
                    f"{'-' if s == '-' else ''}{d}"
                    for s, d in field_nums
                    if (s, d) not in corpus_nums
                ]
                if missing_tokens:
                    if not is_untrusted:
                        report.errors.append(
                            ValidationIssue(
                                "E11_VALUE_GROUNDING",
                                "ERROR",
                                f"{group_label}[{idx}].{attr}='{raw_val}' has numeric value(s) {missing_tokens} not found in page {sp} text/tables",
                                fix_hint=f"Verify page {sp} PNG and keep exact datasheet numeric value/sign (do not convert units or fabricate numbers)",
                            )
                        )
                    else:
                        unverified_grounding_by_page.setdefault(sp, []).append(
                            f"{group_label}[{idx}].{attr}='{raw_val}'"
                        )

    for sp, fields_list in sorted(unverified_grounding_by_page.items()):
        sample = ", ".join(fields_list[:5])
        suffix = f" (+{len(fields_list) - 5} more)" if len(fields_list) > 5 else ""
        report.warnings.append(
            ValidationIssue(
                "W09_VALUE_GROUNDING_UNVERIFIED",
                "WARNING",
                f"Page {sp} is scanned/unmapped/Type3-font; could not text-verify numeric values: {sample}{suffix}",
            )
        )

    # E12_EXEMPTION_AUDIT (tighten missing_source_data exemptions & expected_device_class anchor)
    exemption_specs = [
        ("E05", sch.missing_source_data, ("abs_max_ratings", "absolute_maximum_ratings"), "abs_max", not sch.absolute_maximum_ratings and pins.device_class in ("ic", "module", "discrete")),
        ("E06", sch.missing_source_data, ("power_rails", "power_rail_bounds"), None, not sch.power_rails and pins.device_class in ("ic", "module")),
        ("E07", sch.missing_source_data, ("key_electrical_characteristics", "electrical_characteristics"), "electrical", not sch.key_electrical_characteristics),
        ("E08", pcb.missing_source_data, ("package_mechanical_outline", "dimensions"), "package_pcb", not pcb.dimensions),
    ]
    exempted_gates: list[str] = []
    requires_rendered_proof = source_type in ("pdf", "image", "mixed") or bool(report.rendered_pages)

    for gate_code, mlist, aliases, adv_tag, is_empty_target in exemption_specs:
        matched_items = _find_missing_items(mlist, *aliases)
        if not (is_empty_target and matched_items):
            continue
        exempted_gates.append(gate_code)
        if requires_rendered_proof:
            checked_union: set[int] = set()
            for m in matched_items:
                if not m.checked_pages:
                    report.errors.append(
                        ValidationIssue(
                            "E12_EXEMPTION_AUDIT",
                            "ERROR",
                            f"missing_source_data exemption '{m.field}' for {gate_code} must provide non-empty checked_pages",
                            fix_hint="Render and inspect candidate pages, then record them in missing_source_data[].checked_pages",
                        )
                    )
                else:
                    unrendered_chk = sorted(set(m.checked_pages) - rendered_set)
                    if unrendered_chk:
                        report.errors.append(
                            ValidationIssue(
                                "E12_EXEMPTION_AUDIT",
                                "ERROR",
                                f"missing_source_data '{m.field}' checked_pages {unrendered_chk} were never rendered",
                                fix_hint="Run hw-ds render-pages for those pages before claiming they were checked",
                            )
                        )
                    checked_union.update(m.checked_pages)
            if adv_tag:
                tagged_pages = sorted(
                    pnum for pnum, pm in pages_meta.items() if adv_tag in (pm.get("advisory_tags") or [])
                )
                unchecked_tagged = [p for p in tagged_pages if p not in checked_union]
                if unchecked_tagged:
                    report.errors.append(
                        ValidationIssue(
                            "E12_EXEMPTION_AUDIT",
                            "ERROR",
                            f"Exemption for {gate_code} ignores candidate '{adv_tag}' pages {unchecked_tagged} not listed in checked_pages",
                            fix_hint=f"Render and inspect pages {unchecked_tagged}; extract data if present or include them in checked_pages",
                        )
                    )

    if pins.device_class in _STRICT_DEVICE_CLASSES and len(exempted_gates) >= 3:
        report.errors.append(
            ValidationIssue(
                "E12_EXEMPTION_AUDIT",
                "ERROR",
                f"device_class='{pins.device_class}' cannot simultaneously exempt {len(exempted_gates)} core gates ({exempted_gates})",
                fix_hint="Extract the missing specs from the datasheet instead of bulk-exempting via missing_source_data",
            )
        )

    expected_cls = str(report.inspect_data.get("expected_device_class", "") or "").strip()
    if expected_cls:
        if expected_cls in _STRICT_DEVICE_CLASSES and pins.device_class not in _STRICT_DEVICE_CLASSES:
            if not pins.class_override_reason.strip():
                report.errors.append(
                    ValidationIssue(
                        "E12_EXEMPTION_AUDIT",
                        "ERROR",
                        f"device_class downgraded from expected '{expected_cls}' to '{pins.device_class}' without class_override_reason",
                        fix_hint="Keep device_class aligned with the datasheet or explain why in pins.class_override_reason",
                    )
                )
            else:
                report.warnings.append(
                    ValidationIssue(
                        "W10_DEVICE_CLASS_OVERRIDE",
                        "WARNING",
                        f"device_class overridden from expected '{expected_cls}' to '{pins.device_class}': {pins.class_override_reason}",
                    )
                )
        elif expected_cls != pins.device_class:
            report.warnings.append(
                ValidationIssue(
                    "W10_DEVICE_CLASS_OVERRIDE",
                    "WARNING",
                    f"device_class '{pins.device_class}' differs from expected '{expected_cls}'",
                )
            )

    # ================= WARNINGS (W01 - W11) =================

    # W01_UNINSPECTED_CAD_PAGE
    inspected_set = set(cc.pages_visually_inspected)
    for pnum, pmeta in sorted(pages_meta.items()):
        if pmeta.get("is_vector_cad_like") and pnum not in inspected_set and pnum not in referenced_pages:
            report.warnings.append(
                ValidationIssue(
                    "W01_UNINSPECTED_CAD_PAGE",
                    "WARNING",
                    f"Vector CAD page {pnum} was neither visually inspected nor cited in source_page",
                )
            )

    # W02_MISSING_LAND_PATTERN
    if not pcb.land_pattern_and_pad_notes and _has_missing_field(
        pcb.missing_source_data, "pcb_land_pattern", "land_pattern"
    ):
        report.warnings.append(
            ValidationIssue(
                "W02_MISSING_LAND_PATTERN",
                "WARNING",
                "源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核",
            )
        )

    # W03_SOURCE_CONFLICTS & W11_OFFLINE_LCEDA_CONFLICT
    all_conflicts = list(pins.source_conflicts) + list(sch.source_conflicts) + list(pcb.source_conflicts)
    for c in all_conflicts:
        report.warnings.append(
            ValidationIssue(
                "W03_SOURCE_CONFLICTS",
                "WARNING",
                f"[{c.conflict_type}] {c.topic}: {c.location_a} vs {c.location_b} -> {c.resolution}",
            )
        )
        if c.conflict_type == "lceda_lib_vs_datasheet":
            report.warnings.append(
                ValidationIssue(
                    "W11_OFFLINE_LCEDA_CONFLICT",
                    "WARNING",
                    f"Offline extractor logged lceda_lib_vs_datasheet ('{c.topic}'); verify against live EasyEDA Pro library downstream",
                )
            )

    # W04_PART_NUMBER_FILENAME
    if FILENAME_PART_DECORATION_RE.search(pins.part_number.strip()):
        report.warnings.append(
            ValidationIssue(
                "W04_PART_NUMBER_FILENAME",
                "WARNING",
                f"part_number '{pins.part_number}' appears to contain designator/LCSC filename decorations",
            )
        )

    # W05_MULTI_VARIANT_AMBIGUITY
    if len(pins.available_variants_in_source) > 1 and not pins.selected_variant.strip() and not pins.lcsc_id.strip():
        report.warnings.append(
            ValidationIssue(
                "W05_MULTI_VARIANT_AMBIGUITY",
                "WARNING",
                f"Multiple variants {pins.available_variants_in_source} in source, but selected_variant and lcsc_id are both empty",
            )
        )

    # W06_PIN_NUMBER_GAP
    if numeric_pins:
        min_p, max_p = min(numeric_pins), max(numeric_pins)
        num_set = set(numeric_pins)
        omitted_set = {o.strip() for o in pins.omitted_pins}
        missing_nums = [
            str(n) for n in range(min_p, max_p + 1) if n not in num_set and str(n) not in omitted_set
        ]
        if missing_nums:
            report.warnings.append(
                ValidationIssue(
                    "W06_PIN_NUMBER_GAP",
                    "WARNING",
                    f"Numeric pin gap detected ({missing_nums}) not declared in omitted_pins",
                )
            )

    # W07_UNMATCHED_PIN_REF
    valid_pin_refs = {p.pin_number.strip() for p in pins.pins} | {p.pin_name.strip() for p in pins.pins}
    for ext in sch.external_components:
        for ref in ext.connected_pins:
            if ref.strip() and ref.strip() not in valid_pin_refs:
                report.warnings.append(
                    ValidationIssue(
                        "W07_UNMATCHED_PIN_REF",
                        "WARNING",
                        f"ExternalComponent '{ext.ref_or_role}' references unknown pin '{ref}'",
                    )
                )

    # W08_VIEW_ORIENTATION_MISSING
    needs_view = (
        pcb.is_polarized
        or pins.device_class in ("ic", "module", "display")
        or any(
            kw in (pcb.pin1_and_polarity_marking + " " + pins.summary).lower()
            for kw in ("bottom-port", "top-port", "cathode", "polarity", "acoustic", "microphone")
        )
    )
    if needs_view and (pcb.pinout_view == "unspecified" or pcb.land_pattern_view == "unspecified"):
        report.warnings.append(
            ValidationIssue(
                "W08_VIEW_ORIENTATION_MISSING",
                "WARNING",
                f"pinout_view='{pcb.pinout_view}' / land_pattern_view='{pcb.land_pattern_view}' unspecified; verify Top/Bottom view to prevent footprint mirroring",
            )
        )

    return report
