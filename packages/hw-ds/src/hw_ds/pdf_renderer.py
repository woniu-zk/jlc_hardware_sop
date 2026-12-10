"""High-DPI page rendering with 0-1000 ruler grid and page.rect-based figure cropping."""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from typing import Any

import pymupdf
from PIL import Image, ImageChops, ImageDraw

GRID_BORDER_PX = 28


def parse_pages_spec(spec: str, total_pages: int) -> list[int]:
    """Parse a page range string like '1-5,10,26-28' into sorted 1-indexed page numbers."""
    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a_str, b_str = part.split("-", 1)
            a, b = int(a_str.strip()), int(b_str.strip())
            if a > b:
                a, b = b, a
            for p in range(max(1, a), min(total_pages, b) + 1):
                pages.add(p)
        else:
            p = int(part)
            if 1 <= p <= total_pages:
                pages.add(p)
    return sorted(pages)


def _clamp_dpi(width_pt: float, height_pt: float, dpi: int, max_dim: int) -> tuple[float, bool]:
    est_w = width_pt * dpi / 72.0
    est_h = height_pt * dpi / 72.0
    longest = max(est_w, est_h)
    if longest > max_dim and longest > 0:
        effective = dpi * (max_dim / longest)
        return effective, True
    return float(dpi), False


def _add_ruler_grid(img: Image.Image) -> Image.Image:
    """Expand canvas by 28px on all 4 sides with 0-1000 rulers and draw faint dashed grid."""
    w, h = img.size
    pad = GRID_BORDER_PX

    base = img.convert("RGBA")
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    # Faint dashed lines at every 100 units (alpha ~ 46/255 = 18%)
    line_color = (30, 90, 180, 46)
    dash_len = 8
    gap_len = 8
    for step in range(100, 1000, 100):
        x = int(round(w * step / 1000.0))
        y = 0
        while y < h:
            odraw.line([(x, y), (x, min(h, y + dash_len))], fill=line_color, width=1)
            y += dash_len + gap_len

        y_line = int(round(h * step / 1000.0))
        x_pos = 0
        while x_pos < w:
            odraw.line([(x_pos, y_line), (min(w, x_pos + dash_len), y_line)], fill=line_color, width=1)
            x_pos += dash_len + gap_len

    gridded = Image.alpha_composite(base, overlay).convert("RGB")

    canvas = Image.new("RGB", (w + 2 * pad, h + 2 * pad), (242, 244, 247))
    canvas.paste(gridded, (pad, pad))
    cdraw = ImageDraw.Draw(canvas)

    # Border frame around image
    cdraw.rectangle([pad - 1, pad - 1, pad + w, pad + h], outline=(160, 165, 175), width=1)

    tick_color = (70, 75, 85)
    for step in range(0, 1001, 100):
        x = pad + int(round(w * step / 1000.0))
        y = pad + int(round(h * step / 1000.0))
        label = str(step)

        # Top & Bottom ticks
        cdraw.line([(x, pad - 6), (x, pad)], fill=tick_color, width=1)
        cdraw.line([(x, pad + h), (x, pad + h + 6)], fill=tick_color, width=1)
        cdraw.text((max(2, x - 10), 4), label, fill=tick_color)
        cdraw.text((max(2, x - 10), pad + h + 8), label, fill=tick_color)

        # Left & Right ticks
        cdraw.line([(pad - 6, y), (pad, y)], fill=tick_color, width=1)
        cdraw.line([(pad + w, y), (pad + w + 6, y)], fill=tick_color, width=1)
        cdraw.text((2, max(2, y - 6)), label, fill=tick_color)
        cdraw.text((pad + w + 8, max(2, y - 6)), label, fill=tick_color)

    return canvas


def _trim_white_borders(img: Image.Image, margin: int = 16) -> Image.Image:
    rgb = img.convert("RGB")
    bg = Image.new("RGB", rgb.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, bg)
    # Threshold minor anti-aliasing noise
    diff = diff.point(lambda x: 0 if x < 10 else x)
    bbox = diff.getbbox()
    if not bbox:
        return img
    x0 = max(0, bbox[0] - margin)
    y0 = max(0, bbox[1] - margin)
    x1 = min(rgb.width, bbox[2] + margin)
    y1 = min(rgb.height, bbox[3] + margin)
    return img.crop((x0, y0, x1, y1))


