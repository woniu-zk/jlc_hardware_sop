"""Tests for batch_planner (relative paths, missing_datasheets, grouping, resume, resync_required) & project_index (dual inverted index, drift hard-blocking & 4 tables)."""

from __future__ import annotations

import json
from pathlib import Path

import pymupdf

from hw_ds.batch_planner import create_batch_plan
from hw_ds.inspector import inspect_sources
from hw_ds.project_index import build_project_index
from hw_ds.renderer import render_part_dir, sync_part_dir


def _make_pdf(path: Path, pages: int) -> None:
    doc = pymupdf.open()
    for i in range(pages):
        doc.new_page().insert_text(
            (40, 40),
            f"Page {i + 1}\n"
            "Absolute Maximum Ratings: VCC max 6.0 V.\n"
            "Operating Range: VCC 2.7 V to 5.5 V.\n"
            "Electrical Characteristics: IQ typ 10 uA.\n"
            "Body X: 3.00 +/- 0.10 mm.\n",
        )
    doc.save(str(path))
    doc.close()


def test_batch_plan_relative_paths_missing_grouping_and_resume(tmp_path: Path, make_valid_part) -> None:
    src = tmp_path / "datasheets"
    out = tmp_path / "extracted"
    src.mkdir()

    _make_pdf(src / "U1_MCU_C100.pdf", pages=10)
    _make_pdf(src / "D1_DIODE_C200.pdf", pages=3)
    _make_pdf(src / "Q1-Q2_NPN_C300.pdf", pages=4)
    (src / "README.md").write_text("# ignored", encoding="utf-8")

    manifest = [
        {
            "designator": "U1",
            "lcsc_id": "C100",
            "model": "TEST-MCU",
            "role": "Main MCU",
            "filename": "U1_MCU_C100.pdf",
            "path": "Z:\\DEAD_OLD_PATH\\U1_MCU_C100.pdf",
            "ok": True,
        },
        {
            "designator": "U6",
            "lcsc_id": "C28925",
            "model": "PN532",
            "role": "NFC",
            "filename": "",
            "path": "",
            "ok": False,
            "error": "HTTP 404",
        },
        {
            "designator": "D1",
            "lcsc_id": "C200",
            "model": "SS34",
            "role": "Schottky diode",
            "filename": "D1_DIODE_C200.pdf",
            "path": "Z:\\DEAD_OLD_PATH\\D1_DIODE_C200.pdf",
            "ok": True,
        },
        {
            "designator": "Q1, Q2",
            "lcsc_id": "C300",
            "model": "S8050",
            "role": "NPN transistor",
            "filename": "Q1-Q2_NPN_C300.pdf",
            "path": "Z:\\DEAD_OLD_PATH\\Q1-Q2_NPN_C300.pdf",
            "ok": True,
        },
    ]
    (src / "datasheets_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    plan = create_batch_plan(src, out)
    assert plan["summary"]["valid_parts"] == 3
    assert plan["summary"]["missing_count"] == 1
    assert plan["missing_datasheets"][0]["designator"] == "U6"

    # U1 is complex_ic (1:1); D1 and Q1-Q2 are packed into 1 discrete_simple group
    group_types = [g["group_type"] for g in plan["groups"]]
    assert group_types == ["complex_ic", "discrete_simple"]
    assert len(plan["groups"][1]["parts"]) == 2

    # Create a truly verified v3.0 U1 with matching sha & intact dual-track hashes, and interrupted D1 (_work exists)
    u1_part = plan["groups"][0]["parts"][0]
    u1_dir = Path(u1_part["output_dir"])
    make_valid_part(u1_dir)
    inspect_sources([src / "U1_MCU_C100.pdf"], u1_dir, part_name="TEST-MCU", designator="U1", lcsc_id="C100")
    assert render_part_dir(u1_dir)[0] == 0

    d1_part = plan["groups"][1]["parts"][0]
    (Path(d1_part["output_dir"]) / "_work").mkdir(parents=True)

    plan2 = create_batch_plan(src, out)
    actions = {p["part_slug"]: p["action"] for g in plan2["groups"] for p in g["parts"]}
    assert actions[u1_part["part_slug"]] == "skip_verified"
    assert actions[d1_part["part_slug"]] == "resume_or_retry"

    # Tamper U1 guides/pcb_guide.md -> batch-plan detects resync_required (instead of blind skip or full re-extract)
    (u1_dir / "guides" / "pcb_guide.md").write_text("tampered\n", encoding="utf-8")
    plan_drift = create_batch_plan(src, out)
    actions_drift = {p["part_slug"]: p["action"] for g in plan_drift["groups"] for p in g["parts"]}
    assert actions_drift[u1_part["part_slug"]] == "resync_required"
    assert plan_drift["summary"]["resync_required_parts"] == 1

    # --force overrides skip_verified / resync_required
    plan3 = create_batch_plan(src, out, force=True)
    actions3 = {p["part_slug"]: p["action"] for g in plan3["groups"] for p in g["parts"]}
    assert actions3[u1_part["part_slug"]] == "extract"


def test_project_index_dual_inverted_and_4_tables(tmp_path: Path, make_valid_part) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / "batch_plan.json").write_text(
        json.dumps(
            {
                "missing_datasheets": [
                    {"designator": "U6", "lcsc_id": "C28925", "model": "PN532", "role": "NFC", "error": "404"},
                    {"designator": "J3", "lcsc_id": "C40520172", "model": "FPC24", "role": "FPC", "error": "No URL"},
                ]
            }
        ),
        encoding="utf-8",
    )

    # Create a verified v3.0 part
    p1_dir = out / "Q3-Q5_AO3401A"
    make_valid_part(p1_dir)
    pins_path = p1_dir / "spec" / "pins.json"
    pins1 = json.loads(pins_path.read_text(encoding="utf-8"))
    pins1["part_number"] = "AO3401A"
    pins1["designator_hint"] = "Q3, Q4, Q5"
    pins1["lcsc_id"] = "C5122001"
    pins_path.write_text(json.dumps(pins1), encoding="utf-8")

    sch_path = p1_dir / "spec" / "schematic_spec.json"
    sch1 = json.loads(sch_path.read_text(encoding="utf-8"))
    sch1["interfaces"] = [
        {
            "interface_name": "I2C",
            "signals": ["SDA", "SCL"],
            "logic_voltage": "3.3V",
            "address_or_id_config": "0x6A",
            "source_page": 1,
        }
    ]
    sch_path.write_text(json.dumps(sch1), encoding="utf-8")
    assert render_part_dir(p1_dir)[0] == 0

    idx = build_project_index(out)
    assert idx["schema_version"] == "3.0"
    assert idx["stats"]["verified_parts"] == 1
    assert idx["stats"]["stale_guides_count"] == 0
    assert idx["stats"]["missing_datasheets_count"] == 2
    assert set(idx["by_designator"].keys()) == {"Q3", "Q4", "Q5"}
    assert "C5122001" in idx["by_lcsc_id"]
    assert idx["parts"]["Q3-Q5_AO3401A"]["guides_dir"] == "Q3-Q5_AO3401A/guides"
    assert idx["by_designator"]["Q3"]["guides_dir"] == "Q3-Q5_AO3401A/guides"
    assert idx["by_lcsc_id"]["C5122001"]["guides_dir"] == "Q3-Q5_AO3401A/guides"

    summary_md = (out / "bom_hardware_summary.md").read_text(encoding="utf-8")
    assert "## 1." in summary_md
    assert "## 2." in summary_md
    assert "## 3." in summary_md
    assert "## 4." in summary_md
    assert "PN532" in summary_md
    assert "C40520172" in summary_md
    assert "0x6A" in summary_md


