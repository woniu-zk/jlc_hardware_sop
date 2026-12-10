"""Font-aware PUA (Private Use Area) normalization for PDF text spans."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

SYMBOL_PUA_MAP: dict[str, str] = {
    "\uf020": " ",
    "\uf02b": "+",
    "\uf02c": ",",
    "\uf02d": "-",
    "\uf03d": "=",
    "\uf057": "Ω",
    "\uf067": "γ",
    "\uf06c": "λ",
    "\uf06d": "µ",
    "\uf070": "π",
    "\uf071": "θ",
    "\uf075": "υ",
    "\uf077": "ω",
    "\uf07e": "~",
    "\uf0a3": "≤",
    "\uf0b0": "°",
    "\uf0b1": "±",
    "\uf0b3": "≥",
    "\uf0b4": "×",
    "\uf0b7": "•",
    "\uf0d7": "×",
}

WINGDINGS_PUA_MAP: dict[str, str] = {
    "\uf06c": "•",
    "\uf075": "◆",
    "\uf0a7": "▪",
    "\uf0d8": "➢",
    "\uf0fc": "✓",
}

# Standard Adobe Symbol Encoding ASCII/Latin-1 codepoints used by legacy PDFs
# (e.g. "100mF" in Symbol font actually means "100µF", "10kW" means "10kΩ").
SYMBOL_ASCII_MAP: dict[str, str] = {
    "A": "Α",
    "B": "Β",
    "G": "Γ",
    "D": "Δ",
    "E": "Ε",
    "Z": "Ζ",
    "H": "Η",
    "Q": "Θ",
    "I": "Ι",
    "K": "Κ",
    "L": "Λ",
    "M": "Μ",
    "N": "Ν",
    "X": "Ξ",
    "O": "Ο",
    "P": "Π",
    "R": "Ρ",
    "S": "Σ",
    "T": "Τ",
    "U": "Υ",
    "F": "Φ",
    "C": "Χ",
    "Y": "Ψ",
    "W": "Ω",
    "a": "α",
    "b": "β",
    "g": "γ",
    "d": "δ",
    "e": "ε",
    "z": "ζ",
    "h": "η",
    "q": "θ",
    "i": "ι",
    "k": "κ",
    "l": "λ",
    "m": "µ",
    "n": "ν",
    "x": "ξ",
    "o": "ο",
    "p": "π",
    "r": "ρ",
    "s": "σ",
    "t": "τ",
    "u": "υ",
    "f": "φ",
    "c": "χ",
    "y": "ψ",
    "w": "ω",
    "\u00a3": "≤",
    "\u00a5": "∞",
    "\u00b0": "°",
    "\u00b1": "±",
    "\u00b3": "≥",
    "\u00b4": "×",
    "\u00b7": "•",
    "\u00b8": "÷",
    "\u00b9": "≠",
    "\u00bb": "≈",
}

COMMON_FULLWIDTH_MAP: dict[str, str] = {
    "\uff0e": ".",
    "\uff0d": "-",
}

UNMAPPED_PLACEHOLDER_RE = re.compile(r"\[UNMAPPED:U\+[0-9A-Fa-f]{4,6}\]")


def is_pua_or_invalid_char(ch: str) -> bool:
    """Return True if ch is in PUA (U+E000..U+F8FF) or U+FFFD / U+FFFF."""
    cp = ord(ch)
    return (0xE000 <= cp <= 0xF8FF) or cp in (0xFFFD, 0xFFFF)


@dataclass
class PuaNormalizeResult:
    """Result of normalizing a text span with font awareness."""

    text: str
    pua_chars_found: int = 0
    mapped_count: int = 0
    unmapped_count: int = 0
    symbol_ascii_remapped: int = 0
    unmapped_codepoints: list[str] = field(default_factory=list)

    @property
    def has_unmapped_glyphs(self) -> bool:
        return self.unmapped_count > 0


def _is_symbol_font(font_name: str) -> bool:
    lower = (font_name or "").lower()
    return ("symbol" in lower and "symbols" not in lower) or "mt-extra" in lower


def _select_font_map(font_name: str) -> dict[str, str] | None:
    lower = (font_name or "").lower()
    if _is_symbol_font(font_name):
        return SYMBOL_PUA_MAP
    if "wingdings" in lower or "webdings" in lower:
        return WINGDINGS_PUA_MAP
    return None


def normalize_span_text(text: str, font_name: str = "") -> PuaNormalizeResult:
    """Normalize a PDF text span using font-aware Symbol (PUA + ASCII) / Wingdings mapping.

    Unknown PUA / U+FFFD / U+FFFF glyphs are never guessed and are replaced
    with ``[UNMAPPED:U+XXXX]``.
    """
    if not text:
        return PuaNormalizeResult(text="")

    is_symbol = _is_symbol_font(font_name)
    font_map = _select_font_map(font_name)
    # A span using Microsoft Symbol PUA (0xF0xx) already encodes symbols in PUA;
    # do NOT also remap plain ASCII letters (e.g. 'C' in '25\uf0b0C') in that span.
    apply_symbol_ascii = is_symbol and not any(is_pua_or_invalid_char(c) for c in text)
    out: list[str] = []
    pua_found = 0
    mapped = 0
    unmapped = 0
    sym_ascii = 0
    unmapped_cps: list[str] = []

    for ch in text:
        if ch in COMMON_FULLWIDTH_MAP:
            out.append(COMMON_FULLWIDTH_MAP[ch])
            continue

        if is_pua_or_invalid_char(ch):
            pua_found += 1
            if font_map is not None and ch in font_map:
                out.append(font_map[ch])
                mapped += 1
            else:
                cp_str = f"U+{ord(ch):04X}"
                out.append(f"[UNMAPPED:{cp_str}]")
                unmapped += 1
                if cp_str not in unmapped_cps:
                    unmapped_cps.append(cp_str)
            continue

        if apply_symbol_ascii and ch in SYMBOL_ASCII_MAP:
            mapped_ch = SYMBOL_ASCII_MAP[ch]
            out.append(mapped_ch)
            if mapped_ch != ch:
                sym_ascii += 1
            continue

        out.append(ch)

    return PuaNormalizeResult(
        text="".join(out),
        pua_chars_found=pua_found,
        mapped_count=mapped,
        unmapped_count=unmapped,
        symbol_ascii_remapped=sym_ascii,
        unmapped_codepoints=unmapped_cps,
    )


def find_pua_or_unmapped(text: str) -> list[str]:
    """Scan a string for any raw PUA/FFFD/FFFF chars or [UNMAPPED:U+XXXX] markers."""
    hits: list[str] = []
    for m in UNMAPPED_PLACEHOLDER_RE.finditer(text):
        hits.append(m.group(0))
    for ch in text:
        if is_pua_or_invalid_char(ch):
            hits.append(f"U+{ord(ch):04X}")
    return hits
