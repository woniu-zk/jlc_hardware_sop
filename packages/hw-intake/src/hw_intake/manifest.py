"""Read, update and atomically rewrite ``datasheets_manifest.json``.

The writer upgrades the document to ``{"schema_version": "2", "items": [...]}``
because ``hw-ds batch-plan`` accepts that shape directly, while still reading the
legacy bare-array form and the legacy wrapper keys. Entries are updated by key so
unknown fields written by hand survive a round trip.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from hw_intake.jsonio import read_json, write_json_atomic

MANIFEST_NAME = "datasheets_manifest.json"
CONTRACT_VERSION = "2"
_DESIGNATOR_RE = re.compile(r"[A-Za-z]{1,4}\d{1,3}")
_ITEM_KEYS = ("items", "datasheets", "parts", "entries")


class ManifestError(ValueError):
    """Raised when the manifest cannot be interpreted."""


@dataclass
class ManifestDoc:
    path: Path
    items: list[dict[str, Any]] = field(default_factory=list)
    extra_top: dict[str, Any] = field(default_factory=dict)

    def keys(self) -> list[tuple[str, str]]:
        return [entry_key(entry) for entry in self.items]

    def find(self, key: tuple[str, str]) -> dict[str, Any] | None:
        for entry in self.items:
            if entry_key(entry) == key:
                return entry
        return None

    def filenames(self) -> set[str]:
        return {
            str(entry.get("filename", "")).strip().casefold()
            for entry in self.items
            if str(entry.get("filename", "")).strip()
        }

    def upsert(self, key: tuple[str, str], updates: dict[str, Any]) -> dict[str, Any]:
        current = self.find(key)
        if current is None:
            entry = dict(updates)
            self.items.append(entry)
            return entry
        current.update(updates)
        return current

    def as_json(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"schema_version": CONTRACT_VERSION}
        payload.update(self.extra_top)
        payload["items"] = self.items
        return payload

    def save(self) -> None:
        write_json_atomic(self.path, self.as_json())


def entry_key(entry: dict[str, Any]) -> tuple[str, str]:
    designator = str(entry.get("designator", "") or "").strip().casefold()
    model = str(entry.get("model", "") or "").strip().casefold()
    if model:
        return designator, model
    filename = str(entry.get("filename", "") or "").strip().casefold()
    return designator, filename


def load_manifest(path: Path, *, missing_ok: bool = True) -> ManifestDoc:
    if not path.exists():
        if not missing_ok:
            raise ManifestError(f"manifest not found: {path}")
        return ManifestDoc(path=path)
    try:
        raw = read_json(path)
    except (OSError, ValueError) as exc:
        raise ManifestError(f"cannot read {path.name}: {exc}") from None
    if isinstance(raw, list):
        return ManifestDoc(path=path, items=[item for item in raw if isinstance(item, dict)])
    if isinstance(raw, dict):
        for key in _ITEM_KEYS:
            if isinstance(raw.get(key), list):
                items = [item for item in raw[key] if isinstance(item, dict)]
                extra = {k: v for k, v in raw.items() if k != key and k != "schema_version"}
                return ManifestDoc(path=path, items=items, extra_top=extra)
        extra = {k: v for k, v in raw.items() if k != "schema_version"}
        return ManifestDoc(path=path, items=[], extra_top=extra)
    raise ManifestError(f"unexpected manifest root type: {type(raw).__name__}")


def manifest_path(src_dir: Path) -> Path:
    return src_dir / MANIFEST_NAME


def iter_entries(doc: ManifestDoc, designators: Iterable[str] | None = None) -> list[dict[str, Any]]:
    wanted = {value.strip().casefold() for value in (designators or ()) if value.strip()}
    if not wanted:
        return list(doc.items)
    selected: list[dict[str, Any]] = []
    for entry in doc.items:
        field = str(entry.get("designator", "") or "")
        tokens = {token.casefold() for token in _DESIGNATOR_RE.findall(field)}
        if tokens & wanted:
            selected.append(entry)
    return selected
