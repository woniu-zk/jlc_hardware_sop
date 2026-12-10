"""Tests for v3.0 dual-track renderer, slim manifest/audit split, dedup rendering, strict sync & migrate-v3."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pymupdf
from PIL import Image

from hw_ds.cli import main as cli_main
from hw_ds.inspector import compute_file_sha256, inspect_sources
from hw_ds.project_index import build_project_index
from hw_ds.renderer import migrate_v2_to_v3, render_part_dir, sync_part_dir
from hw_ds.validator import verify_part_sync


def _make_digital_datasheet_pdf(path: Path) -> None:
    doc = pymupdf.open()
    p1 = doc.new_page()
    p1.insert_text(
        (40, 40),
        "TEST123 Datasheet\n"
        "Absolute Maximum Ratings: VCC max 6.0 V.\n"
        "Recommended Operating Conditions: VCC 2.7 V to 5.5 V.\n"
        "Electrical Characteristics: IQ typ 10 uA, IQ sleep 12 uA.\n",
    )
    p2 = doc.new_page()
    p2.insert_text(
        (40, 40),
        "Package Mechanical Outline QFN-4\n"
        "Body X: 3.00 +/- 0.10 mm\n",
    )
    doc.save(str(path))
    doc.close()


def test_renderer_dual_track_dedup_slim_manifest_lf_and_cleanup(tmp_path: Path, make_valid_part) -> None:
    make_valid_part(tmp_path)
    # Add conflict to spec/pins.json and multi-line DFM alert + duplicate page prefix provenance
    pins_path = tmp_path / "spec" / "pins.json"
    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    pins["designator_hint"] = "Q3, Q4, Q5"
    pins["lcsc_id"] = "C5122001"
    pins["source_conflicts"] = [
        {
            "conflict_type": "bom_vs_datasheet",
            "topic": "Acoustic Port",
            "location_a": "manifest: top-port",
            "location_b": "datasheet p.1: bottom-port",
            "resolution": "Use bottom-port per datasheet",
        }
    ]
    pins_path.write_text(json.dumps(pins), encoding="utf-8")

    sch_path = tmp_path / "spec" / "schematic_spec.json"
    sch = json.loads(sch_path.read_text(encoding="utf-8"))
    sch["absolute_maximum_ratings"][0]["source_location"] = "p.1 Table 6.1 Abs Max"
    sch["power_rails"][0]["source_location"] = "§6.3 Recommended"
    sch_path.write_text(json.dumps(sch), encoding="utf-8")

    pcb_path = tmp_path / "spec" / "pcb_spec.json"
    pcb = json.loads(pcb_path.read_text(encoding="utf-8"))
    pcb["dimensions"][0]["source_location"] = "p.2 DSJ Drawing"
    pcb["jlc_dfm_alerts"] = [
        "CRITICAL (Via-in-Pad Ø0.20 mm Drill & Resin Plugging): Full multi-line explanation line 1.\nSecond line detail that must NOT appear in top WARNING."
    ]
    pcb_path.write_text(json.dumps(pcb), encoding="utf-8")

    # Add a PCB figure as well
    Image.new("RGB", (90, 90), (240, 200, 180)).save(tmp_path / "figures" / "fig_02_p02.png")
    figs_path = tmp_path / "spec" / "figures.json"
    figs = json.loads(figs_path.read_text(encoding="utf-8"))
    figs["figures"].append(
        {
            "figure_id": "fig_02",
            "file_name": "figures/fig_02_p02.png",
            "source_page": 2,
            "figure_type": "land_pattern",
            "title": "Land Pattern",
            "summary": "Recommended pads",
        }
    )
    figs_path.write_text(json.dumps(figs), encoding="utf-8")

    code, payload = render_part_dir(tmp_path, keep_work=False)
    assert code == 0
    assert payload["status"] == "verified"
    assert payload["work_cleaned"] is True
    assert not (tmp_path / "_work").exists()

    # 1. Clean dual-track root directory: ONLY manifest.json, spec/, guides/, figures/
    root_names = sorted(p.name for p in tmp_path.iterdir())
    assert root_names == ["figures", "guides", "manifest.json", "spec"]
    assert not (tmp_path / "figures_index.json").exists()
    assert not (tmp_path / "figures_notes.json").exists()

    # 2. Slim manifest.json (<= 50 lines) + full spec/audit.json split
    manifest_raw = (tmp_path / "manifest.json").read_text(encoding="utf-8")
    assert len(manifest_raw.splitlines()) <= 50
    manifest = json.loads(manifest_raw)
    assert manifest["schema_version"] == "3.0"
    assert manifest["designators"] == ["Q3", "Q4", "Q5"]
    assert manifest["counts"]["figures"] == 2
    assert manifest["counts"]["conflicts"] == 1
    assert manifest["has_critical_dfm"] is True
    assert "audit_trail" not in manifest
    assert "jlc_dfm_alerts" not in manifest
    assert set(manifest["spec_hashes"].keys()) == {
        "spec/pins.json",
        "spec/schematic_spec.json",
        "spec/pcb_spec.json",
        "spec/figures.json",
    }
    assert set(manifest["guide_hashes"].keys()) == {
        "guides/pins.csv",
        "guides/schematic_guide.md",
        "guides/pcb_guide.md",
    }

    audit = json.loads((tmp_path / "spec" / "audit.json").read_text(encoding="utf-8"))
    assert audit["audit_trail"]["rendered_pages"] == [1, 2]
    assert audit["audit_trail"]["vector_cad_pages"] == [2]
    assert len(audit["source_conflicts"]) == 1
    assert len(audit["jlc_dfm_alerts"]) == 1

    # 3. Verify guides/pins.csv has all 13 columns and pure LF line endings
    csv_bytes = (tmp_path / "guides" / "pins.csv").read_bytes()
    assert b"\r\n" not in csv_bytes
    with (tmp_path / "guides" / "pins.csv").open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 3
    assert len(rows[0].keys()) == 13
    assert rows[0]["schematic_note"] == "Decouple with 100nF"

    # 4. Verify guides/schematic_guide.md: NO full pin table, points to pins.csv, ERC summary, no duplicate p.N p.N, ../figures/
    sch_bytes = (tmp_path / "guides" / "schematic_guide.md").read_bytes()
    assert b"\r\n" not in sch_bytes
    sch_md = sch_bytes.decode("utf-8")
    assert "## 1. Pinout & ERC Summary" in sch_md
    assert "| Pin | Name | I/O |" not in sch_md
    assert "[pins.csv](pins.csv)" in sch_md
    assert "`tie_to_vdd`: 1(VCC)" in sch_md
    assert "`tie_to_gnd`: EP(EPAD)" in sch_md
    assert "p.1 p.1" not in sch_md
    assert "p.1 Table 6.1 Abs Max" in sch_md
    assert "p.1 §6.3 Recommended" in sch_md
    assert "](../figures/fig_01_p01.png)" in sch_md

    # 5. Verify guides/pcb_guide.md: 1-line DFM summary in top WARNING, full text ONLY in DFM section, no duplicate p.2 p.2, ../figures/
    pcb_bytes = (tmp_path / "guides" / "pcb_guide.md").read_bytes()
    assert b"\r\n" not in pcb_bytes
    pcb_md = pcb_bytes.decode("utf-8")
    top_banner = pcb_md.split("## 1.")[0]
    assert "**[JLC DFM]** CRITICAL (Via-in-Pad Ø0.20 mm Drill & Resin Plugging) — see §" in top_banner
    assert "Second line detail that must NOT appear in top WARNING." not in top_banner
    assert "Second line detail that must NOT appear in top WARNING." in pcb_md
    assert "p.2 p.2" not in pcb_md
    assert "p.2 DSJ Drawing" in pcb_md
    assert "](../figures/fig_02_p02.png)" in pcb_md

    # 6. Dynamic consecutive section numbering with zero gaps
    for md in (sch_md, pcb_md):
        assert "> [!WARNING]" in md
        assert "bom_vs_datasheet" in md
        nums = [int(m) for m in re.findall(r"^## (\d+)\. ", md, flags=re.MULTILINE)]
        assert nums == list(range(1, len(nums) + 1))

    # 7. Dual-track sync check passes
    assert verify_part_sync(tmp_path).ok


def test_renderer_validation_failure_preserves_work_and_writes_slim_failed_manifest(tmp_path: Path, make_valid_part) -> None:
    make_valid_part(tmp_path)
    # Break pin_count -> E02 error
    pins_path = tmp_path / "spec" / "pins.json"
    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    pins["pin_count"] = 99
    pins_path.write_text(json.dumps(pins), encoding="utf-8")

    code, payload = render_part_dir(tmp_path, keep_work=False)
    assert code == 2
    assert payload["error_count"] >= 1
    assert payload["retry_exhausted"] is False
    assert (tmp_path / "_work").exists()
    assert not (tmp_path / "manifest.json").exists()

    # 2nd and 3rd failed attempts exhaust retries and emit slim failed_validation manifest + spec/audit.json while keeping _work/
    code2, payload2 = render_part_dir(tmp_path, keep_work=False, max_attempts=3)
    assert code2 == 2 and payload2["retry_exhausted"] is False
    code3, payload3 = render_part_dir(tmp_path, keep_work=False, max_attempts=3)
    assert code3 == 2
    assert payload3["retry_exhausted"] is True
    assert payload3["status"] == "failed_validation"
    assert (tmp_path / "_work").exists()

    failed_manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert failed_manifest["status"] == "failed_validation"
    assert failed_manifest["attempts"] == 3
    assert "E02_PIN_INTEGRITY" in failed_manifest["error_codes"]
    assert "last_errors" not in failed_manifest

    failed_audit = json.loads((tmp_path / "spec" / "audit.json").read_text(encoding="utf-8"))
    assert len(failed_audit["last_errors"]) >= 1
    assert len(failed_audit["validation_history"]) == 3


def test_renderer_deterministic_jlc_dfm_engine(tmp_path: Path, make_valid_part) -> None:
    make_valid_part(tmp_path)
    pcb_path = tmp_path / "spec" / "pcb_spec.json"
    pcb = json.loads(pcb_path.read_text(encoding="utf-8"))
    pcb["dfm_facts"] = {
        "min_via_drill_mm": 0.20,
        "has_via_in_pad": True,
        "recommended_stencil_um": 150.0,
        "no_wash_or_ultrasonic_ban": True,
        "msl_level": "MSL 3",
        "source_page": 2,
    }
    pcb["jlc_dfm_alerts"] = []  # LLM writes nothing; engine computes deterministically
    pcb_path.write_text(json.dumps(pcb), encoding="utf-8")

    code, _payload = render_part_dir(tmp_path, keep_work=False)
    assert code == 0
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["jlc_capability_version"] == "2026-Q4"
    assert manifest["counts"]["jlc_dfm_alerts"] >= 4
    assert manifest["has_critical_dfm"] is True

    audit = json.loads((tmp_path / "spec" / "audit.json").read_text(encoding="utf-8"))
    joined = "\n".join(audit["jlc_dfm_alerts"])
    assert "[JLC-2026-Q4]" in joined
    assert "0.20mm" in joined
    assert "150µm" in joined
    assert "免洗" in joined
    assert "MSL 3" in joined


def test_strict_sync_enforces_e11_preserves_guides_on_failure_and_recovers(tmp_path: Path, make_valid_part) -> None:
    src_dir = tmp_path / "datasheets"
    out_dir = tmp_path / "extracted"
    src_dir.mkdir()
    pdf_path = src_dir / "U1_TEST123_C100.pdf"
    other_pdf = src_dir / "OTHER.pdf"
    _make_digital_datasheet_pdf(pdf_path)
    _make_digital_datasheet_pdf(other_pdf)
    # Make other_pdf have different content/hash
    doc = pymupdf.open()
    doc.new_page().insert_text((40, 40), "Different datasheet 99V")
    doc.save(str(other_pdf))
    doc.close()

    part_dir = out_dir / "U1_TEST123"
    make_valid_part(part_dir)
    # Run real inspect so inspect.json has real PDF source_sha256 & source_filename
    inspect_sources([pdf_path], part_dir, part_name="TEST123", designator="U1", lcsc_id="C100")
    pins_path = part_dir / "spec" / "pins.json"
    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    pins["designator_hint"] = "U1"
    pins["lcsc_id"] = "C100"
    pins_path.write_text(json.dumps(pins), encoding="utf-8")

    code, _ = render_part_dir(part_dir, keep_work=False)
    assert code == 0
    assert not (part_dir / "_work").exists()

    orig_guide_bytes = (part_dir / "guides" / "schematic_guide.md").read_bytes()
    orig_manifest_bytes = (part_dir / "manifest.json").read_bytes()

    # 1. Wrong source PDF SHA -> exit 1
    code_bad_src, payload_bad_src = sync_part_dir(part_dir, other_pdf)
    assert code_bad_src == 1
    assert payload_bad_src["status"] == "source_sha_mismatch"

    # 2. Tamper spec/schematic_spec.json with value NOT in PDF (999) -> E11 blocks sync (exit 2) & preserves guides
    sch_path = part_dir / "spec" / "schematic_spec.json"
    sch = json.loads(sch_path.read_text(encoding="utf-8"))
    sch["key_electrical_characteristics"][0]["typ_val"] = "999"
    sch_path.write_text(json.dumps(sch), encoding="utf-8")

    # Project index immediately flags stale_guides
    idx_stale = build_project_index(out_dir)
    assert idx_stale["stats"]["verified_parts"] == 0
    assert idx_stale["stats"]["stale_guides_count"] == 1

    code_fail, payload_fail = sync_part_dir(part_dir, pdf_path)
    assert code_fail == 2
    assert any(e["code"] == "E11_VALUE_GROUNDING" for e in payload_fail["errors"])
    assert not (part_dir / "_work").exists()
    # Original guides & manifest hashes were NOT overwritten on failed sync
    assert (part_dir / "guides" / "schematic_guide.md").read_bytes() == orig_guide_bytes
    assert (part_dir / "manifest.json").read_bytes() == orig_manifest_bytes

    # 3. Change value to a legitimate number present on PDF page 1 (12 uA) -> sync passes (exit 0) and recovers index
    sch["key_electrical_characteristics"][0]["typ_val"] = "12"
    sch_path.write_text(json.dumps(sch), encoding="utf-8")

    code_ok = cli_main(["sync", str(part_dir), "--source", str(pdf_path)])
    assert code_ok == 0
    assert not (part_dir / "_work").exists()
    assert verify_part_sync(part_dir).ok
    assert "12" in (part_dir / "guides" / "schematic_guide.md").read_text(encoding="utf-8")

    audit = json.loads((part_dir / "spec" / "audit.json").read_text(encoding="utf-8"))
    assert len(audit["sync_history"]) == 1
    assert audit["sync_history"][0]["reason"] == "manual_sync"

    idx_recovered = build_project_index(out_dir)
    assert idx_recovered["stats"]["verified_parts"] == 1
    assert idx_recovered["stats"]["stale_guides_count"] == 0
    assert "U1" in idx_recovered["by_designator"]


def test_migrate_v2_to_v3_dry_run_and_full_migration(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheets"
    out_dir = tmp_path / "extracted"
    src_dir.mkdir()
    pdf_path = src_dir / "U3_TEST123_C15483.pdf"
    _make_digital_datasheet_pdf(pdf_path)
    pdf_sha = compute_file_sha256(pdf_path)

    # Construct a legacy v2.0 flat part directory
    part_dir = out_dir / "U3_TEST123"
    (part_dir / "figures").mkdir(parents=True)
    Image.new("RGB", (80, 80), (180, 200, 220)).save(part_dir / "figures" / "fig_01_p01.png")

    (part_dir / "pins.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "part_number": "TEST123",
                "designator_hint": "U3",
                "lcsc_id": "C15483",
                "device_class": "ic",
                "package_or_connector": "QFN-4 + EP",
                "summary": "Legacy v2 IC",
                "pin_count": 2,
                "has_exposed_pad": True,
                "omitted_pins": [],
                "pins": [
                    {"pin_number": "1", "pin_name": "VCC", "io_type": "Power", "function": "Supply", "source_page": 1},
                    {"pin_number": "EP", "pin_name": "GND", "io_type": "ThermalPad", "function": "Thermal pad", "source_page": 1},
                ],
            }
        ),
        encoding="utf-8",
    )
    (part_dir / "schematic_spec.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "part_number": "TEST123",
                "absolute_maximum_ratings": [{"parameter": "VCC", "max_val": "6.0", "unit": "V", "source_page": 1}],
                "power_rails": [{"rail_name": "VCC", "voltage_min": "2.7V", "voltage_max": "5.5V", "source_page": 1}],
                "key_electrical_characteristics": [{"parameter": "IQ", "typ_val": "10", "unit": "µA", "source_page": 1}],
                "cross_check": {
                    "pinout_vs_schematic_status": "passed",
                    "dimensions_vs_drawing_status": "passed",
                    "units_and_magnitude_status": "passed",
                    "pages_visually_inspected": [1, 2],
                },
            }
        ),
        encoding="utf-8",
    )
    (part_dir / "pcb_spec.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "part_number": "TEST123",
                "package_or_connector_type": "QFN-4",
                "pinout_view": "top_view",
                "land_pattern_view": "top_view",
                "dimensions": [{"feature": "Body X", "nominal": "3.00", "tolerance": "±0.10", "unit": "mm", "source_page": 2}],
                "land_pattern_and_pad_notes": ["Standard pad"],
            }
        ),
        encoding="utf-8",
    )
    (part_dir / "figures_notes.json").write_text(
        json.dumps(
            {
                "figures": [
                    {
                        "figure_id": "fig_01",
                        "file_name": "figures/fig_01_p01.png",
                        "source_page": 1,
                        "figure_type": "pinout_diagram",
                        "title": "Pinout",
                        "summary": "Pinout diagram",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    # Legacy v2 redundant/root files
    (part_dir / "figures_index.json").write_text("[]", encoding="utf-8")
    (part_dir / "pins.csv").write_text("old", encoding="utf-8")
    (part_dir / "schematic_guide.md").write_text("old", encoding="utf-8")
    (part_dir / "pcb_guide.md").write_text("old", encoding="utf-8")
    (part_dir / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "status": "verified",
                "part_number": "TEST123",
                "designator_hint": "U3",
                "lcsc_id": "C15483",
                "source_sha256": pdf_sha,
                "audit_trail": {"rendered_pages": [1, 2], "cropped_figures": [{"figure_id": "fig_01"}]},
            }
        ),
        encoding="utf-8",
    )

    # 1. Dry-run previews without modifying files
    code_dry, res_dry = migrate_v2_to_v3(out_dir, src_dir, dry_run=True)
    assert code_dry == 0
    assert res_dry["summary"]["dry_run_ready"] == 1
    assert (part_dir / "figures_index.json").exists()
    assert not (part_dir / "spec").exists()

    # 2. Real migration via CLI
    code_mig = cli_main(["migrate-v3", str(out_dir), "--src-dir", str(src_dir)])
    assert code_mig == 0
    assert sorted(p.name for p in part_dir.iterdir()) == ["figures", "guides", "manifest.json", "spec"]
    assert not (part_dir / "figures_index.json").exists()
    assert not (part_dir / "figures_notes.json").exists()
    assert verify_part_sync(part_dir).ok

    # All 4 spec JSONs upgraded to schema_version 3.0
    for rel in ("spec/pins.json", "spec/schematic_spec.json", "spec/pcb_spec.json", "spec/figures.json"):
        assert json.loads((part_dir / rel).read_text(encoding="utf-8"))["schema_version"] == "3.0"

    # Re-running migrate-v3 is idempotent (already_v3)
    code_again, res_again = migrate_v2_to_v3(out_dir, src_dir)
    assert code_again == 0
    assert res_again["summary"]["already_v3"] == 1

    # Project index passes cleanly
    idx = build_project_index(out_dir)
    assert idx["stats"]["verified_parts"] == 1
    assert idx["stats"]["failed_or_unverified_count"] == 0
    assert idx["by_designator"]["U3"]["guides_dir"] == "U3_TEST123/guides"
