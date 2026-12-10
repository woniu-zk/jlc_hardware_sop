"""Contract test: the manifest v2 written by ``hw-intake`` stays consumable by ``batch-plan``.

This file is the hw-ds half of the cross-package contract. It uses a checked-in
fixture (no import of hw-intake, no extra dependency) so a reader-side regression
is caught here even though the writer lives in another package.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pymupdf

from hw_ds.batch_planner import create_batch_plan

FIXTURES = Path(__file__).parent / "fixtures"


def _make_pdf(path: Path, pages: int = 3) -> None:
    document = pymupdf.open()
    for index in range(pages):
        document.new_page().insert_text(
            (40, 40),
            f"Everest Semiconductor ES7210 Datasheet page {index + 1}\n"
            "Absolute Maximum Ratings: VCC max 6.0 V.\n",
        )
    document.save(str(path))
    document.close()


def _install_fixture(src: Path) -> None:
    shutil.copyfile(FIXTURES / "datasheets_manifest_v2.json", src / "datasheets_manifest.json")


def test_v2_manifest_provenance_fields_are_accepted(tmp_path: Path) -> None:
    src = tmp_path / "datasheet"
    out = tmp_path / "extracted"
    src.mkdir()
    _make_pdf(src / "U9_ES7210_C365743.pdf")
    _install_fixture(src)

    plan = create_batch_plan(src, out)

    assert plan["manifest_used"].endswith("datasheets_manifest.json")
    assert plan["summary"]["total_manifest_entries"] == 2
    assert plan["summary"]["valid_parts"] == 1
    assert plan["summary"]["missing_count"] == 1
    parts = [part for group in plan["groups"] for part in group["parts"]]
    assert [part["designator"] for part in parts] == ["U9"]
    assert parts[0]["model"] == "ES7210"
    assert parts[0]["lcsc_id"] == "C365743"

    missing = plan["missing_datasheets"][0]
    assert missing["designator"] == "U6"
    assert missing["error"].startswith("not_found")


def test_hidden_report_and_rejected_dirs_are_not_parts(tmp_path: Path) -> None:
    src = tmp_path / "datasheet"
    out = tmp_path / "extracted"
    src.mkdir()
    _make_pdf(src / "U9_ES7210_C365743.pdf")
    _install_fixture(src)

    intake_dir = src / ".intake"
    intake_dir.mkdir()
    (intake_dir / "acquisition_report.json").write_text(
        json.dumps({"schema_version": "1", "items": []}),
        encoding="utf-8",
    )
    rejected = src / "_rejected"
    rejected.mkdir()
    _make_pdf(rejected / "wrong_part.pdf")
    superseded = src / "_superseded"
    superseded.mkdir()
    _make_pdf(superseded / "old_revision.pdf")

    plan = create_batch_plan(src, out)

    assert plan["summary"]["valid_parts"] == 1
    parts = [part for group in plan["groups"] for part in group["parts"]]
    assert [Path(part["input_paths"][0]).name for part in parts] == ["U9_ES7210_C365743.pdf"]


def test_legacy_v1_array_still_works(tmp_path: Path) -> None:
    src = tmp_path / "datasheet"
    out = tmp_path / "extracted"
    src.mkdir()
    _make_pdf(src / "U1_MCU.pdf")
    (src / "datasheets_manifest.json").write_text(
        json.dumps([{"designator": "U1", "model": "TEST-MCU", "filename": "U1_MCU.pdf", "ok": True}]),
        encoding="utf-8",
    )

    plan = create_batch_plan(src, out)

    assert plan["summary"]["valid_parts"] == 1
    assert plan["summary"]["missing_count"] == 0