def _resolve_effective_pdf(source_pdf: Path, output_dir: Path) -> Path:
    repaired = output_dir / "_work" / "repaired.pdf"
    if repaired.exists():
        return repaired
    return source_pdf


def _open_pdf_unlocked(pdf_path: Path) -> pymupdf.Document:
    doc = pymupdf.open(str(pdf_path))
    if doc.is_encrypted or doc.needs_pass:
        ok = doc.authenticate("")
        if not ok and doc.needs_pass:
            doc.close()
            raise RuntimeError("PDF requires user password")
    return doc


def render_pdf_pages(
    source_pdf: Path,
    output_dir: Path,
    pages_spec: str,
    dpi: int = 200,
    max_dim: int = 3600,
    grid: bool = True,
) -> dict[str, Any]:
    """Render selected PDF pages to _work/page_renders/ and update _work/rendered_pages.json."""
    effective_pdf = _resolve_effective_pdf(source_pdf, output_dir)
    work_dir = output_dir / "_work"
    renders_dir = work_dir / "page_renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    rendered_json_path = work_dir / "rendered_pages.json"

    existing: list[dict[str, Any]] = []
    if rendered_json_path.exists():
        existing = json.loads(rendered_json_path.read_text(encoding="utf-8"))

    doc = _open_pdf_unlocked(effective_pdf)
    total_pages = len(doc)
    target_pages = parse_pages_spec(pages_spec, total_pages)
    if not target_pages:
        doc.close()
        raise ValueError(f"No valid pages in spec '{pages_spec}' (total_pages={total_pages})")

    rendered_records: list[dict[str, Any]] = []
    for p in target_pages:
        page = doc[p - 1]
        rect = page.rect
        eff_dpi, clamped = _clamp_dpi(rect.width, rect.height, dpi, max_dim)
        scale = eff_dpi / 72.0
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        if grid:
            img = _add_ruler_grid(img)

        out_path = renders_dir / f"p{p:03d}.png"
        img.save(out_path, format="PNG")

        rec = {
            "page": p,
            "file": str(out_path),
            "dpi": dpi,
            "effective_dpi": round(eff_dpi, 2),
            "dpi_clamped": clamped,
            "grid": grid,
            "width_px": img.width,
            "height_px": img.height,
        }
        rendered_records.append(rec)
        # Update or append in existing
        existing = [r for r in existing if r.get("page") != p]
        existing.append(rec)

    doc.close()
    existing.sort(key=lambda r: int(r.get("page", 0)))
    rendered_json_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "source_pdf": str(effective_pdf),
        "rendered": rendered_records,
        "rendered_pages_file": str(rendered_json_path),
    }


