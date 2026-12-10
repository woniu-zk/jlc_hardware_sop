"""Datasheet file naming contract.

The convention is ``<first designator>_<full order code>_<LCSC id>.pdf`` with any
part omitted when unknown, matching the artefacts already produced by the
pipeline (for example ``U9_ES7210_C365743.pdf``).
"""

from __future__ import annotations

import re
from pathlib import Path

DESIGNATOR_TOKEN = re.compile(r"[A-Za-z]{1,4}\d{1,3}")
LCSC_RE = re.compile(r"^C\d{3,}$", re.IGNORECASE)
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")
_MAX_PART = 64


def first_designator(text: str) -> str:
    """Return the first designator token (``D3-D5`` -> ``D3``)."""
    match = DESIGNATOR_TOKEN.search(text or "")
    return match.group(0) if match else ""


def sanitize(text: str, *, limit: int = _MAX_PART) -> str:
    cleaned = _UNSAFE.sub("_", (text or "").strip())
    cleaned = re.sub(r"_{2,}", "_", cleaned).strip("._-")
    return cleaned[:limit].strip("._-")


def normalize_lcsc_id(text: str) -> str:
    value = (text or "").strip().upper()
    return value if LCSC_RE.match(value) else ""


def build_filename(designator: str, model: str, lcsc_id: str, *, extension: str = ".pdf") -> str:
    parts = [
        sanitize(first_designator(designator)),
        sanitize(model),
        sanitize(normalize_lcsc_id(lcsc_id)),
    ]
    parts = [part for part in parts if part]
    if not parts:
        parts = ["part"]
    return "_".join(parts) + extension


def unique_path(path: Path) -> Path:
    """Return ``path`` or the first free ``name_2``/``name_3`` sibling."""
    if not path.exists():
        return path
    for index in range(2, 100):
        candidate = path.with_name(f"{path.stem}_{index}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise FileExistsError(f"no free filename for {path.name}")