def test_project_index_hard_blocks_all_three_drift_scenarios(tmp_path: Path, make_valid_part) -> None:
    src = tmp_path / "datasheets"
    out = tmp_path / "extracted"
    src.mkdir()
    pdf = src / "U1_TEST123_C100.pdf"
    _make_pdf(pdf, pages=2)

    # Create 3 verified parts for the 3 drift scenarios
    for slug, des, lcsc in (
        ("U1_EDIT_SPEC", "U1", "C101"),
        ("U2_EDIT_GUIDE", "U2", "C102"),
        ("U3_DEL_CSV", "U3", "C103"),
    ):
        pdir = out / slug
        make_valid_part(pdir)
        inspect_sources([pdf], pdir, part_name=slug, designator=des, lcsc_id=lcsc)
        pins_path = pdir / "spec" / "pins.json"
        pins = json.loads(pins_path.read_text(encoding="utf-8"))
        pins["part_number"] = slug
        pins["designator_hint"] = des
        pins["lcsc_id"] = lcsc
        pins_path.write_text(json.dumps(pins), encoding="utf-8")
        assert render_part_dir(pdir)[0] == 0

    # Scenario 1: manually edit spec/*.json
    s1 = out / "U1_EDIT_SPEC" / "spec" / "schematic_spec.json"
    s1.write_text(s1.read_text(encoding="utf-8") + "\n", encoding="utf-8")

    # Scenario 2: manually edit guides/*.md
    g2 = out / "U2_EDIT_GUIDE" / "guides" / "schematic_guide.md"
    g2.write_text(g2.read_text(encoding="utf-8") + "\nManual edit\n", encoding="utf-8")

    # Scenario 3: delete guides/pins.csv
    (out / "U3_DEL_CSV" / "guides" / "pins.csv").unlink()

    idx = build_project_index(out)
    assert idx["stats"]["verified_parts"] == 0
    assert idx["stats"]["stale_guides_count"] == 3
    assert idx["parts"] == {}
    assert idx["by_designator"] == {}
    assert idx["by_lcsc_id"] == {}

    failed_by_slug = {f["part_slug"]: f for f in idx["failed_or_unverified"]}
    assert set(failed_by_slug.keys()) == {"U1_EDIT_SPEC", "U2_EDIT_GUIDE", "U3_DEL_CSV"}
    for slug, entry in failed_by_slug.items():
        assert entry["status"] == "stale_guides"
        assert "STALE_GUIDES" in entry["error_codes"]
        assert "hw-ds sync" in entry["fix_command"]

    assert {"file": "spec/schematic_spec.json", "reason": "hash_mismatch"} in failed_by_slug["U1_EDIT_SPEC"]["drift_files"]
    assert {"file": "guides/schematic_guide.md", "reason": "hash_mismatch"} in failed_by_slug["U2_EDIT_GUIDE"]["drift_files"]
    assert {"file": "guides/pins.csv", "reason": "missing"} in failed_by_slug["U3_DEL_CSV"]["drift_files"]

    summary_md = (out / "bom_hardware_summary.md").read_text(encoding="utf-8")
    assert "stale_guides" in summary_md
    assert "hw-ds sync" in summary_md

    # Recover U3 via strict sync and verify it returns to verified index
    assert sync_part_dir(out / "U3_DEL_CSV", pdf)[0] == 0
    idx2 = build_project_index(out)
    assert idx2["stats"]["verified_parts"] == 1
    assert idx2["stats"]["stale_guides_count"] == 2
    assert "U3" in idx2["by_designator"]
    assert "C103" in idx2["by_lcsc_id"]


