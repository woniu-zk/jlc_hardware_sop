"""Manifest v2 read/write contract."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hw_intake.manifest import ManifestError, entry_key, iter_entries, load_manifest, manifest_path


def test_missing_manifest_is_empty_and_saves_v2(tmp_path: Path) -> None:
    path = manifest_path(tmp_path)
    doc = load_manifest(path)
    assert doc.items == []
    doc.upsert(
        entry_key({"designator": "U9", "model": "ES7210"}),
        {"designator": "U9", "model": "ES7210", "filename": "a.pdf", "ok": True},
    )
    doc.save()
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "manifest must not carry a BOM"
    assert b"\r\n" not in raw, "manifest must use LF endings"
    payload = json.loads(raw.decode("utf-8"))
    assert payload["schema_version"] == "2"
    assert payload["items"][0]["filename"] == "a.pdf"


def test_reads_bare_array_and_upgrades(tmp_path: Path) -> None:
    path = manifest_path(tmp_path)
    path.write_text(
        json.dumps([{"designator": "U9", "model": "ES7210", "filename": "u9.pdf"}]),
        encoding="utf-8",
    )
    doc = load_manifest(path)
    assert len(doc.items) == 1
    doc.save()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "2"
    assert payload["items"][0]["model"] == "ES7210"


def test_reads_wrapper_key_and_preserves_top_level(tmp_path: Path) -> None:
    path = manifest_path(tmp_path)
    path.write_text(
        json.dumps(
            {
                "schema_version": "1",
                "project": "board-a",
                "datasheets": [{"designator": "U1", "model": "MCU", "filename": "u1.pdf"}],
            }
        ),
        encoding="utf-8",
    )
    doc = load_manifest(path)
    assert len(doc.items) == 1
    doc.save()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["project"] == "board-a"
    assert payload["schema_version"] == "2"
    assert payload["items"][0]["designator"] == "U1"


def test_upsert_updates_by_key_and_keeps_unknown_fields(tmp_path: Path) -> None:
    path = manifest_path(tmp_path)
    path.write_text(
        json.dumps(
            {
                "schema_version": "2",
                "items": [
                    {
                        "designator": "U9",
                        "model": "ES7210",
                        "filename": "old.pdf",
                        "note_from_human": "keep me",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    doc = load_manifest(path)
    entry = doc.upsert(entry_key({"designator": "u9", "model": "es7210"}), {"filename": "new.pdf", "ok": True})
    assert entry["filename"] == "new.pdf"
    assert entry["note_from_human"] == "keep me"
    assert len(doc.items) == 1


def test_invalid_json_raises_manifest_error(tmp_path: Path) -> None:
    path = manifest_path(tmp_path)
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ManifestError):
        load_manifest(path)


def test_iter_entries_matches_designator_tokens(tmp_path: Path) -> None:
    path = manifest_path(tmp_path)
    path.write_text(
        json.dumps(
            {
                "schema_version": "2",
                "items": [
                    {"designator": "U9", "model": "ES7210"},
                    {"designator": "D3-D5", "model": "BAT54"},
                    {"designator": "U90", "model": "OTHER"},
                ],
            }
        ),
        encoding="utf-8",
    )
    doc = load_manifest(path)
    assert [entry["model"] for entry in iter_entries(doc, ["d5"])] == ["BAT54"]
    assert [entry["model"] for entry in iter_entries(doc, ["U9"])] == ["ES7210"]
    assert [entry["model"] for entry in iter_entries(doc, ["U90"])] == ["OTHER"]
    assert len(iter_entries(doc, [])) == 3


def test_entry_key_falls_back_to_filename() -> None:
    assert entry_key({"designator": "", "model": "", "filename": "A.PDF"}) == ("", "a.pdf")
    assert entry_key({"designator": "U9", "model": "ES7210", "lcsc_id": "C1"}) == ("u9", "es7210")
