"""Tests for page.rect rendering, /Rotate=90 + non-zero CropBox cropping, OOM clamping, image crop & SHA-256 dedup."""

from __future__ import annotations

import json
from pathlib import Path

import pymupdf
import pytest
from PIL import Image

from hw_ds.pdf_renderer import GRID_BORDER_PX, crop_figure, parse_pages_spec, render_pdf_pages


def test_parse_pages_spec() -> None:
    assert parse_pages_spec("1-3, 10, 7-5", 12) == [1, 2, 3, 5, 6, 7, 10]
    assert parse_pages_spec("1, 99", 5) == [1]


def test_rotated_and_nonzero_cropbox_crop_accuracy(tmp_path: Path) -> None:
    """Verify 0-1000 bbox maps accurately on a page with /Rotate=90 and non-zero CropBox."""
    pdf_path = tmp_path / "rot_crop.pdf"
    doc = pymupdf.open()
    # MediaBox: 500x700; draw red box inside CropBox(50,100,350,500) before applying CropBox & Rotate 90
    page = doc.new_page(width=500, height=700)
    page.draw_rect(pymupdf.Rect(150, 200, 250, 350), color=(1, 0, 0), fill=(1, 0, 0))
    page.set_cropbox(pymupdf.Rect(50, 100, 350, 500))
    page.set_rotation(90)
    # Visual page.rect is 400x300; red box visually lands at x: 150..300 (norm 375..750), y: 100..200 (norm 333..667)
    doc.save(str(pdf_path))
    doc.close()

    out_dir = tmp_path / "part"
    # Render full page with grid
    ren = render_pdf_pages(pdf_path, out_dir, pages_spec="1", dpi=144, grid=True)
    rec = ren["rendered"][0]
    # 400pt @ 144dpi = 800px + 2*28px grid border
    assert rec["width_px"] == 800 + 2 * GRID_BORDER_PX
    assert rec["height_px"] == 600 + 2 * GRID_BORDER_PX

    # Crop where red box visually appears in 0-1000 coordinates
    crop_res = crop_figure(
        pdf_path,
        out_dir,
        figure_id="fig_red",
        page=1,
        mode="crop",
        bbox=(375, 333, 750, 667),
        dpi=144,
    )
    cropped_img = Image.open(out_dir / crop_res["file_name"]).convert("RGB")
    # Center pixel of cropped image must be red (proves rotation + CropBox alignment!)
    cx, cy = cropped_img.width // 2, cropped_img.height // 2
    r, g, b = cropped_img.getpixel((cx, cy))
    assert r > 220 and g < 30 and b < 30

    # Verify 1.5% padding was applied (exact width = 375/1000 * 800 = 300px; with 1.5% pad each side -> ~324px)
    assert cropped_img.width > 300


def test_max_dim_oom_clamp(tmp_path: Path) -> None:
    pdf_path = tmp_path / "a0_drawing.pdf"
    doc = pymupdf.open()
    # Huge 2000x1500 pt sheet (~700x530mm)
    doc.new_page(width=2000, height=1500)
    doc.save(str(pdf_path))
    doc.close()

    out_dir = tmp_path / "big"
    ren = render_pdf_pages(pdf_path, out_dir, pages_spec="1", dpi=300, max_dim=1200, grid=False)
    rec = ren["rendered"][0]
    assert rec["dpi_clamped"] is True
    assert rec["effective_dpi"] < 300
    assert max(rec["width_px"], rec["height_px"]) <= 1202


def test_image_source_crop_rotate_and_sha256_dedup(tmp_path: Path) -> None:
    src_img = tmp_path / "board.png"
    im = Image.new("RGB", (1000, 500), (255, 255, 255))
    # Paint top-left corner blue
    for x in range(100, 400):
        for y in range(50, 200):
            im.putpixel((x, y), (0, 0, 255))
    im.save(src_img)

    out_dir = tmp_path / "img_part"
    res1 = crop_figure(
        src_img,
        out_dir,
        figure_id="fig_01",
        mode="crop",
        bbox=(100, 100, 400, 400),
        rotate=90,
        figure_type="mechanical_outline",
        title="Rotated",
    )
    assert res1["file_name"] == "figures/fig_01.png"
    out_im = Image.open(out_dir / res1["file_name"])
    # Before rotate=90, width (~330) > height (~165); after 90° rotation, height > width
    assert out_im.height > out_im.width

    # Duplicate SHA-256 under a different figure_id must be rejected
    with pytest.raises(ValueError, match="Duplicate image detected"):
        crop_figure(
            src_img,
            out_dir,
            figure_id="fig_02",
            mode="crop",
            bbox=(100, 100, 400, 400),
            rotate=90,
        )

    cropped_log = json.loads((out_dir / "_work" / "cropped_figures.json").read_text(encoding="utf-8"))
    assert len(cropped_log) == 1
    assert cropped_log[0]["figure_id"] == "fig_01"
