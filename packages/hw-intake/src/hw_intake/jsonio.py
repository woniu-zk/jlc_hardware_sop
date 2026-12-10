"""Deterministic text/JSON IO helpers (UTF-8 without BOM, LF line endings, atomic replace)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def write_text_atomic(path: Path, text: str, *, encoding: str = "utf-8") -> None:
    """Write text atomically using LF endings.

    The temporary file lives next to the target so ``os.replace`` stays on one
    volume and is therefore atomic on both Windows and POSIX.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding=encoding, newline="\n") as handle:
        handle.write(normalized)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def write_json_atomic(path: Path, data: Any) -> None:
    write_text_atomic(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))
