"""Unified inspector for PDF, Image, XLSX, CSV, and JSON hardware datasheets."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import openpyxl
import pymupdf
from PIL import Image

from hw_ds.pdf_renderer import render_pdf_pages
from hw_ds.pua_normalize import normalize_span_text

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
SUPPORTED_EXTS = {".pdf", ".xlsx", ".csv", ".json"} | IMAGE_EXTS


def infer_expected_device_class(
    designator: str = "",
    model: str = "",
    role_hint: str = "",
    category: str = "",
) -> str:
    """Heuristically infer expected DeviceClass from BOM designator/model/role/category."""
    combined_meta = f"{model} {role_hint} {category}".lower()
    tokens = [t.strip() for t in re.split(r"[,;/，、\s]+", designator or "") if t.strip()]
    first = tokens[0].upper() if tokens else ""
    prefix_match = re.match(r"^([A-Z]+)\d", first)
    prefix = prefix_match.group(1) if prefix_match else ""

    if prefix == "U" or prefix == "IC":
        if any(k in combined_meta for k in ("module", "wroom", "wrover", "模组", "模块")):
            return "module"
        return "ic"
    if prefix in ("D", "Q", "TVS", "ESD", "LED", "VT", "VD"):
        return "discrete"
    if prefix in ("Y", "X", "XTAL", "OSC"):
        return "passive_crystal"
    if prefix in ("J", "CN", "CON", "P", "USB", "FPC"):
        return "connector"
    if prefix in ("SW", "KEY", "BTN", "MK", "MIC", "SPK", "LS", "BZ"):
        return "electromechanical"
    if prefix in ("LCD", "OLED", "EPD", "DISP"):
        return "display"

    if any(k in combined_meta for k in ("模组", "module", "wroom")):
        return "module"
    if any(k in combined_meta for k in ("晶振", "crystal", "resonator")):
        return "passive_crystal"
    if any(k in combined_meta for k in ("连接器", "connector", "fpc", "header", "socket")):
        return "connector"
    if any(k in combined_meta for k in ("mosfet", "二极管", "三极管", "diode", "transistor", "tvs", "esd")):
        return "discrete"
    if any(k in combined_meta for k in ("麦克风", "开关", "编码器", "microphone", "switch", "encoder", "relay")):
        return "electromechanical"
    if any(k in combined_meta for k in ("墨水屏", "display", "oled", "lcd", "epd")):
        return "display"
    return ""


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_sources_sha256(paths: list[Path]) -> str:
    if len(paths) == 1:
        return compute_file_sha256(paths[0])
    h = hashlib.sha256()
    for p in sorted(paths, key=lambda x: x.name):
        h.update(p.name.encode("utf-8"))
        h.update(compute_file_sha256(p).encode("ascii"))
    return h.hexdigest()


def _count_non_axis_vectors(drawings: list[dict[str, Any]]) -> int:
    count = 0
    for d in drawings:
        items = d.get("items") or []
        has_non_axis = False
        for item in items:
            op = item[0] if item else ""
            if op in ("c", "qu"):
                has_non_axis = True
                break
            if op == "l" and len(item) >= 3:
                p1, p2 = item[1], item[2]
                if abs(p1.x - p2.x) > 0.5 and abs(p1.y - p2.y) > 0.5:
                    has_non_axis = True
                    break
        if has_non_axis:
            count += 1
    return count


def _advisory_tags(text: str, is_vector_cad: bool) -> list[str]:
    lower = text.lower()
    tags: list[str] = []
    if "table of contents" in lower or re.search(r"\bcontents\b", lower) or "目录" in text:
        tags.append("toc")
    if any(k in lower for k in ("pin configuration", "pin description", "pinout", "pin assignment", "引脚")):
        tags.append("pinout")
    if any(k in lower for k in ("absolute maximum", "极限参数", "绝对最大")):
        tags.append("abs_max")
    if any(k in lower for k in ("electrical characteristics", "电性参数", "电气特性")):
        tags.append("electrical")
    if any(k in lower for k in ("typical application", "application circuit", "典型应用", "参考电路")):
        tags.append("schematic")
    if any(k in lower for k in ("package", "mechanical", "land pattern", "footprint", "封装", "焊盘")):
        tags.append("package_pcb")
    if any(k in lower for k in ("register map", "register description", "bit field", "寄存器")):
        tags.append("register_map_likely")
    if is_vector_cad:
        tags.append("vector_cad")
    return tags


def _extract_page_text_blocks(
    page: pymupdf.Page,
) -> tuple[str, int, int, bool, list[str], list[tuple[tuple[float, float, float, float], str]]]:
    """Extract reading-block text with font-aware Symbol (PUA + ASCII) normalization.

    Returns ``(full_text, pua_found, symbol_ascii_remapped, has_unmapped, unmapped_cps, cleaned_spans)``.
    """
    text_dict = page.get_text("dict")
    blocks_out: list[str] = []
    cleaned_spans: list[tuple[tuple[float, float, float, float], str]] = []
    pua_found = 0
    sym_ascii_total = 0
    has_unmapped = False
    unmapped_cps: list[str] = []

    for block in text_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        lines_out: list[str] = []
        for line in block.get("lines", []):
            spans_out: list[str] = []
            for span in line.get("spans", []):
                raw = span.get("text", "")
                font = span.get("font", "")
                res = normalize_span_text(raw, font)
                pua_found += res.pua_chars_found
                sym_ascii_total += res.symbol_ascii_remapped
                if res.has_unmapped_glyphs:
                    has_unmapped = True
                    for cp in res.unmapped_codepoints:
                        if cp not in unmapped_cps:
                            unmapped_cps.append(cp)
                spans_out.append(res.text)
                if res.text:
                    raw_bbox = span.get("bbox")
                    if raw_bbox and len(raw_bbox) == 4:
                        cleaned_spans.append(
                            ((float(raw_bbox[0]), float(raw_bbox[1]), float(raw_bbox[2]), float(raw_bbox[3])), res.text)
                        )
            line_str = "".join(spans_out).strip()
            if line_str:
                lines_out.append(line_str)
        if lines_out:
            blocks_out.append("\n".join(lines_out))

    full_text = "\n\n".join(blocks_out)
    return full_text, pua_found, sym_ascii_total, has_unmapped, unmapped_cps, cleaned_spans


def _extract_table_font_aware(
    tbl: Any,
    cleaned_spans: list[tuple[tuple[float, float, float, float], str]],
) -> list[list[str]]:
    """Extract table cells using font-aware cleaned spans matched to cell bboxes."""
    rows_obj = getattr(tbl, "rows", None)
    if rows_obj and cleaned_spans:
        extracted_rows: list[list[str]] = []
        any_non_empty = False
        for row in rows_obj:
            cells = getattr(row, "cells", None) or []
            row_vals: list[str] = []
            for cell_bbox in cells:
                if cell_bbox is None or len(cell_bbox) != 4:
                    row_vals.append("")
                    continue
                cx0, cy0, cx1, cy1 = (float(cell_bbox[0]), float(cell_bbox[1]), float(cell_bbox[2]), float(cell_bbox[3]))
                hits: list[tuple[tuple[float, float, float, float], str]] = []
                for sbbox, stext in cleaned_spans:
                    mx = 0.5 * (sbbox[0] + sbbox[2])
                    my = 0.5 * (sbbox[1] + sbbox[3])
                    if (cx0 - 1.5) <= mx <= (cx1 + 1.5) and (cy0 - 1.5) <= my <= (cy1 + 1.5):
                        hits.append((sbbox, stext))
                if not hits:
                    row_vals.append("")
                    continue
                hits.sort(key=lambda item: (round(item[0][1] / 2.0), item[0][0]))
                parts: list[str] = []
                prev_bbox: tuple[float, float, float, float] | None = None
                for sbbox, stext in hits:
                    if prev_bbox is not None:
                        same_line = abs(sbbox[1] - prev_bbox[1]) <= 3.0
                        gap = sbbox[0] - prev_bbox[2]
                        if not same_line or gap > 1.5:
                            parts.append(" ")
                    parts.append(stext)
                    prev_bbox = sbbox
                cell_str = re.sub(r"\s+", " ", "".join(parts)).strip()
                if cell_str:
                    any_non_empty = True
                row_vals.append(cell_str)
            extracted_rows.append(row_vals)
        if any_non_empty:
            return extracted_rows

    raw_rows = tbl.extract() or []
    return [
        [("" if cell is None else normalize_span_text(str(cell), "").text) for cell in row]
        for row in raw_rows
    ]


def _table_to_markdown(rows: list[list[Any]]) -> str:
    if not rows:
        return ""
    clean_rows = [
        [("" if cell is None else str(cell).replace("\n", " ").strip().replace("|", "\\|")) for cell in row]
        for row in rows
    ]
    col_count = max(len(r) for r in clean_rows)
    if col_count == 0:
        return ""
    padded = [r + [""] * (col_count - len(r)) for r in clean_rows]
    header = "| " + " | ".join(padded[0]) + " |"
    sep = "| " + " | ".join(["---"] * col_count) + " |"
    body = ["| " + " | ".join(r) + " |" for r in padded[1:]]
    return "\n".join([header, sep, *body])


def _first_lines(text: str, max_lines: int = 4, max_chars: int = 260) -> list[str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    selected = lines[:max_lines]
    out: list[str] = []
    total = 0
    for ln in selected:
        if total + len(ln) > max_chars:
            remain = max(0, max_chars - total)
            if remain > 0:
                out.append(ln[:remain])
            break
        out.append(ln)
        total += len(ln)
    return out


def _inspect_pdf(
    pdf_path: Path,
    work_dir: Path,
    auto_render_max_pages: int = 12,
) -> dict[str, Any]:
    pages_text_dir = work_dir / "pages_text"
    pages_tables_dir = work_dir / "pages_tables"
    pages_text_dir.mkdir(parents=True, exist_ok=True)
    pages_tables_dir.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(str(pdf_path))
    meta_enc = (doc.metadata or {}).get("encryption")
    was_encrypted = bool(doc.is_encrypted or doc.needs_pass or meta_enc)
    if doc.is_encrypted or doc.needs_pass:
        auth_ok = doc.authenticate("")
        if not auth_ok and doc.needs_pass:
            doc.close()
            return {
                "source_type": "pdf",
                "effective_pdf": str(pdf_path),
                "total_pages": 0,
                "was_encrypted": True,
                "repaired": False,
                "error": "PDF requires user password",
                "toc": [],
                "pua_stats": {"total_pua_chars": 0, "unmapped_pages": []},
                "pages": [],
                "auto_rendered_count": 0,
            }

    repaired = bool(getattr(doc, "is_repaired", False))
    effective_pdf = pdf_path
    if repaired:
        repaired_path = work_dir / "repaired.pdf"
        doc.save(str(repaired_path), garbage=3, deflate=True)
        doc.close()
        doc = pymupdf.open(str(repaired_path))
        effective_pdf = repaired_path

    toc = doc.get_toc(simple=True)
    pages_meta: list[dict[str, Any]] = []
    total_pua = 0
    total_sym_ascii = 0
    total_unmapped_pages: list[int] = []
    untrusted_font_pages: list[int] = []

    for idx in range(len(doc)):
        page_num = idx + 1
        page = doc[idx]
        rect = page.rect

        (
            cleaned_text,
            pua_found,
            sym_ascii_found,
            has_unmapped,
            unmapped_cps,
            cleaned_spans,
        ) = _extract_page_text_blocks(page)
        (pages_text_dir / f"p{page_num:03d}.txt").write_text(cleaned_text, encoding="utf-8")

        char_count = len(re.sub(r"\s+", "", cleaned_text))
        total_pua += pua_found
        total_sym_ascii += sym_ascii_found
        if has_unmapped:
            total_unmapped_pages.append(page_num)

        try:
            fonts = page.get_fonts(full=True)
            untrusted_text_font = any(
                len(f) >= 3 and str(f[2]).lower() == "type3" for f in fonts
            )
        except Exception:
            untrusted_text_font = False
        if untrusted_text_font:
            untrusted_font_pages.append(page_num)

        raw_drawings = page.get_drawings()
        very_dense = len(raw_drawings) > 20000
        drawings = raw_drawings[:20000] if very_dense else raw_drawings
        vector_count = len(drawings)
        non_axis_count = _count_non_axis_vectors(drawings)
        image_count = len(page.get_images(full=True))

        is_scanned_like = char_count < 30 and image_count >= 1
        is_zero_text_vector_page = char_count < 80 and vector_count >= 80
        has_non_table_vector_graphics = non_axis_count >= 40 or (
            vector_count >= 250 and non_axis_count >= 15
        )
        is_vector_cad_like = is_zero_text_vector_page or has_non_table_vector_graphics

        tables_count = 0
        if not is_scanned_like:
            try:
                tf = page.find_tables()
                tables = getattr(tf, "tables", []) if tf else []
                if tables:
                    md_parts = []
                    for t_idx, tbl in enumerate(tables, start=1):
                        extracted = _extract_table_font_aware(tbl, cleaned_spans)
                        md = _table_to_markdown(extracted)
                        if md:
                            md_parts.append(f"### Table {t_idx}\n\n{md}")
                    if md_parts:
                        tables_count = len(md_parts)
                        (pages_tables_dir / f"p{page_num:03d}_tables.md").write_text(
                            "\n\n".join(md_parts), encoding="utf-8"
                        )
            except Exception:
                tables_count = 0

        pages_meta.append(
            {
                "page": page_num,
                "page_width_pt": round(rect.width, 2),
                "page_height_pt": round(rect.height, 2),
                "rotation": int(page.rotation),
                "char_count": char_count,
                "vector_drawings_count": vector_count,
                "very_dense_vector": very_dense,
                "non_axis_vector_count": non_axis_count,
                "image_count": image_count,
                "tables_found": tables_count,
                "is_scanned_like": is_scanned_like,
                "is_zero_text_vector_page": is_zero_text_vector_page,
                "has_non_table_vector_graphics": has_non_table_vector_graphics,
                "is_vector_cad_like": is_vector_cad_like,
                "pua_chars_found": pua_found,
                "symbol_ascii_remapped": sym_ascii_found,
                "has_unmapped_glyphs": has_unmapped,
                "untrusted_text_font": untrusted_text_font,
                "unmapped_codepoints": unmapped_cps,
                "first_lines": _first_lines(cleaned_text),
                "advisory_tags": _advisory_tags(cleaned_text, is_vector_cad_like),
            }
        )

    total_pages = len(doc)
    doc.close()

    auto_rendered: list[dict[str, Any]] = []
    if total_pages <= auto_render_max_pages and total_pages > 0:
        page_spec = f"1-{total_pages}"
        render_res = render_pdf_pages(
            effective_pdf,
            work_dir.parent,
            pages_spec=page_spec,
            dpi=200,
            grid=True,
        )
        auto_rendered = render_res.get("rendered", [])

    return {
        "source_type": "pdf",
        "effective_pdf": str(effective_pdf),
        "total_pages": total_pages,
        "was_encrypted": was_encrypted,
        "repaired": repaired,
        "toc": toc,
        "pua_stats": {
            "total_pua_chars": total_pua,
            "total_symbol_ascii_remapped": total_sym_ascii,
            "unmapped_pages": total_unmapped_pages,
            "untrusted_font_pages": untrusted_font_pages,
        },
        "pages": pages_meta,
        "auto_rendered_count": len(auto_rendered),
    }


def _inspect_images(image_paths: list[Path], work_dir: Path) -> dict[str, Any]:
    renders_dir = work_dir / "page_renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    rendered_json_path = work_dir / "rendered_pages.json"
    existing = []
    if rendered_json_path.exists():
        existing = json.loads(rendered_json_path.read_text(encoding="utf-8"))

    pages_meta: list[dict[str, Any]] = []
    warnings: list[str] = []

    for idx, img_path in enumerate(image_paths, start=1):
        out_name = f"img_{idx:03d}.png"
        out_path = renders_dir / out_name
        with Image.open(img_path) as im:
            w, h = im.size
            if w < 800:
                warnings.append(f"{img_path.name}: low resolution width={w}px (<800px)")
            im.convert("RGB").save(out_path, format="PNG")

        rec = {
            "page": idx,
            "file": str(out_path),
            "dpi": None,
            "grid": False,
            "source_image": str(img_path),
            "width_px": w,
            "height_px": h,
        }
        existing.append(rec)
        pages_meta.append(
            {
                "page": idx,
                "width_px": w,
                "height_px": h,
                "is_scanned_like": True,
                "is_vector_cad_like": False,
                "has_unmapped_glyphs": False,
            }
        )

    rendered_json_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "source_type": "image",
        "total_pages": len(image_paths),
        "pages": pages_meta,
        "warnings": warnings,
    }


def _inspect_xlsx(xlsx_path: Path, work_dir: Path, start_img_idx: int = 1) -> dict[str, Any]:
    tables_dir = work_dir / "tables"
    renders_dir = work_dir / "page_renders"
    tables_dir.mkdir(parents=True, exist_ok=True)
    renders_dir.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.load_workbook(str(xlsx_path), data_only=True)
    sheets_info: list[dict[str, Any]] = []
    extracted_images = 0

    for sheet_idx, name in enumerate(wb.sheetnames, start=1):
        ws = wb[name]
        # Build merged cell lookup
        merged_vals: dict[tuple[int, int], Any] = {}
        for m_range in ws.merged_cells.ranges:
            top_val = ws.cell(m_range.min_row, m_range.min_col).value
            for r in range(m_range.min_row, m_range.max_row + 1):
                for c in range(m_range.min_col, m_range.max_col + 1):
                    merged_vals[(r, c)] = top_val

        rows: list[list[Any]] = []
        for r_idx in range(1, ws.max_row + 1):
            row_vals = []
            for c_idx in range(1, ws.max_column + 1):
                val = ws.cell(r_idx, c_idx).value
                if val is None and (r_idx, c_idx) in merged_vals:
                    val = merged_vals[(r_idx, c_idx)]
                row_vals.append(val)
            if any(v is not None and str(v).strip() != "" for v in row_vals):
                rows.append(row_vals)

        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_") or f"sheet_{sheet_idx}"
        md_path = tables_dir / f"{safe_name}.md"
        csv_path = tables_dir / f"{safe_name}.csv"
        md_path.write_text(_table_to_markdown(rows), encoding="utf-8")
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            for r in rows:
                writer.writerow(["" if v is None else v for v in r])

        # Embedded images
        rendered_json_path = work_dir / "rendered_pages.json"
        existing_rendered: list[dict[str, Any]] = []
        if rendered_json_path.exists():
            existing_rendered = json.loads(rendered_json_path.read_text(encoding="utf-8"))
        next_page_id = max((int(r.get("page", 0)) for r in existing_rendered), default=0) + 1

        for img in getattr(ws, "_images", []):
            extracted_images += 1
            img_num = start_img_idx + extracted_images - 1
            out_img = renders_dir / f"xlsx_img_{img_num:03d}.png"
            data = img._data()
            try:
                import io
                with Image.open(io.BytesIO(data)) as pil_im:
                    w, h = pil_im.size
                    pil_im.convert("RGB").save(out_img, format="PNG")
            except Exception:
                out_img.write_bytes(data)
                w, h = 0, 0
            existing_rendered.append(
                {
                    "page": next_page_id,
                    "file": str(out_img),
                    "dpi": None,
                    "grid": False,
                    "source_sheet": name,
                    "width_px": w,
                    "height_px": h,
                }
            )
            next_page_id += 1

        if extracted_images > 0:
            rendered_json_path.write_text(
                json.dumps(existing_rendered, indent=2, ensure_ascii=False), encoding="utf-8"
            )

        sheets_info.append({"sheet": name, "rows": len(rows), "md_file": str(md_path)})

    return {"source_type": "xlsx", "sheets": sheets_info, "extracted_images": extracted_images}


def _inspect_csv(csv_path: Path, work_dir: Path) -> dict[str, Any]:
    tables_dir = work_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)
    raw_bytes = csv_path.read_bytes()
    decoded = None
    used_enc = "utf-8"
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            decoded = raw_bytes.decode(enc)
            used_enc = enc
            break
        except UnicodeDecodeError:
            continue
    if decoded is None:
        decoded = raw_bytes.decode("utf-8", errors="replace")

    rows = list(csv.reader(decoded.splitlines()))
    md_path = tables_dir / f"{csv_path.stem}.md"
    md_path.write_text(_table_to_markdown(rows), encoding="utf-8")
    return {"source_type": "csv", "encoding": used_enc, "rows": len(rows), "md_file": str(md_path)}


def _flatten_json_params(data: Any) -> list[str]:
    lines: list[str] = []
    if isinstance(data, dict):
        for k, v in data.items():
            if k in ("paramVOList", "Parameters", "ProductAttributes") and isinstance(v, list):
                lines.append(f"[{k}]")
                for item in v:
                    if isinstance(item, dict):
                        pname = item.get("paramName") or item.get("name") or item.get("ParameterName") or ""
                        pval = item.get("paramValue") or item.get("value") or item.get("Value") or ""
                        lines.append(f"  - {pname}: {pval}")
                    else:
                        lines.append(f"  - {item}")
            elif isinstance(v, (dict, list)):
                lines.append(f"{k}:")
                lines.extend("  " + ln for ln in _flatten_json_params(v))
            else:
                lines.append(f"{k}: {v}")
    elif isinstance(data, list):
        for item in data:
            lines.extend(_flatten_json_params(item))
    else:
        lines.append(str(data))
    return lines


def _inspect_json(json_path: Path, work_dir: Path) -> dict[str, Any]:
    pages_text_dir = work_dir / "pages_text"
    pages_text_dir.mkdir(parents=True, exist_ok=True)
    data = json.loads(json_path.read_text(encoding="utf-8"))
    lines = _flatten_json_params(data)
    out_path = pages_text_dir / "json_001.txt"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return {"source_type": "json", "lines": len(lines), "text_file": str(out_path)}


def inspect_sources(
    inputs: list[Path],
    output_dir: Path,
    part_name: str = "",
    designator: str = "",
    lcsc_id: str = "",
    variant: str = "",
    package: str = "",
    role_hint: str = "",
    expected_device_class: str = "",
    auto_render_max_pages: int = 12,
) -> dict[str, Any]:
    """Inspect one or more datasheet source files and initialize _work/."""
    resolved_inputs = [p.resolve() for p in inputs]
    for p in resolved_inputs:
        if not p.exists():
            raise FileNotFoundError(f"Input file not found: {p}")

    work_dir = output_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    rendered_json = work_dir / "rendered_pages.json"
    if not rendered_json.exists():
        rendered_json.write_text("[]", encoding="utf-8")

    pdf_inputs = [p for p in resolved_inputs if p.suffix.lower() == ".pdf"]
    img_inputs = [p for p in resolved_inputs if p.suffix.lower() in IMAGE_EXTS]
    xlsx_inputs = [p for p in resolved_inputs if p.suffix.lower() == ".xlsx"]
    csv_inputs = [p for p in resolved_inputs if p.suffix.lower() == ".csv"]
    json_inputs = [p for p in resolved_inputs if p.suffix.lower() == ".json"]

    inferred_class = (expected_device_class or "").strip() or infer_expected_device_class(
        designator=designator,
        model=part_name,
        role_hint=role_hint,
    )

    summary: dict[str, Any] = {
        "part_name": part_name or resolved_inputs[0].stem,
        "designator": designator,
        "lcsc_id": lcsc_id,
        "variant": variant,
        "package": package,
        "role_hint": role_hint,
        "expected_device_class": inferred_class,
        "source_filename": resolved_inputs[0].name,
        "source_files": [str(p) for p in resolved_inputs],
        "source_sha256": compute_sources_sha256(resolved_inputs),
        "source_type": "mixed" if len(resolved_inputs) > 1 else (
            "pdf" if pdf_inputs else "image" if img_inputs else resolved_inputs[0].suffix.lstrip(".").lower()
        ),
        "total_pages": 0,
        "was_encrypted": False,
        "repaired": False,
        "toc": [],
        "pua_stats": {
            "total_pua_chars": 0,
            "total_symbol_ascii_remapped": 0,
            "unmapped_pages": [],
            "untrusted_font_pages": [],
        },
        "pages": [],
        "extra_sources": [],
        "warnings": [],
    }

    if pdf_inputs:
        pdf_res = _inspect_pdf(pdf_inputs[0], work_dir, auto_render_max_pages=auto_render_max_pages)
        summary["effective_pdf"] = pdf_res["effective_pdf"]
        summary["total_pages"] = pdf_res["total_pages"]
        summary["was_encrypted"] = pdf_res["was_encrypted"]
        summary["repaired"] = pdf_res["repaired"]
        summary["toc"] = pdf_res["toc"]
        summary["pua_stats"] = pdf_res["pua_stats"]
        summary["pages"] = pdf_res["pages"]
        summary["auto_rendered_count"] = pdf_res["auto_rendered_count"]
        if pdf_res.get("error"):
            summary["error"] = pdf_res["error"]
            (work_dir / "inspect.json").write_text(
                json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            raise RuntimeError(pdf_res["error"])

    if img_inputs:
        img_res = _inspect_images(img_inputs, work_dir)
        summary["warnings"].extend(img_res.get("warnings", []))
        if not pdf_inputs:
            summary["total_pages"] = img_res["total_pages"]
            summary["pages"] = img_res["pages"]
        else:
            summary["extra_sources"].append(img_res)

    for xp in xlsx_inputs:
        summary["extra_sources"].append(_inspect_xlsx(xp, work_dir))
    for cp in csv_inputs:
        summary["extra_sources"].append(_inspect_csv(cp, work_dir))
    for jp in json_inputs:
        summary["extra_sources"].append(_inspect_json(jp, work_dir))

    with (work_dir / "inspect.json").open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    return summary


def rebuild_work_for_sync(
    sources: list[Path],
    part_dir: Path,
    *,
    part_name: str = "",
    designator: str = "",
    lcsc_id: str = "",
    expected_device_class: str = "",
    rendered_pages: list[int] | None = None,
    cropped_figures: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Rebuild temporary _work/ text & table indices without rendering PDF page PNGs.

    Used by ``hw-ds sync`` and ``hw-ds migrate-v3`` so full E01-E12 validation
    (including ``E11_VALUE_GROUNDING``) runs strictly against the real source file.
    """
    summary = inspect_sources(
        inputs=sources,
        output_dir=part_dir,
        part_name=part_name,
        designator=designator,
        lcsc_id=lcsc_id,
        expected_device_class=expected_device_class,
        auto_render_max_pages=0,
    )
    work_dir = part_dir / "_work"
    rendered_path = work_dir / "rendered_pages.json"
    existing_rendered: list[dict[str, Any]] = []
    if rendered_path.exists():
        try:
            loaded = json.loads(rendered_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing_rendered = loaded
        except Exception:
            existing_rendered = []

    existing_page_nums = {
        int(r["page"]) for r in existing_rendered if isinstance(r, dict) and r.get("page") is not None
    }
    if rendered_pages:
        for pnum in sorted({int(p) for p in rendered_pages if int(p) > 0}):
            if pnum not in existing_page_nums:
                existing_rendered.append(
                    {"page": pnum, "file": f"p{pnum:03d}.png", "restored_from_audit": True}
                )
                existing_page_nums.add(pnum)
        existing_rendered.sort(key=lambda r: int(r.get("page", 0)))
        with rendered_path.open("w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(existing_rendered, indent=2, ensure_ascii=False) + "\n")

    if cropped_figures is not None:
        cropped_path = work_dir / "cropped_figures.json"
        with cropped_path.open("w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(cropped_figures, indent=2, ensure_ascii=False) + "\n")

    return summary
