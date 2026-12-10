"""Datasheet identity probing: is this PDF actually the part we asked for?

The probe only reads the first pages for text; identity is about matching the
requested order code, package family and document revision. It never claims a
specification value — specifications always come from the manufacturer datasheet
itself, per the pipeline's authority rule.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from hw_intake.models import Identity

_PACKAGE_FAMILIES = (
    "WLCSP",
    "LQFP",
    "TQFP",
    "QFN",
    "DFN",
    "TSSOP",
    "MSOP",
    "SSOP",
    "SOIC",
    "SOP",
    "SOT",
    "BGA",
    "LGA",
    "DIP",
    "CSP",
    "QFP",
)
PACKAGE_RE = re.compile(
    r"(?i)\b(" + "|".join(_PACKAGE_FAMILIES) + r")[-\s]?(\d{1,3})\b"
)
REV_RE = re.compile(
    r"(?i)\b(?:rev(?:ision)?|ver(?:sion)?|版本)\s*[:#.]?\s*(\d+(?:\.\d+)*|[A-Z](?![a-z]))"
)
# Hyphens belong to order codes (ESP32-S3-WROOM-1-N16R8, TPS5430-DDA), so they are
# token characters; without this an exact whole-part match is impossible for them.
_TOKEN_RE = re.compile(r"[0-9A-Za-z][0-9A-Za-z._/+-]*")
_SEPARATORS_RE = re.compile(r"[^0-9A-Za-z]+")
_WS_RE = re.compile(r"\s+")

PROBE_PAGES = 3
MIN_TEXT_CHARS = 40


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text or "")
    normalized = normalized.replace("\u00a0", " ").replace("\u3000", " ")
    return _WS_RE.sub(" ", normalized).strip()


def _fold(token: str) -> str:
    return token.casefold()


def _strip_separators(token: str) -> str:
    return _SEPARATORS_RE.sub("", token).casefold()


def normalize_package(text: str) -> str:
    """Return ``FAMILY-N`` for a package string, or ``""`` when unrecognizable."""
    if not text:
        return ""
    match = PACKAGE_RE.search(text)
    if match:
        return f"{match.group(1).upper()}-{match.group(2)}"
    stripped = re.sub(r"(?i)\b(" + "|".join(_PACKAGE_FAMILIES) + r")\b", r"\1", text)
    match = re.search(r"(?i)(" + "|".join(_PACKAGE_FAMILIES) + r")[^0-9]{0,4}(\d{1,3})", stripped)
    if match:
        return f"{match.group(1).upper()}-{match.group(2)}"
    return ""


@dataclass
class PdfProbe:
    path: Path
    page_count: int = 0
    encrypted: bool = False
    has_text: bool = False
    doc_rev: str = ""
    packages: list[str] = field(default_factory=list)
    sample: str = ""
    text: str = ""
    error: str = ""


def probe_pdf(path: Path, *, max_pages: int = PROBE_PAGES) -> PdfProbe:
    probe = PdfProbe(path=path)
    try:
        doc = pymupdf.open(str(path))
    except Exception as exc:  # pragma: no cover - depends on corrupted input
        probe.error = f"cannot open PDF: {exc}"
        return probe
    try:
        if doc.needs_pass:
            # A real password prompt is the only reliable "encrypted" signal: PyMuPDF
            # reports permission-restricted PDFs opened with an empty user password as
            # unencrypted, and their text is readable, so they need no special handling.
            probe.encrypted = True
            doc.authenticate("")
            if doc.needs_pass:
                probe.error = "encrypted PDF requires a password"
                return probe
        probe.page_count = len(doc)
        chunks: list[str] = []
        for index in range(min(max_pages, probe.page_count)):
            try:
                chunks.append(doc[index].get_text("text") or "")
            except Exception:
                continue
    finally:
        try:
            doc.close()
        except Exception:
            pass
    text = normalize_text("\n".join(chunks))
    probe.text = text
    probe.sample = text[:600]
    probe.has_text = len(_WS_RE.sub("", text)) >= MIN_TEXT_CHARS
    if probe.has_text:
        match = REV_RE.search(text)
        if match:
            probe.doc_rev = match.group(0).strip()
        seen: list[str] = []
        for family, number in PACKAGE_RE.findall(text):
            candidate = f"{family.upper()}-{number}"
            if candidate not in seen:
                seen.append(candidate)
        probe.packages = seen[:6]
    return probe


def classify(probe: PdfProbe, model: str, package: str = "") -> Identity:
    evidence: list[str] = []
    if probe.error:
        evidence.append(probe.error)
    if probe.encrypted:
        evidence.append("encrypted with empty password")
    if not probe.has_text:
        if not evidence:
            evidence.append("no extractable text (scanned or image-only)")
        return Identity(match="unknown", mpn="", package="", doc_rev=probe.doc_rev, evidence=evidence)

    expected_model = (model or "").strip()
    if not expected_model:
        if probe.doc_rev:
            evidence.append(f"revision: {probe.doc_rev}")
        return Identity(
            match="unknown",
            mpn="",
            package=probe.packages[0] if probe.packages else "",
            doc_rev=probe.doc_rev,
            evidence=evidence,
        )
    tokens = _TOKEN_RE.findall(probe.text)
    exact_token = ""
    partial = False
    folded = _fold(expected_model)
    stripped = _strip_separators(expected_model)
    for token in tokens:
        if _fold(token) == folded:
            exact_token = token
            break
        if len(stripped) >= 4 and _strip_separators(token) == stripped:
            partial = True
    if exact_token:
        evidence.append(f"mpn: {exact_token}")
    elif folded in probe.text.casefold():
        partial = True
        evidence.append(f"mpn substring only: {expected_model}")

    expected_package = normalize_package(package)
    found_package = probe.packages[0] if probe.packages else ""
    package_state = "unknown"
    if expected_package and found_package:
        package_state = "match" if expected_package == found_package else "mismatch"
        evidence.append(
            f"package: {found_package}"
            if package_state == "match"
            else f"package mismatch: expected {expected_package}, document shows {found_package}"
        )
    elif expected_package:
        evidence.append(f"package not stated on first pages (expected {expected_package})")
    elif found_package:
        evidence.append(f"package: {found_package}")

    if exact_token and package_state != "mismatch":
        match = "exact"
    elif exact_token or partial:
        match = "partial"
    else:
        match = "mismatch"
    if probe.doc_rev:
        evidence.append(f"revision: {probe.doc_rev}")

    return Identity(
        match=match,
        mpn=exact_token or (expected_model if partial else ""),
        package=found_package,
        doc_rev=probe.doc_rev,
        evidence=evidence,
    )