def test_project_index_surfaces_failed_validation_and_incomplete_parts(tmp_path: Path) -> None:
    out = tmp_path / "out_fail"
    out.mkdir()
    (out / "batch_plan.json").write_text(
        json.dumps(
            {
                "missing_datasheets": [],
                "groups": [
                    {
                        "group_id": "G01",
                        "parts": [
                            {"part_slug": "U1_FAILED", "model": "BAD_IC", "designator": "U1", "lcsc_id": "C111"},
                            {"part_slug": "U2_NEVER_RAN", "model": "SKIP_IC", "designator": "U2", "lcsc_id": "C222"},
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    u1_dir = out / "U1_FAILED"
    (u1_dir / "spec").mkdir(parents=True)
    (u1_dir / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "3.0",
                "status": "failed_validation",
                "part_number": "BAD_IC",
                "designator_hint": "U1",
                "lcsc_id": "C111",
                "attempts": 3,
                "max_attempts": 3,
                "error_codes": ["E11_VALUE_GROUNDING"],
            }
        ),
        encoding="utf-8",
    )
    (u1_dir / "spec" / "audit.json").write_text(
        json.dumps(
            {
                "schema_version": "3.0",
                "part_number": "BAD_IC",
                "last_errors": [{"code": "E11_VALUE_GROUNDING", "severity": "ERROR", "message": "mismatch"}],
            }
        ),
        encoding="utf-8",
    )

    idx = build_project_index(out)
    assert idx["stats"]["failed_or_unverified_count"] == 2
    statuses = {f["part_slug"]: f["status"] for f in idx["failed_or_unverified"]}
    assert statuses == {"U1_FAILED": "failed_validation", "U2_NEVER_RAN": "unverified_incomplete"}
    summary_md = (out / "bom_hardware_summary.md").read_text(encoding="utf-8")
    assert "> [!CAUTION]" in summary_md
    assert "E11_VALUE_GROUNDING" in summary_md
    assert "U2_NEVER_RAN" in summary_md or "SKIP_IC" in summary_md