def crop_figure(
    source: Path,
    output_dir: Path,
    figure_id: str,
    figure_type: str = "other",
    title: str = "",
    page: int | None = None,
    mode: str = "crop",
    bbox: tuple[float, float, float, float] | None = None,
    rotate: int = 0,
    dpi: int = 220,
    max_dim: int = 3600,
    trim: bool = False,
) -> dict[str, Any]:
    """Crop or export a figure from a PDF page or image source into figures/."""
    if rotate not in (0, 90, 180, 270):
        raise ValueError(f"rotate must be 0, 90, 180, or 270; got {rotate}")
    if mode not in ("full", "crop"):
        raise ValueError(f"mode must be 'full' or 'crop'; got {mode}")
    if mode == "crop" and bbox is None:
        raise ValueError("bbox is required when mode='crop'")

    work_dir = output_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = output_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    is_pdf = source.suffix.lower() == ".pdf"
    eff_dpi = float(dpi)
    clamped = False

    if is_pdf:
        if page is None:
            raise ValueError("--page is required for PDF source")
        effective_pdf = _resolve_effective_pdf(source, output_dir)
        doc = _open_pdf_unlocked(effective_pdf)
        if page < 1 or page > len(doc):
            doc.close()
            raise ValueError(f"page {page} out of range 1..{len(doc)}")
        pg = doc[page - 1]
        rect = pg.rect

        if mode == "full":
            clip_rect = rect
        else:
            assert bbox is not None
            x0, y0, x1, y1 = bbox
            if not (0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000):
                doc.close()
                raise ValueError(f"Invalid normalized bbox {bbox}; expected 0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000")
            pad_x = 0.015 * rect.width
            pad_y = 0.015 * rect.height
            rx0 = max(rect.x0, rect.x0 + (x0 / 1000.0) * rect.width - pad_x)
            ry0 = max(rect.y0, rect.y0 + (y0 / 1000.0) * rect.height - pad_y)
            rx1 = min(rect.x1, rect.x0 + (x1 / 1000.0) * rect.width + pad_x)
            ry1 = min(rect.y1, rect.y0 + (y1 / 1000.0) * rect.height + pad_y)
            clip_rect = pymupdf.Rect(rx0, ry0, rx1, ry1)

        eff_dpi, clamped = _clamp_dpi(clip_rect.width, clip_rect.height, dpi, max_dim)
        scale = eff_dpi / 72.0
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip_rect, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        doc.close()
        out_rel = f"figures/{figure_id}_p{page:02d}.png"
    else:
        with Image.open(source) as im:
            img = im.convert("RGB")
        w, h = img.size
        if mode == "crop":
            assert bbox is not None
            x0, y0, x1, y1 = bbox
            if not (0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000):
                raise ValueError(f"Invalid normalized bbox {bbox}; expected 0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000")
            pad_x = 0.015 * w
            pad_y = 0.015 * h
            px0 = max(0, int(round((x0 / 1000.0) * w - pad_x)))
            py0 = max(0, int(round((y0 / 1000.0) * h - pad_y)))
            px1 = min(w, int(round((x1 / 1000.0) * w + pad_x)))
            py1 = min(h, int(round((y1 / 1000.0) * h + pad_y)))
            img = img.crop((px0, py0, px1, py1))
        if max(img.size) > max_dim:
            scale = max_dim / max(img.size)
            new_size = (max(1, int(round(img.width * scale))), max(1, int(round(img.height * scale))))
            img = img.resize(new_size, Image.Resampling.LANCZOS)
            clamped = True
        out_rel = f"figures/{figure_id}.png"

    if rotate != 0:
        img = img.rotate(-rotate, expand=True)

    if trim:
        img = _trim_white_borders(img, margin=16)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    sha256 = hashlib.sha256(png_bytes).hexdigest()

    # SHA-256 deduplication check against existing files in figures/
    out_path = output_dir / out_rel
    for existing_png in figures_dir.glob("*.png"):
        if existing_png.resolve() == out_path.resolve():
            continue
        existing_hash = hashlib.sha256(existing_png.read_bytes()).hexdigest()
        if existing_hash == sha256:
            raise ValueError(
                f"Duplicate image detected (SHA-256={sha256[:12]}... matches existing '{existing_png.name}')"
            )

    out_path.write_bytes(png_bytes)

    cropped_json = work_dir / "cropped_figures.json"
    cropped_list: list[dict[str, Any]] = []
    if cropped_json.exists():
        cropped_list = json.loads(cropped_json.read_text(encoding="utf-8"))

    rec = {
        "figure_id": figure_id,
        "file_name": out_rel,
        "source_page": page,
        "figure_type": figure_type,
        "title": title,
        "mode": mode,
        "bbox": list(bbox) if bbox is not None else None,
        "rotate": rotate,
        "dpi": dpi if is_pdf else None,
        "effective_dpi": round(eff_dpi, 2) if is_pdf else None,
        "dpi_clamped": clamped,
        "sha256": sha256,
        "width_px": img.width,
        "height_px": img.height,
    }
    cropped_list = [r for r in cropped_list if r.get("figure_id") != figure_id]
    cropped_list.append(rec)
    cropped_json.write_text(json.dumps(cropped_list, indent=2, ensure_ascii=False), encoding="utf-8")

    return rec
