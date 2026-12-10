"""Tests for font-aware PUA normalization (Symbol vs Wingdings vs unknown fonts)."""

from hw_ds.pua_normalize import find_pua_or_unmapped, normalize_span_text


def test_symbol_font_maps_lambda_and_greek_math() -> None:
    res = normalize_span_text("2\uf070\uf06c \uf0b1 10\uf06d\uf057 \uf0a3 25\uf0b0C", "SymbolMT")
    assert res.text == "2πλ ± 10µΩ ≤ 25°C"
    assert res.pua_chars_found == 7
    assert res.mapped_count == 7
    assert res.unmapped_count == 0
    assert not res.has_unmapped_glyphs


def test_wingdings_font_maps_same_codepoint_to_bullet() -> None:
    # Crucial: \uf06c in Symbol is λ, in Wingdings is •
    res = normalize_span_text("\uf06c Item \uf0fc OK \uf075 Diamond", "Wingdings-Regular")
    assert res.text == "• Item ✓ OK ◆ Diamond"
    assert res.mapped_count == 3
    assert not res.has_unmapped_glyphs


def test_unknown_font_never_guesses_pua_or_ffff() -> None:
    res = normalize_span_text("Val=\uf06c End=\uffff Bad=\ufffd", "CustomSubsetFont")
    assert res.text == "Val=[UNMAPPED:U+F06C] End=[UNMAPPED:U+FFFF] Bad=[UNMAPPED:U+FFFD]"
    assert res.has_unmapped_glyphs
    assert res.unmapped_count == 3
    assert res.unmapped_codepoints == ["U+F06C", "U+FFFF", "U+FFFD"]


def test_fullwidth_safe_punctuation_normalized_for_all_fonts() -> None:
    res = normalize_span_text("3\uff0e3V\uff0d5\uff0e0V", "Arial")
    assert res.text == "3.3V-5.0V"
    assert res.pua_chars_found == 0


def test_find_pua_or_unmapped_detects_both_raw_and_placeholder() -> None:
    hits = find_pua_or_unmapped("text \uf06d [UNMAPPED:U+FFFF] \ufffd")
    assert "[UNMAPPED:U+FFFF]" in hits
    assert "U+F06D" in hits
    assert "U+FFFD" in hits
    assert find_pua_or_unmapped("clean 3.3V ±5% 10µF 100Ω 2π") == []


def test_symbol_font_ascii_codepoints_remapped_and_normal_font_untouched() -> None:
    # Legacy PDFs using Symbol font encode µ as 'm', Ω as 'W', π as 'p', Δ as 'D'
    sym_res = normalize_span_text("100m 10W 2p D", "ABCDEF+Symbol")
    assert sym_res.text == "100µ 10Ω 2π Δ"
    assert sym_res.symbol_ascii_remapped == 4

    # Normal fonts must NOT remap ASCII letters
    helv_res = normalize_span_text("100mF 10kW 2p D", "Helvetica")
    assert helv_res.text == "100mF 10kW 2p D"
    assert helv_res.symbol_ascii_remapped == 0
