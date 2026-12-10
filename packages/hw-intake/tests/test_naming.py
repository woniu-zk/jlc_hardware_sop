"""File naming contract."""

from __future__ import annotations

from pathlib import Path

from hw_intake.naming import (
    build_filename,
    first_designator,
    normalize_lcsc_id,
    sanitize,
    unique_path,
)


def test_first_designator_handles_ranges_and_lists() -> None:
    assert first_designator("D3-D5") == "D3"
    assert first_designator("U9, U10") == "U9"
    assert first_designator("") == ""


def test_build_filename_matches_pipeline_convention() -> None:
    assert build_filename("U9", "ES7210", "C365743") == "U9_ES7210_C365743.pdf"
    assert build_filename("U9", "ES7210", "") == "U9_ES7210.pdf"
    assert build_filename("", "TPS5430DDA", "C1234") == "TPS5430DDA_C1234.pdf"
    assert build_filename("D3-D5", "BAT54C", "") == "D3_BAT54C.pdf"


def test_build_filename_sanitizes_unsafe_characters() -> None:
    assert build_filename("U9", "ES7210/QFN (32)", "C365743") == "U9_ES7210_QFN_32_C365743.pdf"
    assert build_filename("", "", "") == "part.pdf"


def test_normalize_lcsc_id() -> None:
    assert normalize_lcsc_id("c365743") == "C365743"
    assert normalize_lcsc_id("C100") == "C100"
    assert normalize_lcsc_id("365743") == ""
    assert normalize_lcsc_id("") == ""


def test_sanitize_strips_edge_separators_and_collapses() -> None:
    assert sanitize("__A  B__") == "A_B"
    assert sanitize("x" * 200).__len__() == 64


def test_unique_path_appends_counter(tmp_path: Path) -> None:
    target = tmp_path / "U9_ES7210.pdf"
    assert unique_path(target) == target
    target.write_bytes(b"x")
    assert unique_path(target).name == "U9_ES7210_2.pdf"
    (tmp_path / "U9_ES7210_2.pdf").write_bytes(b"x")
    assert unique_path(target).name == "U9_ES7210_3.pdf"
