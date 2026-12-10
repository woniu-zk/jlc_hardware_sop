"""Batch planner with relative manifest resolution, missing datasheet tracking, generic grouping & versioned resume."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

import pymupdf

from hw_ds import SCHEMA_VERSION
from hw_ds.inspector import (
    SUPPORTED_EXTS,
    _count_non_axis_vectors,
    compute_sources_sha256,
    infer_expected_device_class,
)
from hw_ds.renderer import _write_json_lf, split_designators
from hw_ds.validator import verify_part_sync

IGNORED_FILENAMES = {"readme.md", "datasheets_manifest.json", "batch_plan.json", "project_index.json"}
U_DESIGNATOR_RE = re.compile(r"^U\d+$", re.IGNORECASE)
COMPLEX_KEYWORD_RE = re.compile(
    r"(?:\b(?:MCU|MPU|SoC|FPGA|PMIC|Buck|Boost|LDO|Charger|Codec|ADC|DAC|AMP|IMU|Sensor|RF|BLE|Wi-?Fi|NFC|Transceiver|Driver|Display|EPD|Module)\b)",
    re.IGNORECASE,
)


def _slugify(name: str) -> str:
    # Remove trailing LCSC ID suffix like _C2913202 for readable slug (collision handler re-adds if needed)
    clean = re.sub(r"_C\d{4,}$", "", name.strip())
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", clean).strip("_")
    return clean or "part"


def _load_manifest_entries(manifest_path: Path) -> list[dict[str, Any]]:
    suffix = manifest_path.suffix.lower()
    if suffix == ".json":
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return [e for e in raw if isinstance(e, dict)]
        if isinstance(raw, dict):
            for key in ("datasheets", "items", "parts", "entries"):
                if isinstance(raw.get(key), list):
                    return [e for e in raw[key] if isinstance(e, dict)]
        return []
    if suffix == ".csv":
        raw_bytes = manifest_path.read_bytes()
        decoded = None
        for enc in ("utf-8-sig", "utf-8", "gbk"):
            try:
                decoded = raw_bytes.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if decoded is None:
            decoded = raw_bytes.decode("utf-8", errors="replace")
        return [dict(r) for r in csv.DictReader(decoded.splitlines())]
    raise ValueError(f"Unsupported manifest format: {manifest_path}")


def _quick_pdf_stats(pdf_path: Path) -> dict[str, Any]:
    """Fast PyMuPDF pre-check for grouping complexity."""
    try:
        doc = pymupdf.open(str(pdf_path))
        if doc.is_encrypted or doc.needs_pass:
            doc.authenticate("")
            if doc.needs_pass:
                doc.close()
                return {"total_pages": 0, "scanned_pages": 0, "vector_cad_pages": 0, "is_scanned": False}
        total = len(doc)
        scanned = 0
        vector_cad = 0
        for idx in range(total):
            page = doc[idx]
            text = page.get_text("text") or ""
            char_count = len(re.sub(r"\s+", "", text))
            img_count = len(page.get_images(full=True))
            if char_count < 30 and img_count >= 1:
                scanned += 1
            raw_drawings = page.get_drawings()
            drawings = raw_drawings[:20000] if len(raw_drawings) > 20000 else raw_drawings
            vec_count = len(drawings)
            non_axis = _count_non_axis_vectors(drawings) if vec_count >= 15 else 0
            if (char_count < 80 and vec_count >= 80) or non_axis >= 40 or (vec_count >= 250 and non_axis >= 15):
                vector_cad += 1
        doc.close()
        return {
            "total_pages": total,
            "scanned_pages": scanned,
            "vector_cad_pages": vector_cad,
            "is_scanned": total > 0 and scanned >= max(1, total // 2),
        }
    except Exception:
        return {"total_pages": 0, "scanned_pages": 0, "vector_cad_pages": 0, "is_scanned": False}


def _is_complex_part(
    designator_list: list[str],
    model: str,
    role_hint: str,
    total_pages: int,
    scanned_pages: int,
    vector_cad_pages: int,
) -> bool:
    if any(U_DESIGNATOR_RE.match(d) for d in designator_list):
        return True
    if total_pages > 8:
        return True
    if scanned_pages > 4 or vector_cad_pages >= 3:
        return True
    if COMPLEX_KEYWORD_RE.search(f"{model} {role_hint}"):
        return True
    return False


def _determine_action(part_out_dir: Path, source_sha256: str, force: bool) -> str:
    manifest_file = part_out_dir / "manifest.json"
    if not force and manifest_file.exists():
        try:
            data = json.loads(manifest_file.read_text(encoding="utf-8"))
            if (
                data.get("status") == "verified"
                and data.get("source_sha256") == source_sha256
                and data.get("schema_version") == SCHEMA_VERSION
            ):
                if verify_part_sync(part_out_dir).ok:
                    return "skip_verified"
                return "resync_required"
        except Exception:
            pass
    if (part_out_dir / "_work").exists():
        return "resume_or_retry"
    return "extract"


def create_batch_plan(
    src_dir: Path,
    out_dir: Path,
    manifest_path: Path | None = None,
    force: bool = False,
    max_group_size: int = 4,
) -> dict[str, Any]:
    """Scan src_dir and optional manifest, produce batch_plan.json with missing_datasheets & parallel groups."""
    src_dir = src_dir.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if manifest_path is None:
        auto_manifest = src_dir / "datasheets_manifest.json"
        if auto_manifest.exists():
            manifest_path = auto_manifest
    elif not manifest_path.exists():
        raise FileNotFoundError(f"Manifest file not found: {manifest_path}")

    entries: list[dict[str, Any]] = []
    if manifest_path is not None:
        entries = _load_manifest_entries(manifest_path)

    missing_datasheets: list[dict[str, Any]] = []
    valid_parts: list[dict[str, Any]] = []
    consumed_files: set[Path] = set()
    used_slugs: set[str] = set()

    def _alloc_slug(base_name: str, lcsc_id: str) -> str:
        base = _slugify(base_name)
        if base not in used_slugs:
            used_slugs.add(base)
            return base
        if lcsc_id:
            cand = f"{base}_{lcsc_id}"
            if cand not in used_slugs:
                used_slugs.add(cand)
                return cand
        idx = 2
        while f"{base}_{idx}" in used_slugs:
            idx += 1
        cand = f"{base}_{idx}"
        used_slugs.add(cand)
        return cand

    # 1. Process manifest entries strictly via relative filename (NEVER trust historical entry["path"])
    for entry in entries:
        designator = str(entry.get("designator", "") or "").strip()
        designator_list = split_designators(designator)
        lcsc_id = str(entry.get("lcsc_id", "") or "").strip()
        model = str(entry.get("model", "") or "").strip()
        manufacturer = str(entry.get("manufacturer", "") or "").strip()
        role_hint = str(entry.get("role", "") or entry.get("role_hint", "") or "").strip()
        filename = str(entry.get("filename", "") or "").strip()
        ok_flag = entry.get("ok", True)
        if isinstance(ok_flag, str):
            ok_flag = ok_flag.strip().lower() not in ("false", "0", "no")
        err_msg = str(entry.get("error", "") or "").strip()

        local_file = (src_dir / filename) if filename else None
        if (not ok_flag) or (not filename) or (local_file is None) or (not local_file.exists()):
            reason = err_msg or ("Missing filename in manifest" if not filename else f"File not found relative to src_dir: {filename}")
            missing_datasheets.append(
                {
                    "designator": designator,
                    "designator_list": designator_list,
                    "lcsc_id": lcsc_id,
                    "model": model,
                    "manufacturer": manufacturer,
                    "role": role_hint,
                    "filename": filename,
                    "error": reason,
                }
            )
            continue

        resolved = local_file.resolve()
        consumed_files.add(resolved)
        slug = _alloc_slug(resolved.stem, lcsc_id)
        part_out_dir = out_dir / slug
        sha = compute_sources_sha256([resolved])
        stats = _quick_pdf_stats(resolved) if resolved.suffix.lower() == ".pdf" else {
            "total_pages": 1,
            "scanned_pages": 1 if resolved.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"} else 0,
            "vector_cad_pages": 0,
            "is_scanned": resolved.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"},
        }
        category = str(entry.get("category", "") or "").strip()
        expected_cls = infer_expected_device_class(
            designator=designator,
            model=model or resolved.stem,
            role_hint=role_hint,
            category=category,
        )
        action = _determine_action(part_out_dir, sha, force)
        valid_parts.append(
            {
                "part_slug": slug,
                "input_paths": [str(resolved)],
                "output_dir": str(part_out_dir),
                "designator": designator,
                "designator_list": designator_list,
                "lcsc_id": lcsc_id,
                "model": model or resolved.stem,
                "manufacturer": manufacturer,
                "role_hint": role_hint,
                "expected_device_class": expected_cls,
                "source_sha256": sha,
                "total_pages": stats["total_pages"],
                "scanned_pages": stats["scanned_pages"],
                "vector_cad_pages": stats["vector_cad_pages"],
                "is_scanned": stats["is_scanned"],
                "action": action,
            }
        )

    # 2. Scan remaining supported files in src_dir not listed in manifest
    for fpath in sorted(src_dir.iterdir(), key=lambda p: p.name.lower()):
        if not fpath.is_file():
            continue
        if fpath.name.startswith(".") or fpath.name.lower() in IGNORED_FILENAMES:
            continue
        if manifest_path is not None and fpath.resolve() == manifest_path.resolve():
            continue
        if fpath.suffix.lower() not in SUPPORTED_EXTS:
            continue
        resolved = fpath.resolve()
        if resolved in consumed_files:
            continue

        slug = _alloc_slug(resolved.stem, "")
        part_out_dir = out_dir / slug
        sha = compute_sources_sha256([resolved])
        stats = _quick_pdf_stats(resolved) if resolved.suffix.lower() == ".pdf" else {
            "total_pages": 1,
            "scanned_pages": 1 if resolved.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"} else 0,
            "vector_cad_pages": 0,
            "is_scanned": resolved.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"},
        }
        expected_cls = infer_expected_device_class(model=resolved.stem)
        action = _determine_action(part_out_dir, sha, force)
        valid_parts.append(
            {
                "part_slug": slug,
                "input_paths": [str(resolved)],
                "output_dir": str(part_out_dir),
                "designator": "",
                "designator_list": [],
                "lcsc_id": "",
                "model": resolved.stem,
                "manufacturer": "",
                "role_hint": "",
                "expected_device_class": expected_cls,
                "source_sha256": sha,
                "total_pages": stats["total_pages"],
                "scanned_pages": stats["scanned_pages"],
                "vector_cad_pages": stats["vector_cad_pages"],
                "is_scanned": stats["is_scanned"],
                "action": action,
            }
        )

    # 3. Group parts by generic complexity rules
    complex_parts: list[dict[str, Any]] = []
    simple_parts: list[dict[str, Any]] = []
    for p in valid_parts:
        if _is_complex_part(
            p["designator_list"],
            p["model"],
            p["role_hint"],
            p["total_pages"],
            p["scanned_pages"],
            p["vector_cad_pages"],
        ):
            complex_parts.append(p)
        else:
            simple_parts.append(p)

    groups: list[dict[str, Any]] = []
    grp_idx = 0

    for p in complex_parts:
        grp_idx += 1
        groups.append(
            {
                "group_id": f"G{grp_idx:02d}_{p['part_slug']}",
                "group_type": "complex_ic",
                "total_pages": p["total_pages"],
                "pending_count": 0 if p["action"] == "skip_verified" else 1,
                "parts": [p],
            }
        )

    # Pack simple parts: up to max_group_size parts and <= 20 combined pages per group
    max_group_size = max(1, int(max_group_size))
    current_batch: list[dict[str, Any]] = []
    current_pages = 0
    for p in simple_parts:
        p_pages = max(1, int(p["total_pages"]))
        if current_batch and (
            len(current_batch) >= max_group_size or current_pages + p_pages > 20
        ):
            grp_idx += 1
            groups.append(
                {
                    "group_id": f"G{grp_idx:02d}_discrete_{len(current_batch)}",
                    "group_type": "discrete_simple",
                    "total_pages": current_pages,
                    "pending_count": sum(1 for x in current_batch if x["action"] != "skip_verified"),
                    "parts": current_batch,
                }
            )
            current_batch = []
            current_pages = 0
        current_batch.append(p)
        current_pages += p_pages

    if current_batch:
        grp_idx += 1
        groups.append(
            {
                "group_id": f"G{grp_idx:02d}_discrete_{len(current_batch)}",
                "group_type": "discrete_simple",
                "total_pages": current_pages,
                "pending_count": sum(1 for x in current_batch if x["action"] != "skip_verified"),
                "parts": current_batch,
            }
        )

    plan = {
        "schema_version": SCHEMA_VERSION,
        "src_dir": str(src_dir),
        "out_dir": str(out_dir),
        "manifest_used": str(manifest_path) if manifest_path is not None else "",
        "summary": {
            "total_manifest_entries": len(entries),
            "valid_parts": len(valid_parts),
            "missing_count": len(missing_datasheets),
            "pending_parts": sum(1 for p in valid_parts if p["action"] != "skip_verified"),
            "skip_verified_parts": sum(1 for p in valid_parts if p["action"] == "skip_verified"),
            "resync_required_parts": sum(1 for p in valid_parts if p["action"] == "resync_required"),
            "total_groups": len(groups),
        },
        "missing_datasheets": missing_datasheets,
        "groups": groups,
    }

    plan_path = out_dir / "batch_plan.json"
    _write_json_lf(plan_path, plan)
    return plan
