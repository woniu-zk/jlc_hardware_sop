"""Tests for unified inspector: PDF repair, encryption unlock, dual-class vector detection, tables, image/XLSX/CSV/JSON."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

import openpyxl
import pymupdf
import pytest
from openpyxl.drawing.image import Image as XLImage
from PIL import Image

from hw_ds.inspector import inspect_sources


def _make_sample_pdf(path: Path) -> None:
    doc = pymupdf.open()

    # Page 1: normal text + table
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((50, 60), "Pin Configuration and Description", fontsize=14)
    # Draw a 3x2 table grid with text
    x_cols = [50, 150, 300]
    y_rows = [100, 130, 160, 190]
    for y in y_rows:
        p1.draw_line((x_cols[0], y), (x_cols[-1], y))
    for x in x_cols:
        p1.draw_line((x, y_rows[0]), (x, y_rows[-1]))
    p1.insert_text((60, 120), "Pin")
    p1.insert_text((160, 120), "Name")
    p1.insert_text((60, 150), "1")
    p1.insert_text((160, 150), "VCC")
    p1.insert_text((60, 180), "2")
    p1.insert_text((160, 180), "GND")

    # Page 2: zero-text pure vector CAD page (>=80 drawings, <80 chars)
    p2 = doc.new_page(width=595, height=842)
    for i in range(90):
        p2.draw_line((50 + i * 2, 100), (50 + i * 2, 300))

    # Page 3: hybrid page with lots of text (>200 chars) + non-axis vector graphics (>=40 diagonals/curves)
    p3 = doc.new_page(width=595, height=842)
    for row in range(6):
        p3.insert_text((50, 50 + row * 16), f"Package Mechanical Outline & Tolerance Row {row}: " + ("A" * 30))
    for i in range(45):
        # Diagonal line (non-axis)
        p3.draw_line((50 + i * 5, 200), (80 + i * 5, 260))

    doc.save(str(path))
    doc.close()


def test_inspector_dual_class_vector_and_tables(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    _make_sample_pdf(pdf_path)
    out_dir = tmp_path / "out"

    res = inspect_sources([pdf_path], out_dir, part_name="TEST_IC", designator="U1", lcsc_id="C12345")
    assert res["total_pages"] == 3
    assert res["auto_rendered_count"] == 3
    assert (out_dir / "_work" / "inspect.json").exists()
    assert (out_dir / "_work" / "rendered_pages.json").exists()

    p1, p2, p3 = res["pages"]
    assert p1["tables_found"] >= 1
    assert (out_dir / "_work" / "pages_tables" / "p001_tables.md").exists()
    assert not p1["is_vector_cad_like"]

    assert p2["is_zero_text_vector_page"] is True
    assert p2["is_vector_cad_like"] is True

    assert p3["char_count"] >= 200
    assert p3["is_zero_text_vector_page"] is False
    assert p3["has_non_table_vector_graphics"] is True
    assert p3["is_vector_cad_like"] is True


def test_inspector_owner_encrypted_empty_password_unlock(tmp_path: Path) -> None:
    pdf_path = tmp_path / "perm_locked.pdf"
    doc = pymupdf.open()
    pg = doc.new_page()
    pg.insert_text((50, 80), "Permission Encrypted Datasheet VCC=3.3V")
    doc.save(
        str(pdf_path),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="secret_owner",
        user_pw="",
        permissions=pymupdf.PDF_PERM_PRINT,
    )
    doc.close()

    out_dir = tmp_path / "out_enc"
    res = inspect_sources([pdf_path], out_dir)
    assert res["was_encrypted"] is True
    assert res["total_pages"] == 1
    txt = (out_dir / "_work" / "pages_text" / "p001.txt").read_text(encoding="utf-8")
    assert "VCC=3.3V" in txt


def test_inspector_user_password_locked_records_error(tmp_path: Path) -> None:
    pdf_path = tmp_path / "user_locked.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((50, 80), "Locked")
    doc.save(
        str(pdf_path),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner",
        user_pw="user_secret",
    )
    doc.close()

    out_dir = tmp_path / "out_locked"
    with pytest.raises(RuntimeError, match="PDF requires user password"):
        inspect_sources([pdf_path], out_dir)

    inspect_json = json.loads((out_dir / "_work" / "inspect.json").read_text(encoding="utf-8"))
    assert inspect_json["was_encrypted"] is True
    assert "user password" in inspect_json["error"]


def test_inspector_repairs_corrupted_q6_pdf(tmp_path: Path) -> None:
    configured_path = os.environ.get("HW_DS_REAL_DATASHEET")
    real_q6 = Path(configured_path) if configured_path else None
    if real_q6 is None or not real_q6.is_file():
        pytest.skip("Set HW_DS_REAL_DATASHEET to run the real PDF repair test")
    out_dir = tmp_path / "q6_out"
    res = inspect_sources([real_q6], out_dir, designator="Q6", lcsc_id="C20917")
    assert res["repaired"] is True
    assert res["total_pages"] == 5
    assert (out_dir / "_work" / "repaired.pdf").exists()


def test_inspector_image_xlsx_csv_json(tmp_path: Path) -> None:
    # 1. Image (low-res triggers warning)
    img_path = tmp_path / "pinout.png"
    Image.new("RGB", (600, 400), (255, 255, 255)).save(img_path)
    out_img = tmp_path / "out_img"
    res_img = inspect_sources([img_path], out_img)
    assert res_img["source_type"] == "image"
    assert len(res_img["warnings"]) == 1
    rendered = json.loads((out_img / "_work" / "rendered_pages.json").read_text(encoding="utf-8"))
    assert len(rendered) == 1

    # 2. XLSX with merged cell + embedded image
    xlsx_path = tmp_path / "spec.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pins"
    ws["A1"] = "Group"
    ws["B1"] = "Pin"
    ws["A2"] = "Power"
    ws.merge_cells("A2:A3")
    ws["B2"] = "VCC"
    ws["B3"] = "VDD"
    buf = io.BytesIO()
    Image.new("RGB", (100, 80), (10, 20, 30)).save(buf, format="PNG")
    buf.seek(0)
    ws.add_image(XLImage(buf), "D2")
    wb.save(xlsx_path)

    out_xlsx = tmp_path / "out_xlsx"
    res_xlsx = inspect_sources([xlsx_path], out_xlsx)
    md_text = (out_xlsx / "_work" / "tables" / "Pins.md").read_text(encoding="utf-8")
    assert "| Power | VDD |" in md_text
    assert res_xlsx["extra_sources"][0]["extracted_images"] == 1
    xlsx_rendered = json.loads((out_xlsx / "_work" / "rendered_pages.json").read_text(encoding="utf-8"))
    assert len(xlsx_rendered) == 1

    # 3. CSV (GBK)
    csv_path = tmp_path / "params.csv"
    csv_path.write_bytes("参数,数值\n耐压,30V\n".encode("gbk"))
    out_csv = tmp_path / "out_csv"
    res_csv = inspect_sources([csv_path], out_csv)
    assert res_csv["extra_sources"][0]["encoding"] == "gbk"

    # 4. JSON (LCSC paramVOList)
    json_path = tmp_path / "lcsc.json"
    json_path.write_text(
        json.dumps({"paramVOList": [{"paramName": "Package", "paramValue": "SOT-23"}]}),
        encoding="utf-8",
    )
    out_json = tmp_path / "out_json"
    inspect_sources([json_path], out_json)
    txt = (out_json / "_work" / "pages_text" / "json_001.txt").read_text(encoding="utf-8")
    assert "Package: SOT-23" in txt


def test_inspector_table_symbol_ascii_cleaning_and_expected_class(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sym_table.pdf"
    doc = pymupdf.open()
    pg = doc.new_page(width=595, height=842)
    x_cols = [50, 180, 340]
    y_rows = [100, 130, 160]
    for y in y_rows:
        pg.draw_line((x_cols[0], y), (x_cols[-1], y))
    for x in x_cols:
        pg.draw_line((x, y_rows[0]), (x, y_rows[-1]))
    pg.insert_text((60, 120), "Param", fontname="helv")
    pg.insert_text((190, 120), "Unit", fontname="helv")
    pg.insert_text((60, 150), "R_ON", fontname="helv")
    pg.insert_text((190, 150), "mW", fontname="symb")  # Symbol ASCII: m->µ, W->Ω => µΩ
    doc.save(str(pdf_path))
    doc.close()

    out_dir = tmp_path / "out_sym"
    res = inspect_sources([pdf_path], out_dir, part_name="TPS63020", designator="U3")
    assert res["expected_device_class"] == "ic"
    assert res["pua_stats"]["total_symbol_ascii_remapped"] >= 2
    tbl_md = (out_dir / "_work" / "pages_tables" / "p001_tables.md").read_text(encoding="utf-8")
    assert "µΩ" in tbl_md
    assert "| R_ON |" in tbl_md
