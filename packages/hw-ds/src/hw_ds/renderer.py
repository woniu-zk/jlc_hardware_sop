"""Deterministic v3.0 dual-track rendering, slim manifest + audit split, strict sync & v2->v3 migration."""

from __future__ import annotations

import csv
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from hw_ds import SCHEMA_VERSION
from hw_ds.inspector import SUPPORTED_EXTS, compute_file_sha256, rebuild_work_for_sync
from hw_ds.jlc_dfm import JLC_CAPABILITY_VERSION, merge_jlc_dfm_alerts
from hw_ds.schemas import format_provenance, note_to_text
from hw_ds.validator import (
    GUIDE_RELATIVE_FILES,
    SPEC_RELATIVE_FILES,
    ValidationReport,
    validate_part_dir,
    verify_part_sync,
)

DESIGNATOR_RANGE_RE = re.compile(r"^([A-Za-z]+)(\d+)\s*[-~–]\s*([A-Za-z]*)(\d+)$")
ERC_ACTION_ORDER: tuple[str, ...] = (
    "tie_to_vdd",
    "tie_to_gnd",
    "must_leave_floating",
    "mark_nc_x",
    "see_note",
)
LEGACY_V2_ROOT_FILES: tuple[str, ...] = (
    "pins.json",
    "schematic_spec.json",
    "pcb_spec.json",
    "figures_notes.json",
    "figures_index.json",
    "pins.csv",
    "schematic_guide.md",
    "pcb_guide.md",
)


def _write_text_lf(path: Path, text: str, *, encoding: str = "utf-8") -> None:
    """Write text deterministically using LF line endings across all platforms."""
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    with path.open("w", encoding=encoding, newline="\n") as f:
        f.write(normalized)


