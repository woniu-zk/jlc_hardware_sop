"""File storage helpers: hashing, atomic placement, archiving and temp names."""

from __future__ import annotations

import hashlib
import os
import shutil
import uuid
from pathlib import Path

SUPPORTED_DATASHEET_EXTS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
    ".xlsx",
    ".csv",
    ".json",
}
REJECTED_DIR = "_rejected"
SUPERSEDED_DIR = "_superseded"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def temp_path(directory: Path, *, suffix: str = ".pdf") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f".download-{uuid.uuid4().hex}{suffix}"


def move_into_place(source: Path, target: Path) -> None:
    """Atomically move ``source`` over ``target`` (same volume assumed)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    os.replace(source, target)


def copy_to_temp(source: Path, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    dest = temp_path(directory, suffix=source.suffix.lower() or ".bin")
    shutil.copyfile(source, dest)
    return dest


def archive_superseded(path: Path, archive_dir: Path, *, stamp: str) -> Path:
    archive_dir.mkdir(parents=True, exist_ok=True)
    target = archive_dir / f"{path.stem}.{stamp}{path.suffix}"
    counter = 2
    while target.exists():
        target = archive_dir / f"{path.stem}.{stamp}_{counter}{path.suffix}"
        counter += 1
    os.replace(path, target)
    return target
