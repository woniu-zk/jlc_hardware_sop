"""Tests for all two-tier validation gates (E01-E12, W01-W11) and verify_part_sync."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from hw_ds.renderer import render_part_dir
from hw_ds.validator import validate_part_dir, verify_part_sync


def _write_valid_fixture(part_dir: Path) -> None:
    (part_dir / "_work").mkdir(parents=True, exist_ok=True)
    (part_dir / "spec").mkdir(parents=True, exist_ok=True)
    (part_dir / "figures").mkdir(parents=True, exist_ok=True)

    # Create valid PNG
    Image.new("RGB", (100, 80), (200, 220, 240)).save(part_dir / "figures" / "fig_01_p01.png")

    (part_dir / "_work" / "inspect.json").write_text(
        json.dumps(
            {
                "source_type": "pdf",
                "source_filename": "TEST123.pdf",
                "total_pages": 3,
                "source_sha256": "abc123",
                "pages": [
                    {"page": 1, "is_scanned_like": False, "is_vector_cad_like": False, "has_unmapped_glyphs": False},
                    {"page": 2, "is_scanned_like": False, "is_vector_cad_like": True, "has_unmapped_glyphs": False},
                    {"page": 3, "is_scanned_like": True, "is_vector_cad_like": False, "has_unmapped_glyphs": False},
                ],
            }
        ),
        encoding="utf-8",
    )
    (part_dir / "_work" / "rendered_pages.json").write_text(
        json.dumps([{"page": 1, "file": "p001.png"}, {"page": 2, "file": "p002.png"}]),
        encoding="utf-8",
    )
    pages_text_dir = part_dir / "_work" / "pages_text"
    pages_text_dir.mkdir(parents=True, exist_ok=True)
    (pages_text_dir / "p001.txt").write_text(
        "Absolute Maximum Ratings: VCC max 6.0 V, VDS -20V.\n"
        "Operating Range: VCC 2.7-5.5V.\n"
        "Electrical Characteristics: IQ typ 10 µA, V(BR)CEO 25V.\n",
        encoding="utf-8",
    )
    (pages_text_dir / "p002.txt").write_text(
        "Package Mechanical Outline: Body X 3.00 ±0.10 mm.\n",
        encoding="utf-8",
    )

    pins = {
        "schema_version": "3.0",
        "part_number": "TEST123",
        "device_class": "ic",
        "package_or_connector": "QFN-4 + EP",
        "summary": "Test IC",
        "pin_count": 3,
        "has_exposed_pad": True,
        "omitted_pins": [],
        "pins": [
            {"pin_number": "1", "pin_name": "VCC", "io_type": "Power", "function": "Supply", "source_page": 1},
            {"pin_number": "S1-1", "pin_name": "GND", "io_type": "Ground", "function": "Ground", "source_page": 1},
            {"pin_number": "EP", "pin_name": "EPAD", "io_type": "ThermalPad", "function": "Thermal pad", "source_page": 1},
        ],
    }
    sch = {
        "schema_version": "3.0",
        "part_number": "TEST123",
        "absolute_maximum_ratings": [
            {"parameter": "VCC", "max_val": "6.0", "unit": "V", "source_page": 1}
        ],
        "power_rails": [
            {"rail_name": "VCC", "voltage_min": "2.7V", "voltage_max": "5.5V", "source_page": 1}
        ],
        "key_electrical_characteristics": [
            {"parameter": "IQ", "typ_val": "10", "unit": "µA", "source_page": 1}
        ],
        "external_components": [
            {"ref_or_role": "C1", "value_spec": "100nF", "connected_pins": ["VCC", "GND"], "source_page": 1}
        ],
        "cross_check": {
            "pinout_vs_schematic_status": "passed",
            "dimensions_vs_drawing_status": "passed",
            "units_and_magnitude_status": "passed",
            "pages_visually_inspected": [1, 2],
        },
    }
    pcb = {
        "schema_version": "3.0",
        "part_number": "TEST123",
        "package_or_connector_type": "QFN-4",
        "pinout_view": "top_view",
        "land_pattern_view": "top_view",
        "dimensions": [
            {"feature": "Body X", "nominal": "3.00", "tolerance": "±0.10", "unit": "mm", "source_page": 2}
        ],
        "land_pattern_and_pad_notes": ["Pad 0.5x0.3mm"],
    }
    figs = {
        "schema_version": "3.0",
        "figures": [
            {
                "figure_id": "fig_01",
                "file_name": "figures/fig_01_p01.png",
                "source_page": 1,
                "figure_type": "pinout_diagram",
                "title": "Pinout",
                "summary": "Pinout diagram",
            }
        ],
    }
    (part_dir / "spec" / "pins.json").write_text(json.dumps(pins), encoding="utf-8")
    (part_dir / "spec" / "schematic_spec.json").write_text(json.dumps(sch), encoding="utf-8")
    (part_dir / "spec" / "pcb_spec.json").write_text(json.dumps(pcb), encoding="utf-8")
    (part_dir / "spec" / "figures.json").write_text(json.dumps(figs), encoding="utf-8")


def _codes(issues) -> set[str]:
    return {i.code for i in issues}


def test_valid_fixture_passes_cleanly(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    rep = validate_part_dir(tmp_path)
    assert rep.ok
    assert rep.errors == []
    assert rep.warnings == []


def test_e01_provenance_and_e02_pin_integrity(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    pins_path = tmp_path / "spec" / "pins.json"
    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    # Missing provenance on pin 0, merged pin "3, 4", and has_exposed_pad mismatch
    pins["pins"][0]["source_page"] = None
    pins["pins"][0]["source_location"] = ""
    pins["pins"].append(
        {"pin_number": "3, 4", "pin_name": "IO", "io_type": "Input", "function": "Merged", "source_page": 1}
    )
    pins["has_exposed_pad"] = False
    pins_path.write_text(json.dumps(pins), encoding="utf-8")

    rep = validate_part_dir(tmp_path)
    errs = _codes(rep.errors)
    assert "E01_PROVENANCE" in errs
    assert "E02_PIN_INTEGRITY" in errs


def test_e03_pua_and_e04_imperial_tolerance(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    pcb_path = tmp_path / "spec" / "pcb_spec.json"
    pcb = json.loads(pcb_path.read_text(encoding="utf-8"))
    pcb["dimensions"][0]["tolerance"] = "150 mil"
    pcb["dimensions"][0]["feature"] = "Width [UNMAPPED:U+FFFF]"
    pcb_path.write_text(json.dumps(pcb), encoding="utf-8")

    rep = validate_part_dir(tmp_path)
    errs = _codes(rep.errors)
    assert "E03_NO_PUA_GARBAGE" in errs
    assert "E04_UNIT_TOLERANCE_SANITY" in errs


def test_e05_e06_e07_e08_and_exemptions(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    sch_path = tmp_path / "spec" / "schematic_spec.json"
    pcb_path = tmp_path / "spec" / "pcb_spec.json"
    pins_path = tmp_path / "spec" / "pins.json"

    sch = json.loads(sch_path.read_text(encoding="utf-8"))
    sch["absolute_maximum_ratings"] = []
    sch["power_rails"] = []
    sch["key_electrical_characteristics"] = []
    sch_path.write_text(json.dumps(sch), encoding="utf-8")

    pcb = json.loads(pcb_path.read_text(encoding="utf-8"))
    pcb["dimensions"] = []
    pcb_path.write_text(json.dumps(pcb), encoding="utf-8")

    rep = validate_part_dir(tmp_path)
    errs = _codes(rep.errors)
    assert {"E05_ABS_MAX_REQUIRED", "E06_POWER_RAIL_BOUNDS", "E07_ELECTRICAL_SPECS", "E08_PCB_DIMS_OR_DECLARED"} <= errs

    # Now declare missing_source_data exemptions with rendered checked_pages (discrete class allows 2 exemptions cleanly)
    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    pins["device_class"] = "discrete"
    pins_path.write_text(json.dumps(pins), encoding="utf-8")

    sch["missing_source_data"] = [
        {"field": "abs_max_ratings", "reason": "Not provided", "checked_pages": [1]},
        {"field": "key_electrical_characteristics", "reason": "Mechanical part", "checked_pages": [1]},
    ]
    pcb["missing_source_data"] = [
        {"field": "package_mechanical_outline", "reason": "Not provided", "checked_pages": [2]}
    ]
    sch_path.write_text(json.dumps(sch), encoding="utf-8")
    pcb_path.write_text(json.dumps(pcb), encoding="utf-8")

    rep2 = validate_part_dir(tmp_path)
    assert rep2.ok


def test_e09_figure_orphan_and_duplicate(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    # Copy exact bytes -> orphan + duplicate
    src = (tmp_path / "figures" / "fig_01_p01.png").read_bytes()
    (tmp_path / "figures" / "fig_orphan.png").write_bytes(src)

    rep = validate_part_dir(tmp_path)
    assert "E09_FIGURE_INTEGRITY" in _codes(rep.errors)


def test_e10_cross_check_unrendered_and_scanned_page_gate(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    sch_path = tmp_path / "spec" / "schematic_spec.json"
    sch = json.loads(sch_path.read_text(encoding="utf-8"))
    # Page 3 is scanned and NOT in rendered_pages.json; claiming page 3 inspected or citing page 3 triggers E10
    sch["cross_check"]["pages_visually_inspected"] = [1, 3]
    sch["cross_check"]["pinout_vs_schematic_status"] = "not_applicable_no_source"
    sch["absolute_maximum_ratings"][0]["source_page"] = 3
    sch_path.write_text(json.dumps(sch), encoding="utf-8")

    rep = validate_part_dir(tmp_path)
    e10_msgs = [e.message for e in rep.errors if e.code == "E10_CROSS_CHECK_GATE"]
    assert len(e10_msgs) >= 3  # missing na_reason + unrendered inspected + unrendered scanned ref


def test_all_warnings_w01_through_w08(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    pins_path = tmp_path / "spec" / "pins.json"
    sch_path = tmp_path / "spec" / "schematic_spec.json"
    pcb_path = tmp_path / "spec" / "pcb_spec.json"

    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    pins["part_number"] = "U1_TEST123_C12345"  # W04
    pins["available_variants_in_source"] = ["VAR_A", "VAR_B"]  # W05 (selected_variant & lcsc_id empty)
    # Numeric pin gap: 1 and 3 (pin 2 missing, not in omitted_pins) -> W06 (NOT error!)
    pins["pins"] = [
        {"pin_number": "1", "pin_name": "VCC", "io_type": "Power", "function": "Supply", "source_page": 1},
        {"pin_number": "3", "pin_name": "GND", "io_type": "Ground", "function": "Ground", "source_page": 1},
        {"pin_number": "EP", "pin_name": "EPAD", "io_type": "ThermalPad", "function": "Thermal", "source_page": 1},
    ]
    pins["source_conflicts"] = [
        {
            "conflict_type": "bom_vs_datasheet",
            "topic": "Port",
            "location_a": "BOM",
            "location_b": "DS",
            "resolution": "Follow DS",
        }
    ]  # W03
    pins_path.write_text(json.dumps(pins), encoding="utf-8")

    sch = json.loads(sch_path.read_text(encoding="utf-8"))
    sch["cross_check"]["pages_visually_inspected"] = [1]  # Page 2 is vector CAD & uninspected -> W01
    sch["external_components"][0]["connected_pins"] = ["NON_EXISTENT_PIN"]  # W07
    sch_path.write_text(json.dumps(sch), encoding="utf-8")

    pcb = json.loads(pcb_path.read_text(encoding="utf-8"))
    pcb["dimensions"][0]["source_page"] = 1  # so page 2 isn't referenced either -> triggers W01
    pcb["dimensions"][0]["nominal"] = "6.0"
    pcb["dimensions"][0]["tolerance"] = ""
    pcb["land_pattern_and_pad_notes"] = []
    pcb["missing_source_data"] = [{"field": "pcb_land_pattern", "reason": "Not in DS"}]  # W02
    pcb["pinout_view"] = "unspecified"  # W08
    pcb_path.write_text(json.dumps(pcb), encoding="utf-8")

    rep = validate_part_dir(tmp_path)
    assert rep.ok  # Warnings must NOT block validation!
    warns = _codes(rep.warnings)
    expected = {
        "W01_UNINSPECTED_CAD_PAGE",
        "W02_MISSING_LAND_PATTERN",
        "W03_SOURCE_CONFLICTS",
        "W04_PART_NUMBER_FILENAME",
        "W05_MULTI_VARIANT_AMBIGUITY",
        "W06_PIN_NUMBER_GAP",
        "W07_UNMATCHED_PIN_REF",
        "W08_VIEW_ORIENTATION_MISSING",
    }
    assert expected <= warns


def test_e11_value_grounding_digital_error_and_scanned_warning(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    sch_path = tmp_path / "spec" / "schematic_spec.json"
    sch = json.loads(sch_path.read_text(encoding="utf-8"))
    # 1. Hallucinated magnitude (250 vs 25) and dropped minus sign (20 vs -20) on digital page 1 -> E11 ERROR
    sch["key_electrical_characteristics"].append(
        {"parameter": "V(BR)CEO", "min_val": "250", "unit": "V", "source_page": 1}
    )
    sch["absolute_maximum_ratings"].append(
        {"parameter": "VDS", "max_val": "20", "unit": "V", "source_page": 1}
    )
    sch_path.write_text(json.dumps(sch), encoding="utf-8")

    rep = validate_part_dir(tmp_path)
    e11 = [e for e in rep.errors if e.code == "E11_VALUE_GROUNDING"]
    assert len(e11) == 2

    # 2. On scanned page 3 (rendered, with empty/noisy OCR text), unmatched numeric value -> W09 WARNING (not E11)
    _write_valid_fixture(tmp_path)
    (tmp_path / "_work" / "rendered_pages.json").write_text(
        json.dumps([{"page": 1, "file": "p001.png"}, {"page": 2, "file": "p002.png"}, {"page": 3, "file": "p003.png"}]),
        encoding="utf-8",
    )
    (tmp_path / "_work" / "pages_text" / "p003.txt").write_text("blurry scan", encoding="utf-8")
    sch2 = json.loads(sch_path.read_text(encoding="utf-8"))
    sch2["key_electrical_characteristics"].append(
        {"parameter": "RDS(on)", "typ_val": "48", "unit": "mΩ", "source_page": 3}
    )
    sch_path.write_text(json.dumps(sch2), encoding="utf-8")

    rep2 = validate_part_dir(tmp_path)
    assert rep2.ok
    assert "W09_VALUE_GROUNDING_UNVERIFIED" in _codes(rep2.warnings)


def test_e12_exemption_audit_and_expected_device_class_anchor(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    # Add expected_device_class='ic' and advisory_tags=['abs_max'] on page 1
    inspect_data = json.loads((tmp_path / "_work" / "inspect.json").read_text(encoding="utf-8"))
    inspect_data["expected_device_class"] = "ic"
    inspect_data["pages"][0]["advisory_tags"] = ["abs_max"]
    (tmp_path / "_work" / "inspect.json").write_text(json.dumps(inspect_data), encoding="utf-8")

    pins_path = tmp_path / "spec" / "pins.json"
    sch_path = tmp_path / "spec" / "schematic_spec.json"

    # Downgrade device_class to 'electromechanical' without class_override_reason -> E12 ERROR
    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    pins["device_class"] = "electromechanical"
    pins_path.write_text(json.dumps(pins), encoding="utf-8")
    rep = validate_part_dir(tmp_path)
    assert "E12_EXEMPTION_AUDIT" in _codes(rep.errors)

    # Provide class_override_reason -> downgrades to W10 WARNING
    pins["class_override_reason"] = "Actually a mechanical switch mislabeled U1"
    pins_path.write_text(json.dumps(pins), encoding="utf-8")
    rep2 = validate_part_dir(tmp_path)
    assert rep2.ok
    assert "W10_DEVICE_CLASS_OVERRIDE" in _codes(rep2.warnings)

    # Keep device_class='ic' and try to exempt E05 without checking tagged abs_max page 1 -> E12 ERROR
    pins["device_class"] = "ic"
    pins["class_override_reason"] = ""
    pins_path.write_text(json.dumps(pins), encoding="utf-8")
    sch = json.loads(sch_path.read_text(encoding="utf-8"))
    sch["absolute_maximum_ratings"] = []
    sch["missing_source_data"] = [{"field": "abs_max_ratings", "reason": "Missing", "checked_pages": [2]}]
    sch_path.write_text(json.dumps(sch), encoding="utf-8")
    rep3 = validate_part_dir(tmp_path)
    assert "E12_EXEMPTION_AUDIT" in _codes(rep3.errors)


def test_e01_expanded_provenance_range_and_concrete_location(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    sch_path = tmp_path / "spec" / "schematic_spec.json"
    sch = json.loads(sch_path.read_text(encoding="utf-8"))
    # Missing provenance on key_electrical_characteristics
    sch["key_electrical_characteristics"][0]["source_page"] = None
    sch["key_electrical_characteristics"][0]["source_location"] = "datasheet"  # vague placeholder
    # Out-of-range source_page on external_components
    sch["external_components"][0]["source_page"] = 99
    sch_path.write_text(json.dumps(sch), encoding="utf-8")

    rep = validate_part_dir(tmp_path)
    e01_msgs = [e.message for e in rep.errors if e.code == "E01_PROVENANCE"]
    assert len(e01_msgs) >= 2


def test_verify_part_sync_detects_all_drift_modes(tmp_path: Path) -> None:
    _write_valid_fixture(tmp_path)
    code, _ = render_part_dir(tmp_path, keep_work=False)
    assert code == 0
    assert verify_part_sync(tmp_path).ok

    # 1. Tamper spec/schematic_spec.json -> hash_mismatch
    sch_path = tmp_path / "spec" / "schematic_spec.json"
    orig_sch = sch_path.read_bytes()
    sch_path.write_text(sch_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    res1 = verify_part_sync(tmp_path)
    assert not res1.ok
    assert res1.reason == "stale_guides"
    assert {"file": "spec/schematic_spec.json", "reason": "hash_mismatch"} in res1.drift_files
    sch_path.write_bytes(orig_sch)
    assert verify_part_sync(tmp_path).ok

    # 2. Tamper guides/pcb_guide.md -> hash_mismatch
    pcb_md_path = tmp_path / "guides" / "pcb_guide.md"
    orig_md = pcb_md_path.read_bytes()
    pcb_md_path.write_text(pcb_md_path.read_text(encoding="utf-8") + "\n<!-- tampered -->\n", encoding="utf-8")
    res2 = verify_part_sync(tmp_path)
    assert not res2.ok
    assert {"file": "guides/pcb_guide.md", "reason": "hash_mismatch"} in res2.drift_files
    pcb_md_path.write_bytes(orig_md)
    assert verify_part_sync(tmp_path).ok

    # 3. Delete guides/pins.csv -> missing
    (tmp_path / "guides" / "pins.csv").unlink()
    res3 = verify_part_sync(tmp_path)
    assert not res3.ok
    assert {"file": "guides/pins.csv", "reason": "missing"} in res3.drift_files