def _write_json_lf(path: Path, data: Any) -> None:
    _write_text_lf(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def _load_json_safe(path: Path) -> Any:
    if not path.exists() or not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def split_designators(hint: str) -> list[str]:
    """Split merged designators like 'Q3, Q4, Q5' or 'D3-D5' into individual designators."""
    if not hint:
        return []
    out: list[str] = []
    for token in re.split(r"[,;/\s]+", hint):
        tok = token.strip()
        if not tok:
            continue
        m = DESIGNATOR_RANGE_RE.match(tok)
        if m:
            p1, n1_s, p2, n2_s = m.groups()
            n1, n2 = int(n1_s), int(n2_s)
            if (not p2 or p2.upper() == p1.upper()) and 0 <= n2 - n1 <= 100:
                for n in range(n1, n2 + 1):
                    val = f"{p1}{n}"
                    if val not in out:
                        out.append(val)
                continue
        if tok not in out:
            out.append(tok)
    return out


_split_designators = split_designators


def _dedup_conflicts(report: ValidationReport) -> list[Any]:
    assert report.pins and report.schematic and report.pcb
    seen: set[tuple[str, str, str, str]] = set()
    out: list[Any] = []
    for c in (
        list(report.pins.source_conflicts)
        + list(report.schematic.source_conflicts)
        + list(report.pcb.source_conflicts)
    ):
        key = (c.conflict_type, c.topic, c.location_a, c.location_b)
        if key not in seen:
            seen.add(key)
            out.append(c)
    return out


def _prov_str(item: Any) -> str:
    return format_provenance(
        getattr(item, "source_page", None),
        getattr(item, "source_location", ""),
    )


def _guide_figure_link(file_name: str) -> str:
    """Anchor figure paths for Markdown guides inside guides/ (e.g. ../figures/fig_01_p01.png)."""
    clean = file_name.replace("\\", "/").strip()
    if not clean:
        return clean
    if clean.startswith("../"):
        return clean
    return "../" + clean.lstrip("/")


def _summarize_dfm_alert(alert: str) -> str:
    """Return a concise single-line summary for the top WARNING banner of pcb_guide.md."""
    stripped = (alert or "").strip()
    if not stripped:
        return ""
    first_line = stripped.splitlines()[0].strip()
    m = re.search(r"(?:：|:\s)", first_line)
    if m and m.start() >= 6:
        summary = first_line[: m.start()].strip()
    else:
        summary = first_line
    if len(summary) > 120:
        summary = summary[:117].rstrip() + "..."
    return summary


def _has_critical_dfm(alerts: list[str]) -> bool:
    for alert in alerts:
        upper = (alert or "").strip().upper()
        if not upper:
            continue
        if upper.startswith(("INFO", "LOW", "NOTE")):
            continue
        return True
    return False


def _render_pins_csv(report: ValidationReport, out_path: Path) -> None:
    assert report.pins is not None
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "pin_number",
        "pin_name",
        "io_type",
        "driver_type",
        "internal_pull",
        "max_voltage_or_5v_tolerant",
        "unconnected_action",
        "power_domain",
        "default_state",
        "function",
        "schematic_note",
        "source_page",
        "source_location",
    ]
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for p in report.pins.pins:
            writer.writerow(p.model_dump())


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    esc = lambda s: str(s).replace("\n", " ").replace("|", "\\|").strip()
    lines = [
        "| " + " | ".join(esc(h) for h in headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(esc(c) for c in r) + " |")
    return "\n".join(lines)


def _render_schematic_guide(report: ValidationReport, out_path: Path) -> None:
    assert report.pins and report.schematic and report.figures
    pins = report.pins
    sch = report.schematic
    figs = report.figures

    lines: list[str] = [f"# {pins.part_number} — Schematic Design Guide", ""]
    if pins.lcsc_id or pins.designator_hint or pins.selected_variant:
        meta = []
        if pins.designator_hint:
            meta.append(f"Designator: `{pins.designator_hint}`")
        if pins.lcsc_id:
            meta.append(f"LCSC: `{pins.lcsc_id}`")
        if pins.selected_variant:
            meta.append(f"Variant: `{pins.selected_variant}`")
        lines.append(" | ".join(meta))
        lines.append("")

    # Top WARNING block (all source_conflicts across pins/schematic/pcb + missing_source_data)
    warn_bullets: list[str] = []
    for c in _dedup_conflicts(report):
        warn_bullets.append(
            f"**[{c.conflict_type}] {c.topic}**: {c.location_a} vs {c.location_b} → {c.resolution}"
        )
    for m in list(pins.missing_source_data) + list(sch.missing_source_data):
        warn_bullets.append(f"**Missing Source (`{m.field}`)**: {m.reason}")
    for w in report.warnings:
        if w.code in (
            "W01_UNINSPECTED_CAD_PAGE",
            "W05_MULTI_VARIANT_AMBIGUITY",
            "W06_PIN_NUMBER_GAP",
            "W07_UNMATCHED_PIN_REF",
        ):
            warn_bullets.append(f"**[{w.code}]** {w.message}")
    if warn_bullets:
        lines.append("> [!WARNING]")
        for b in warn_bullets:
            lines.append(f"> - {b}")
        lines.append("")

    sec_num = 0

    def add_section(title: str, body_lines: list[str]) -> None:
        nonlocal sec_num
        if not body_lines:
            return
        sec_num += 1
        lines.append(f"## {sec_num}. {title}")
        lines.append("")
        lines.extend(body_lines)
        lines.append("")

    # 1. Pinout & ERC Summary (authoritative 13-column pin table lives in guides/pins.csv)
    pin_body = [
        f"- **Package**: `{pins.package_or_connector}` | **Pin Count**: `{pins.pin_count}` | **Exposed Pad**: `{pins.has_exposed_pad}`",
    ]
    if pins.omitted_pins:
        pin_body.append(f"- **Omitted Pins**: `{', '.join(pins.omitted_pins)}`")

    erc_groups: dict[str, list[str]] = {}
    for p in pins.pins:
        act = (p.unconnected_action or "").strip()
        if act:
            erc_groups.setdefault(act, []).append(f"{p.pin_number}({p.pin_name})")
    if erc_groups:
        ordered_actions = [a for a in ERC_ACTION_ORDER if a in erc_groups] + [
            a for a in sorted(erc_groups) if a not in ERC_ACTION_ORDER
        ]
        pin_body.append("- **ERC Unused Pin Actions**:")
        for act in ordered_actions:
            pin_body.append(f"  - `{act}`: {', '.join(erc_groups[act])}")

    pin_body.append("")
    pin_body.append(
        "> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv)."
    )
    add_section("Pinout & ERC Summary", pin_body)

    # 2. Absolute Maximum Ratings
    if sch.absolute_maximum_ratings:
        rows = [
            [r.parameter, r.symbol, r.min_val, r.max_val, r.unit, r.condition, _prov_str(r)]
            for r in sch.absolute_maximum_ratings
        ]
        add_section(
            "Absolute Maximum Ratings",
            [_md_table(["Parameter", "Symbol", "Min", "Max", "Unit", "Condition", "Source"], rows)],
        )

    # 3. Power Rails & Sequence
    if sch.power_rails or sch.power_sequence:
        body: list[str] = []
        if sch.power_rails:
            rows = [
                [
                    r.rail_name,
                    r.voltage_min,
                    r.voltage_typ,
                    r.voltage_max,
                    r.abs_max,
                    r.max_current,
                    r.decoupling_requirement,
                    _prov_str(r),
                ]
                for r in sch.power_rails
            ]
            body.append(
                _md_table(
                    ["Rail", "Min", "Typ", "Max", "Abs Max", "Max Current", "Decoupling", "Source"],
                    rows,
                )
            )
        if sch.power_sequence:
            body.append("")
            body.append("**Power Sequence:**")
            body.extend(f"- {note_to_text(s)}" for s in sch.power_sequence)
        add_section("Power Rails & Power Sequencing", body)

    # 4. Thermal Parameters
    if sch.thermal_parameters:
        rows = [
            [t.parameter, t.symbol, t.min_val, t.typ_val, t.max_val, t.unit, t.notes, _prov_str(t)]
            for t in sch.thermal_parameters
        ]
        add_section(
            "Thermal Parameters",
            [_md_table(["Parameter", "Symbol", "Min", "Typ", "Max", "Unit", "Notes", "Source"], rows)],
        )

    # 5. Key Electrical Characteristics
    if sch.key_electrical_characteristics:
        rows = [
            [e.parameter, e.symbol, e.condition, e.min_val, e.typ_val, e.max_val, e.unit, _prov_str(e)]
            for e in sch.key_electrical_characteristics
        ]
        add_section(
            "Key Electrical Characteristics",
            [_md_table(["Parameter", "Symbol", "Condition", "Min", "Typ", "Max", "Unit", "Source"], rows)],
        )

    # 6. Design Formulas
    if sch.design_formulas:
        body = []
        for f in sch.design_formulas:
            body.append(f"- **{f.name}** ({_prov_str(f)}): `{f.formula}`")
            body.append(f"  - Constraints: {f.variables_and_constraints}")
            if f.example:
                body.append(f"  - Example: {f.example}")
        add_section("Design Formulas", body)

    # 7. External Components
    if sch.external_components:
        rows = [
            [
                c.ref_or_role,
                c.value_spec,
                c.package_and_rating_hint,
                ", ".join(c.connected_pins),
                c.purpose,
                _prov_str(c),
            ]
            for c in sch.external_components
        ]
        add_section(
            "External Components & BOM Suggestions",
            [_md_table(["Ref / Role", "Value", "Package / Rating", "Pins", "Purpose", "Source"], rows)],
        )

    # 8. Interfaces
    if sch.interfaces:
        body = []
        for iface in sch.interfaces:
            body.append(f"### {iface.interface_name} ({_prov_str(iface)})")
            if iface.signals:
                body.append(f"- **Signals**: `{', '.join(iface.signals)}`")
            if iface.logic_voltage:
                body.append(f"- **Logic Voltage**: {iface.logic_voltage}")
            if iface.max_frequency_or_rate:
                body.append(f"- **Max Rate**: {iface.max_frequency_or_rate}")
            if iface.address_or_id_config:
                body.append(f"- **Address / ID**: {iface.address_or_id_config}")
            if iface.pull_up_down_or_termination:
                body.append(f"- **Pull-up / Termination**: {iface.pull_up_down_or_termination}")
            for tc in iface.timing_constraints:
                body.append(f"- **Timing**: {tc}")
            body.append("")
        add_section("Interfaces & Bus Configuration", body)

    # 9. Strapping / Unused Pins
    if sch.strapping_and_boot_pins or sch.unused_pin_handling:
        body = []
        for s in sch.strapping_and_boot_pins:
            body.append(f"- **Strapping/Boot**: {note_to_text(s)}")
        for u in sch.unused_pin_handling:
            body.append(f"- **Unused Pin**: {note_to_text(u)}")
        add_section("Strapping, Boot & Unused Pins", body)

    # 10. Schematic Rules
    if sch.schematic_rules:
        body = [f"- **[{r.severity}] {r.topic}** ({_prov_str(r)}): {r.rule}" for r in sch.schematic_rules]
        add_section("Schematic Design Rules", body)

    # 11. Figures
    sch_fig_types = {"pinout_diagram", "typical_application", "block_diagram", "timing_diagram", "other"}
    sch_figs = [fg for fg in figs.figures if fg.figure_type in sch_fig_types]
    if sch_figs:
        body = []
        for fg in sch_figs:
            body.append(f"### {fg.figure_id}: {fg.title} (`{fg.figure_type}`)")
            body.append(f"![{fg.title}]({_guide_figure_link(fg.file_name)})")
            body.append(f"- **Summary**: {fg.summary}")
            for obs in fg.key_observations:
                body.append(f"  - {obs}")
            body.append("")
        add_section("Reference Figures", body)

    _write_text_lf(out_path, "\n".join(lines) + "\n")


def _render_pcb_guide(report: ValidationReport, out_path: Path, dfm_alerts: list[str] | None = None) -> None:
    assert report.pins and report.pcb and report.figures
    pcb = report.pcb
    figs = report.figures
    effective_dfm_alerts = dfm_alerts if dfm_alerts is not None else merge_jlc_dfm_alerts(pcb)

    header_lines: list[str] = [f"# {pcb.part_number} — PCB & DFM Design Guide", ""]
    section_lines: list[str] = []
    sec_num = 0
    dfm_sec_num: int | None = None

    def add_section(title: str, body_lines: list[str]) -> int | None:
        nonlocal sec_num
        if not body_lines:
            return None
        sec_num += 1
        section_lines.append(f"## {sec_num}. {title}")
        section_lines.append("")
        section_lines.extend(body_lines)
        section_lines.append("")
        return sec_num

    # 1. Package & Orientation
    overview = [
        f"- **Package / Connector**: `{pcb.package_or_connector_type}`",
        f"- **Pinout View**: `{pcb.pinout_view}` | **Land Pattern View**: `{pcb.land_pattern_view}`",
    ]
    if pcb.pin1_location_and_order:
        overview.append(f"- **Pin 1 Location & Order**: {pcb.pin1_location_and_order}")
    if pcb.pin1_and_polarity_marking:
        overview.append(f"- **Pin 1 / Polarity Marking**: {pcb.pin1_and_polarity_marking}")
    if pcb.pitch_mm or pcb.body_size_mm or pcb.max_height_mm:
        overview.append(
            f"- **Pitch**: `{pcb.pitch_mm} mm` | **Body**: `{pcb.body_size_mm} mm` | **Max Height**: `{pcb.max_height_mm} mm`"
        )
    if pcb.mating_connector_recommendation:
        overview.append(f"- **Mating Connector**: {pcb.mating_connector_recommendation}")
    add_section("Package & View Orientation", overview)

    # 2. Mechanical Dimensions
    if pcb.dimensions:
        rows = [
            [d.feature, d.min_val, d.nominal, d.max_val, d.tolerance, d.unit, d.alt_unit_note, _prov_str(d)]
            for d in pcb.dimensions
        ]
        add_section(
            "Mechanical Dimensions",
            [_md_table(["Feature", "Min", "Nominal", "Max", "Tolerance", "Unit", "Alt Unit", "Source"], rows)],
        )

    # 3. PCB Cutouts & Holes
    if pcb.pcb_cutouts_and_holes:
        add_section(
            "PCB Cutouts, Holes & Apertures",
            [f"- {note_to_text(x)}" for x in pcb.pcb_cutouts_and_holes],
        )

    # 4. Land Pattern & Stencil
    if pcb.land_pattern_and_pad_notes or pcb.stencil_and_solder_mask_notes:
        body = [f"- **Pad**: {note_to_text(x)}" for x in pcb.land_pattern_and_pad_notes]
        body.extend(f"- **Stencil/Mask**: {note_to_text(x)}" for x in pcb.stencil_and_solder_mask_notes)
        add_section("Land Pattern, Stencil & Solder Mask", body)

    # 5. Thermal, High-Speed & Keepout
    if pcb.thermal_and_via_requirements or pcb.high_speed_or_impedance_rules or pcb.keepout_and_mechanical_clearance:
        body = [f"- **Thermal/Via**: {note_to_text(x)}" for x in pcb.thermal_and_via_requirements]
        body.extend(f"- **High-Speed/Impedance**: {note_to_text(x)}" for x in pcb.high_speed_or_impedance_rules)
        body.extend(f"- **Keepout/Clearance**: {note_to_text(x)}" for x in pcb.keepout_and_mechanical_clearance)
        add_section("Thermal Vias, Routing & Keepout", body)

    # 6. EasyEDA Pro Verification Checklist
    if pcb.lceda_footprint_verify_points:
        add_section(
            "EasyEDA Pro (立创EDA Pro) Footprint Verification",
            [f"- [ ] {note_to_text(x)}" for x in pcb.lceda_footprint_verify_points],
        )

    # 7. JLC DFM Alerts (full body appears ONLY here)
    if effective_dfm_alerts:
        dfm_sec_num = add_section(
            f"JLCPCB (嘉立创) DFM Alerts (Baseline {JLC_CAPABILITY_VERSION})",
            [f"- {x}" for x in effective_dfm_alerts],
        )

    # 8. Layout Rules & Soldering/MSL
    if pcb.pcb_layout_rules or pcb.soldering_and_msl_notes:
        body = [f"- **[{r.severity}] {r.topic}** ({_prov_str(r)}): {r.rule}" for r in pcb.pcb_layout_rules]
        body.extend(f"- **Soldering/MSL**: {note_to_text(x)}" for x in pcb.soldering_and_msl_notes)
        add_section("PCB Layout Rules & Soldering / MSL", body)

    # 9. Figures
    pcb_fig_types = {"mechanical_outline", "land_pattern", "stencil_pattern", "pcb_layout_example", "reflow_profile"}
    pcb_figs = [fg for fg in figs.figures if fg.figure_type in pcb_fig_types]
    if pcb_figs:
        body = []
        for fg in pcb_figs:
            body.append(f"### {fg.figure_id}: {fg.title} (`{fg.figure_type}`)")
            body.append(f"![{fg.title}]({_guide_figure_link(fg.file_name)})")
            body.append(f"- **Summary**: {fg.summary}")
            for obs in fg.key_observations:
                body.append(f"  - {obs}")
            body.append("")
        add_section("Mechanical & PCB Figures", body)

    # Top WARNING block (source_conflicts + 1-line summarized JLC DFM index + missing_source_data)
    warn_bullets: list[str] = []
    for c in _dedup_conflicts(report):
        warn_bullets.append(
            f"**[{c.conflict_type}] {c.topic}**: {c.location_a} vs {c.location_b} → {c.resolution}"
        )
    for alert in effective_dfm_alerts:
        summary = _summarize_dfm_alert(alert)
        ref_suffix = f" — see §{dfm_sec_num}" if dfm_sec_num is not None else ""
        warn_bullets.append(f"**[JLC DFM]** {summary}{ref_suffix}")
    for m in pcb.missing_source_data:
        warn_bullets.append(f"**Missing Source (`{m.field}`)**: {m.reason}")
    for w in report.warnings:
        if w.code in ("W02_MISSING_LAND_PATTERN", "W08_VIEW_ORIENTATION_MISSING", "W09_VALUE_GROUNDING_UNVERIFIED"):
            warn_bullets.append(f"**[{w.code}]** {w.message}")

    lines = list(header_lines)
    if warn_bullets:
        lines.append("> [!WARNING]")
        for b in warn_bullets:
            lines.append(f"> - {b}")
        lines.append("")
    lines.extend(section_lines)

    _write_text_lf(out_path, "\n".join(lines) + "\n")


def _record_validation_attempt(work_dir: Path, errors: list[Any], max_attempts: int) -> tuple[int, bool, list[dict[str, Any]]]:
    """Increment and persist validation attempt counter in _work/validation_state.json."""
    work_dir.mkdir(parents=True, exist_ok=True)
    state_path = work_dir / "validation_state.json"
    state: dict[str, Any] = {"attempts": 0, "max_attempts": max_attempts, "history": []}
    loaded = _load_json_safe(state_path)
    if isinstance(loaded, dict):
        state = loaded
    attempts = int(state.get("attempts", 0)) + 1
    history = list(state.get("history", []))
    history.append(
        {
            "attempt": attempts,
            "error_codes": sorted({e.code for e in errors}),
            "error_count": len(errors),
        }
    )
    state["attempts"] = attempts
    state["max_attempts"] = max_attempts
    state["history"] = history
    _write_json_lf(state_path, state)
    return attempts, attempts >= max_attempts, history


def _resolve_source_filename(inspect_data: dict[str, Any], prior_audit: dict[str, Any] | None = None, prior_manifest: dict[str, Any] | None = None) -> str:
    fname = str(inspect_data.get("source_filename", "") or "").strip()
    if fname:
        return fname
    src_files = inspect_data.get("source_files") or []
    if isinstance(src_files, list) and src_files:
        return Path(str(src_files[0])).name
    if prior_audit and prior_audit.get("source_filename"):
        return str(prior_audit["source_filename"])
    if prior_manifest and prior_manifest.get("source_filename"):
        return str(prior_manifest["source_filename"])
    return ""


def _emit_verified_outputs(
    part_dir: Path,
    report: ValidationReport,
    *,
    prior_audit: dict[str, Any] | None = None,
    prior_manifest: dict[str, Any] | None = None,
    new_sync_record: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Render guides/*, compute dual-track SHA-256 hashes, and write slim manifest.json + spec/audit.json."""
    assert report.pins and report.schematic and report.pcb and report.figures
    work_dir = part_dir / "_work"
    guides_dir = part_dir / "guides"
    spec_dir = part_dir / "spec"
    guides_dir.mkdir(parents=True, exist_ok=True)
    spec_dir.mkdir(parents=True, exist_ok=True)

    effective_dfm_alerts = merge_jlc_dfm_alerts(report.pcb)

    _render_pins_csv(report, guides_dir / "pins.csv")
    _render_schematic_guide(report, guides_dir / "schematic_guide.md")
    _render_pcb_guide(report, guides_dir / "pcb_guide.md", dfm_alerts=effective_dfm_alerts)

    cropped_figures: list[dict[str, Any]] = []
    cropped_loaded = _load_json_safe(work_dir / "cropped_figures.json")
    if isinstance(cropped_loaded, list):
        cropped_figures = cropped_loaded
    elif prior_audit and isinstance((prior_audit.get("audit_trail") or {}).get("cropped_figures"), list):
        cropped_figures = list(prior_audit["audit_trail"]["cropped_figures"])

    vector_cad_pages = [
        int(p["page"])
        for p in report.inspect_data.get("pages", [])
        if p.get("is_vector_cad_like")
    ]
    audit_trail = {
        "total_pages": report.inspect_data.get("total_pages", 0),
        "repaired": bool(report.inspect_data.get("repaired", False)),
        "was_encrypted": bool(report.inspect_data.get("was_encrypted", False)),
        "rendered_pages": sorted(
            {int(r["page"]) for r in report.rendered_pages if isinstance(r, dict) and r.get("page") is not None}
        ),
        "visually_inspected_pages": report.schematic.cross_check.pages_visually_inspected,
        "vector_cad_pages": vector_cad_pages,
        "pua_stats": report.inspect_data.get("pua_stats", {}),
        "cropped_figures": cropped_figures,
    }

    all_conflicts = _dedup_conflicts(report)
    source_filename = _resolve_source_filename(report.inspect_data, prior_audit, prior_manifest)
    source_sha256 = (
        str(report.inspect_data.get("source_sha256", "") or "").strip()
        or str((prior_manifest or {}).get("source_sha256", "") or "").strip()
        or str((prior_audit or {}).get("source_sha256", "") or "").strip()
    )
    expected_device_class = (
        str(report.inspect_data.get("expected_device_class", "") or "").strip()
        or str((prior_audit or {}).get("expected_device_class", "") or "").strip()
    )

    validation_history: list[dict[str, Any]] = []
    if prior_audit and isinstance(prior_audit.get("validation_history"), list):
        validation_history.extend(prior_audit["validation_history"])
    val_state = _load_json_safe(work_dir / "validation_state.json")
    if isinstance(val_state, dict) and isinstance(val_state.get("history"), list):
        validation_history.extend(val_state["history"])

    sync_history: list[dict[str, Any]] = []
    if prior_audit and isinstance(prior_audit.get("sync_history"), list):
        sync_history.extend(prior_audit["sync_history"])
    if new_sync_record is not None:
        sync_history.append(new_sync_record)

    spec_hashes = {rel: compute_file_sha256(part_dir / rel) for rel in SPEC_RELATIVE_FILES}
    guide_hashes = {rel: compute_file_sha256(part_dir / rel) for rel in GUIDE_RELATIVE_FILES}

    audit_data = {
        "schema_version": SCHEMA_VERSION,
        "part_number": report.pins.part_number,
        "source_filename": source_filename,
        "source_sha256": source_sha256,
        "expected_device_class": expected_device_class,
        "jlc_capability_version": JLC_CAPABILITY_VERSION,
        "audit_trail": audit_trail,
        "critical_warnings": [w.to_dict() for w in report.warnings],
        "source_conflicts": [c.model_dump() for c in all_conflicts],
        "jlc_dfm_alerts": effective_dfm_alerts,
        "validation_history": validation_history,
        "last_errors": [],
        "sync_history": sync_history,
    }
    _write_json_lf(spec_dir / "audit.json", audit_data)

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "status": "verified",
        "part_number": report.pins.part_number,
        "manufacturer": report.pins.manufacturer,
        "designator_hint": report.pins.designator_hint,
        "designators": _split_designators(report.pins.designator_hint),
        "lcsc_id": report.pins.lcsc_id,
        "selected_variant": report.pins.selected_variant,
        "device_class": report.pins.device_class,
        "package_or_connector": report.pins.package_or_connector,
        "marking_code": report.pins.marking_code,
        "pin_count": report.pins.pin_count,
        "has_exposed_pad": report.pins.has_exposed_pad,
        "omitted_pins": report.pins.omitted_pins,
        "source_filename": source_filename,
        "source_sha256": source_sha256,
        "jlc_capability_version": JLC_CAPABILITY_VERSION,
        "counts": {
            "warnings": len(report.warnings),
            "conflicts": len(all_conflicts),
            "jlc_dfm_alerts": len(effective_dfm_alerts),
            "figures": len(report.figures.figures),
        },
        "has_critical_dfm": _has_critical_dfm(effective_dfm_alerts),
        "spec_hashes": spec_hashes,
        "guide_hashes": guide_hashes,
    }
    _write_json_lf(part_dir / "manifest.json", manifest)
    return manifest, audit_data


def render_part_dir(
    part_dir: Path,
    keep_work: bool = False,
    max_attempts: int = 3,
) -> tuple[int, dict[str, Any]]:
    """Validate part_dir/spec/, render guides/, write slim manifest + spec/audit.json, and clean _work/."""
    part_dir = part_dir.resolve()
    work_dir = part_dir / "_work"
    prior_manifest = _load_json_safe(part_dir / "manifest.json")
    prior_audit = _load_json_safe(part_dir / "spec" / "audit.json")
    if not isinstance(prior_manifest, dict):
        prior_manifest = None
    if not isinstance(prior_audit, dict):
        prior_audit = None

    report = validate_part_dir(part_dir)
    if not report.ok:
        attempts, retry_exhausted, val_history = _record_validation_attempt(work_dir, report.errors, max_attempts)
        if retry_exhausted:
            part_number = report.pins.part_number if report.pins else report.inspect_data.get("part_name", part_dir.name)
            designator_hint = report.pins.designator_hint if report.pins else report.inspect_data.get("designator", "")
            lcsc_id = report.pins.lcsc_id if report.pins else report.inspect_data.get("lcsc_id", "")
            source_filename = _resolve_source_filename(report.inspect_data, prior_audit, prior_manifest)
            source_sha256 = str(report.inspect_data.get("source_sha256", "") or "")
            error_codes = sorted({e.code for e in report.errors})

            failed_manifest = {
                "schema_version": SCHEMA_VERSION,
                "status": "failed_validation",
                "part_number": part_number,
                "designator_hint": designator_hint,
                "designators": _split_designators(designator_hint),
                "lcsc_id": lcsc_id,
                "source_filename": source_filename,
                "source_sha256": source_sha256,
                "attempts": attempts,
                "max_attempts": max_attempts,
                "error_codes": error_codes,
            }
            _write_json_lf(part_dir / "manifest.json", failed_manifest)

            failed_audit = {
                "schema_version": SCHEMA_VERSION,
                "part_number": part_number,
                "source_filename": source_filename,
                "source_sha256": source_sha256,
                "expected_device_class": str(report.inspect_data.get("expected_device_class", "") or ""),
                "jlc_capability_version": JLC_CAPABILITY_VERSION,
                "audit_trail": {
                    "total_pages": report.inspect_data.get("total_pages", 0),
                    "repaired": bool(report.inspect_data.get("repaired", False)),
                    "was_encrypted": bool(report.inspect_data.get("was_encrypted", False)),
                    "rendered_pages": sorted(
                        {
                            int(r["page"])
                            for r in report.rendered_pages
                            if isinstance(r, dict) and r.get("page") is not None
                        }
                    ),
                },
                "critical_warnings": [w.to_dict() for w in report.warnings],
                "source_conflicts": [],
                "jlc_dfm_alerts": [],
                "validation_history": val_history,
                "last_errors": [e.to_dict() for e in report.errors],
                "sync_history": list((prior_audit or {}).get("sync_history", [])),
            }
            _write_json_lf(part_dir / "spec" / "audit.json", failed_audit)

        return 2, {
            "status": "failed_validation" if retry_exhausted else "validation_failed",
            "part_dir": str(part_dir),
            "attempts": attempts,
            "max_attempts": max_attempts,
            "retry_exhausted": retry_exhausted,
            "error_count": len(report.errors),
            "warning_count": len(report.warnings),
            "errors": [e.to_dict() for e in report.errors],
            "warnings": [w.to_dict() for w in report.warnings],
        }

    manifest, _audit = _emit_verified_outputs(
        part_dir,
        report,
        prior_audit=prior_audit,
        prior_manifest=prior_manifest,
    )

    if not keep_work and work_dir.exists():
        shutil.rmtree(work_dir)

    return 0, {
        "status": "verified",
        "part_dir": str(part_dir),
        "part_number": manifest["part_number"],
        "jlc_capability_version": JLC_CAPABILITY_VERSION,
        "counts": manifest["counts"],
        "warning_count": len(report.warnings),
        "warnings": [w.to_dict() for w in report.warnings],
        "work_cleaned": not keep_work,
    }


def _build_source_index(src_dir: Path) -> tuple[dict[str, Path], dict[str, Path]]:
    """Index all supported datasheet files in src_dir by SHA-256 and lowercase filename."""
    by_sha: dict[str, Path] = {}
    by_name: dict[str, Path] = {}
    for fpath in sorted(src_dir.iterdir(), key=lambda p: p.name.lower()):
        if not fpath.is_file() or fpath.name.startswith("."):
            continue
        if fpath.suffix.lower() not in SUPPORTED_EXTS:
            continue
        resolved = fpath.resolve()
        by_name[resolved.name.lower()] = resolved
        try:
            sha = compute_file_sha256(resolved)
            by_sha.setdefault(sha, resolved)
        except Exception:
            continue
    return by_sha, by_name


def _match_source_from_index(
    expected_sha: str,
    source_filename: str,
    by_sha: dict[str, Path],
    by_name: dict[str, Path],
) -> tuple[Path | None, str]:
    """Locate original source file strictly by SHA-256 first, then filename."""
    if expected_sha and expected_sha in by_sha:
        return by_sha[expected_sha], ""
    if source_filename:
        cand = by_name.get(Path(source_filename).name.lower())
        if cand is not None:
            if expected_sha:
                actual_sha = compute_file_sha256(cand)
                if actual_sha != expected_sha:
                    return (
                        None,
                        f"Source file '{cand.name}' SHA-256 mismatch (expected {expected_sha[:12]}..., got {actual_sha[:12]}...); source datasheet changed, run full extraction instead",
                    )
            return cand, ""
    return None, "Could not locate matching source datasheet in --src-dir by source_sha256 or source_filename"


def sync_part_dir(
    part_dir: Path,
    source_path: Path,
    *,
    keep_work: bool = False,
    sync_reason: str = "manual_sync",
) -> tuple[int, dict[str, Any]]:
    """Strictly revalidate E01-E12 (including E11) against source_path and refresh guides/ & hashes."""
    part_dir = part_dir.resolve()
    source_path = source_path.resolve()
    if not source_path.exists() or not source_path.is_file():
        return 1, {
            "status": "source_not_found",
            "part_dir": str(part_dir),
            "source": str(source_path),
            "error": f"Source datasheet not found: {source_path}",
        }

    prior_manifest = _load_json_safe(part_dir / "manifest.json")
    prior_audit = _load_json_safe(part_dir / "spec" / "audit.json")
    if not isinstance(prior_manifest, dict):
        prior_manifest = {}
    if not isinstance(prior_audit, dict):
        prior_audit = {}

    actual_sha = compute_file_sha256(source_path)
    expected_sha = (
        str(prior_manifest.get("source_sha256", "") or "").strip()
        or str(prior_audit.get("source_sha256", "") or "").strip()
    )
    if expected_sha and actual_sha != expected_sha:
        return 1, {
            "status": "source_sha_mismatch",
            "part_dir": str(part_dir),
            "source": str(source_path),
            "expected_sha256": expected_sha,
            "actual_sha256": actual_sha,
            "error": "Source datasheet SHA-256 does not match manifest.json; source file changed, run full extraction instead of sync.",
        }

    audit_trail = prior_audit.get("audit_trail") if isinstance(prior_audit.get("audit_trail"), dict) else {}
    rendered_pages = list(audit_trail.get("rendered_pages") or audit_trail.get("visually_inspected_pages") or [])
    cropped_figures = audit_trail.get("cropped_figures") if isinstance(audit_trail.get("cropped_figures"), list) else []
    expected_device_class = str(prior_audit.get("expected_device_class", "") or "").strip()

    work_dir = part_dir / "_work"
    try:
        rebuild_work_for_sync(
            sources=[source_path],
            part_dir=part_dir,
            part_name=str(prior_manifest.get("part_number", "") or prior_audit.get("part_number", "") or part_dir.name),
            designator=str(prior_manifest.get("designator_hint", "") or ""),
            lcsc_id=str(prior_manifest.get("lcsc_id", "") or ""),
            expected_device_class=expected_device_class,
            rendered_pages=rendered_pages,
            cropped_figures=cropped_figures,
        )
        report = validate_part_dir(part_dir)
    except Exception as exc:
        if not keep_work and work_dir.exists():
            shutil.rmtree(work_dir)
        return 1, {
            "status": "sync_error",
            "part_dir": str(part_dir),
            "source": str(source_path),
            "error": str(exc),
        }

    if not report.ok:
        if not keep_work and work_dir.exists():
            shutil.rmtree(work_dir)
        return 2, {
            "status": "sync_validation_failed",
            "part_dir": str(part_dir),
            "source": str(source_path),
            "error_count": len(report.errors),
            "warning_count": len(report.warnings),
            "errors": [e.to_dict() for e in report.errors],
            "warnings": [w.to_dict() for w in report.warnings],
            "work_cleaned": not keep_work,
        }

    sync_record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "reason": sync_reason,
        "source_filename": source_path.name,
        "source_sha256": actual_sha,
        "warning_count": len(report.warnings),
    }
    manifest, _audit = _emit_verified_outputs(
        part_dir,
        report,
        prior_audit=prior_audit,
        prior_manifest=prior_manifest,
        new_sync_record=sync_record,
    )

    if not keep_work and work_dir.exists():
        shutil.rmtree(work_dir)

    return 0, {
        "status": "synced",
        "part_dir": str(part_dir),
        "part_number": manifest["part_number"],
        "source_filename": source_path.name,
        "source_sha256": actual_sha,
        "counts": manifest["counts"],
        "warning_count": len(report.warnings),
        "warnings": [w.to_dict() for w in report.warnings],
        "work_cleaned": not keep_work,
    }


def _is_single_part_dir(target: Path) -> bool:
    return (target / "manifest.json").exists() or (target / "spec").is_dir() or (target / "pins.json").exists()


def sync_target(
    target_dir: Path,
    *,
    source_path: Path | None = None,
    src_dir: Path | None = None,
    only_stale: bool = False,
    keep_work: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Dispatch `hw-ds sync` in either single-part or batch project directory mode."""
    target_dir = target_dir.resolve()
    if not target_dir.exists() or not target_dir.is_dir():
        return 1, {"status": "error", "error": f"Target directory not found: {target_dir}"}

    if _is_single_part_dir(target_dir):
        resolved_source = source_path.resolve() if source_path is not None else None
        if resolved_source is None:
            if src_dir is None:
                return 1, {
                    "status": "error",
                    "error": "Single-part sync requires --source <datasheet> (or --src-dir <datasheets_dir>)",
                }
            src_dir = src_dir.resolve()
            if not src_dir.is_dir():
                return 1, {"status": "error", "error": f"--src-dir not found: {src_dir}"}
            by_sha, by_name = _build_source_index(src_dir)
            m = _load_json_safe(target_dir / "manifest.json") or {}
            a = _load_json_safe(target_dir / "spec" / "audit.json") or {}
            exp_sha = str(m.get("source_sha256", "") or a.get("source_sha256", "") or "").strip()
            src_fn = str(m.get("source_filename", "") or a.get("source_filename", "") or "").strip()
            resolved_source, err = _match_source_from_index(exp_sha, src_fn, by_sha, by_name)
            if resolved_source is None:
                return 1, {"status": "source_not_found", "part_dir": str(target_dir), "error": err}
        if only_stale and verify_part_sync(target_dir).ok:
            return 0, {"status": "skipped_up_to_date", "part_dir": str(target_dir)}
        return sync_part_dir(target_dir, resolved_source, keep_work=keep_work)

    # Batch mode over project output directory
    if src_dir is None:
        return 1, {"status": "error", "error": "Batch sync requires --src-dir <datasheets_dir>"}
    src_dir = src_dir.resolve()
    if not src_dir.is_dir():
        return 1, {"status": "error", "error": f"--src-dir not found: {src_dir}"}

    by_sha, by_name = _build_source_index(src_dir)
    results: list[dict[str, Any]] = []
    synced_count = 0
    skipped_count = 0
    validation_failed_count = 0
    error_count = 0

    for sub in sorted(target_dir.iterdir(), key=lambda p: p.name.lower()):
        if not sub.is_dir():
            continue
        if not ((sub / "manifest.json").exists() or (sub / "spec").is_dir()):
            continue
        if only_stale and verify_part_sync(sub).ok:
            skipped_count += 1
            results.append({"part_slug": sub.name, "status": "skipped_up_to_date"})
            continue

        m = _load_json_safe(sub / "manifest.json") or {}
        a = _load_json_safe(sub / "spec" / "audit.json") or {}
        exp_sha = str(m.get("source_sha256", "") or a.get("source_sha256", "") or "").strip()
        src_fn = str(m.get("source_filename", "") or a.get("source_filename", "") or "").strip()
        matched_src, err = _match_source_from_index(exp_sha, src_fn, by_sha, by_name)
        if matched_src is None:
            error_count += 1
            results.append({"part_slug": sub.name, "status": "source_not_found", "error": err})
            continue

        code, payload = sync_part_dir(sub, matched_src, keep_work=keep_work)
        payload["part_slug"] = sub.name
        results.append(payload)
        if code == 0:
            synced_count += 1
        elif code == 2:
            validation_failed_count += 1
        else:
            error_count += 1

    overall_code = 0
    if error_count > 0:
        overall_code = 1
    elif validation_failed_count > 0:
        overall_code = 2

    return overall_code, {
        "status": "ok" if overall_code == 0 else ("validation_failed" if overall_code == 2 else "error"),
        "target_dir": str(target_dir),
        "src_dir": str(src_dir),
        "only_stale": only_stale,
        "summary": {
            "synced": synced_count,
            "skipped_up_to_date": skipped_count,
            "validation_failed": validation_failed_count,
            "errors": error_count,
        },
        "parts": results,
    }


def _migrate_single_v2_part(
    part_dir: Path,
    by_sha: dict[str, Path],
    by_name: dict[str, Path],
    *,
    dry_run: bool = False,
    keep_work: bool = False,
) -> tuple[int, dict[str, Any]]:
    part_dir = part_dir.resolve()
    manifest = _load_json_safe(part_dir / "manifest.json") or {}
    if not isinstance(manifest, dict):
        manifest = {}

    has_v2_root = any((part_dir / f).exists() for f in ("pins.json", "schematic_spec.json", "pcb_spec.json", "figures_notes.json"))
    has_v3_spec = (part_dir / "spec" / "pins.json").exists()

    if manifest.get("schema_version") == SCHEMA_VERSION and has_v3_spec and not has_v2_root:
        return 0, {"part_slug": part_dir.name, "status": "already_v3"}

    if not has_v2_root:
        return 1, {
            "part_slug": part_dir.name,
            "status": "not_v2_part",
            "error": "Missing root v2.0 spec JSON files (pins.json / schematic_spec.json / pcb_spec.json / figures_notes.json)",
        }

    exp_sha = str(manifest.get("source_sha256", "") or "").strip()
    src_fn = str(manifest.get("source_filename", "") or "").strip()
    source_pdf, err = _match_source_from_index(exp_sha, src_fn, by_sha, by_name)
    if source_pdf is None:
        return 1, {
            "part_slug": part_dir.name,
            "status": "source_not_found",
            "source_sha256": exp_sha,
            "error": err,
        }

    legacy_present = [f for f in LEGACY_V2_ROOT_FILES if (part_dir / f).exists()]
    if dry_run:
        return 0, {
            "part_slug": part_dir.name,
            "status": "dry_run_ready",
            "old_schema_version": manifest.get("schema_version", "2.0"),
            "matched_source": str(source_pdf),
            "legacy_files_to_clean": legacy_present,
        }

    spec_dir = part_dir / "spec"
    guides_dir = part_dir / "guides"
    spec_dir.mkdir(parents=True, exist_ok=True)
    guides_dir.mkdir(parents=True, exist_ok=True)

    file_map = (
        ("pins.json", "pins.json"),
        ("schematic_spec.json", "schematic_spec.json"),
        ("pcb_spec.json", "pcb_spec.json"),
        ("figures_notes.json", "figures.json"),
    )
    for src_name, dst_name in file_map:
        src_path = part_dir / src_name
        if not src_path.exists():
            return 1, {
                "part_slug": part_dir.name,
                "status": "missing_v2_spec",
                "error": f"Required v2.0 file missing: {src_name}",
            }
        obj = _load_json_safe(src_path)
        if obj is None:
            return 1, {
                "part_slug": part_dir.name,
                "status": "invalid_v2_json",
                "error": f"Invalid JSON in {src_name}",
            }
        if dst_name == "figures.json" and isinstance(obj, list):
            obj = {"schema_version": SCHEMA_VERSION, "figures": obj}
        elif isinstance(obj, dict):
            obj["schema_version"] = SCHEMA_VERSION
        _write_json_lf(spec_dir / dst_name, obj)

    # Build initial spec/audit.json from legacy manifest.json so sync_part_dir has full audit context
    old_trail = manifest.get("audit_trail") if isinstance(manifest.get("audit_trail"), dict) else {}
    initial_audit = {
        "schema_version": SCHEMA_VERSION,
        "part_number": manifest.get("part_number", part_dir.name),
        "source_filename": source_pdf.name,
        "source_sha256": exp_sha or compute_file_sha256(source_pdf),
        "expected_device_class": "",
        "jlc_capability_version": manifest.get("jlc_capability_version", JLC_CAPABILITY_VERSION),
        "audit_trail": old_trail,
        "critical_warnings": list(manifest.get("critical_warnings", [])),
        "source_conflicts": list(manifest.get("source_conflicts", [])),
        "jlc_dfm_alerts": list(manifest.get("jlc_dfm_alerts", [])),
        "validation_history": [],
        "last_errors": [],
        "sync_history": [],
    }
    _write_json_lf(spec_dir / "audit.json", initial_audit)

    code, sync_res = sync_part_dir(
        part_dir,
        source_pdf,
        keep_work=keep_work,
        sync_reason="migrate_v2_to_v3",
    )
    if code != 0:
        return code, {
            "part_slug": part_dir.name,
            "status": "migration_validation_failed" if code == 2 else "migration_error",
            "matched_source": str(source_pdf),
            "sync_result": sync_res,
        }

    # Cleanup legacy root files ONLY after strict sync succeeds
    removed: list[str] = []
    for fname in LEGACY_V2_ROOT_FILES:
        fpath = part_dir / fname
        if fpath.exists() and fpath.is_file():
            fpath.unlink()
            removed.append(fname)

    return 0, {
        "part_slug": part_dir.name,
        "status": "migrated",
        "part_number": sync_res.get("part_number", part_dir.name),
        "matched_source": source_pdf.name,
        "removed_legacy_files": removed,
        "warning_count": sync_res.get("warning_count", 0),
    }


def migrate_v2_to_v3(
    target_dir: Path,
    src_dir: Path,
    *,
    dry_run: bool = False,
    keep_work: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Migrate a single v2.0 part dir or an extracted/ project dir to v3.0 dual-track layout."""
    target_dir = target_dir.resolve()
    src_dir = src_dir.resolve()
    if not target_dir.exists() or not target_dir.is_dir():
        return 1, {"status": "error", "error": f"Target directory not found: {target_dir}"}
    if not src_dir.exists() or not src_dir.is_dir():
        return 1, {"status": "error", "error": f"Source datasheets directory not found: {src_dir}"}

    by_sha, by_name = _build_source_index(src_dir)

    if _is_single_part_dir(target_dir):
        return _migrate_single_v2_part(target_dir, by_sha, by_name, dry_run=dry_run, keep_work=keep_work)

    results: list[dict[str, Any]] = []
    migrated = 0
    already_v3 = 0
    dry_ready = 0
    validation_failed = 0
    errors = 0

    for sub in sorted(target_dir.iterdir(), key=lambda p: p.name.lower()):
        if not sub.is_dir():
            continue
        if not _is_single_part_dir(sub):
            continue
        code, res = _migrate_single_v2_part(sub, by_sha, by_name, dry_run=dry_run, keep_work=keep_work)
        results.append(res)
        st = res.get("status", "")
        if code == 0:
            if st == "already_v3":
                already_v3 += 1
            elif st == "dry_run_ready":
                dry_ready += 1
            else:
                migrated += 1
        elif code == 2:
            validation_failed += 1
        else:
            errors += 1

    overall = 0
    if errors > 0:
        overall = 1
    elif validation_failed > 0:
        overall = 2

    return overall, {
        "status": "ok" if overall == 0 else ("validation_failed" if overall == 2 else "error"),
        "target_dir": str(target_dir),
        "src_dir": str(src_dir),
        "dry_run": dry_run,
        "summary": {
            "migrated": migrated,
            "already_v3": already_v3,
            "dry_run_ready": dry_ready,
            "validation_failed": validation_failed,
            "errors": errors,
        },
        "parts": results,
    }
