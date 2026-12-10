"""Identity probing: does the PDF show the requested order code, package and revision?"""

from __future__ import annotations

from pathlib import Path

import pymupdf

from conftest import make_pdf
from hw_intake.identity import classify, normalize_package, probe_pdf


def test_exact_match(tmp_path: Path) -> None:
    pdf = make_pdf(tmp_path / "ds.pdf")
    probe = probe_pdf(pdf)
    assert probe.page_count == 2
    assert probe.has_text
    identity = classify(probe, "ES7210", "QFN-32")
    assert identity.match == "exact"
    assert identity.mpn == "ES7210"
    assert identity.package == "QFN-32"
    assert "Rev 1.2" in identity.doc_rev
    assert any("mpn: ES7210" in item for item in identity.evidence)


def test_hyphenated_order_code_matches_exactly(tmp_path: Path) -> None:
    pdf = make_pdf(
        tmp_path / "ds.pdf",
        title="ESP32-S3-WROOM-1 ESP32-S3-WROOM-1U 技术规格书",
        package="",
        extra="订购信息 ESP32-S3-WROOM-1-N16R8 16 MB Flash 8 MB PSRAM",
    )
    identity = classify(probe_pdf(pdf), "ESP32-S3-WROOM-1-N16R8", "")
    assert identity.match == "exact"
    assert identity.mpn == "ESP32-S3-WROOM-1-N16R8"


def test_suffix_family_is_partial_not_exact(tmp_path: Path) -> None:
    pdf = make_pdf(tmp_path / "ds.pdf", title="Everest Semiconductor ES7210A Datasheet")
    identity = classify(probe_pdf(pdf), "ES7210", "")
    assert identity.match == "partial"
    assert any("substring" in item for item in identity.evidence)


def test_package_mismatch_downgrades_to_partial(tmp_path: Path) -> None:
    pdf = make_pdf(tmp_path / "ds.pdf", package="QFN-24 Package")
    identity = classify(probe_pdf(pdf), "ES7210", "QFN-32")
    assert identity.match == "partial"
    assert identity.package == "QFN-24"
    assert any("package mismatch" in item for item in identity.evidence)


def test_package_absent_is_not_a_mismatch(tmp_path: Path) -> None:
    pdf = make_pdf(tmp_path / "ds.pdf", package="")
    identity = classify(probe_pdf(pdf), "ES7210", "QFN-32")
    assert identity.match == "exact"
    assert any("package not stated" in item for item in identity.evidence)


def test_scanned_pdf_is_unknown(tmp_path: Path) -> None:
    pdf = make_pdf(tmp_path / "scanned.pdf", body_text=False)
    probe = probe_pdf(pdf)
    assert not probe.has_text
    identity = classify(probe, "ES7210", "QFN-32")
    assert identity.match == "unknown"
    assert any("no extractable text" in item for item in identity.evidence)


def test_permission_restricted_pdf_still_probes(tmp_path: Path) -> None:
    source = make_pdf(tmp_path / "plain.pdf")
    document = pymupdf.open(str(source))
    restricted = tmp_path / "restricted.pdf"
    document.save(
        str(restricted),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner-secret",
        user_pw="",
        permissions=pymupdf.PDF_PERM_PRINT,
    )
    document.close()
    probe = probe_pdf(restricted)
    assert probe.has_text
    assert classify(probe, "ES7210", "").match == "exact"


def test_password_locked_pdf_is_unknown(tmp_path: Path) -> None:
    source = make_pdf(tmp_path / "plain.pdf")
    document = pymupdf.open(str(source))
    locked = tmp_path / "locked.pdf"
    document.save(
        str(locked),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner-secret",
        user_pw="user-secret",
    )
    document.close()
    probe = probe_pdf(locked)
    assert probe.encrypted is True
    assert probe.error
    assert classify(probe, "ES7210", "").match == "unknown"


def test_revision_letter(tmp_path: Path) -> None:
    pdf = make_pdf(tmp_path / "ds.pdf", revision="Revision B")
    identity = classify(probe_pdf(pdf), "ES7210", "")
    assert identity.doc_rev.upper().endswith("B")


def test_unreadable_source_is_unknown(tmp_path: Path) -> None:
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf at all")
    probe = probe_pdf(broken)
    assert probe.error
    identity = classify(probe, "ES7210", "")
    assert identity.match == "unknown"


def test_normalize_package_variants() -> None:
    assert normalize_package("QFN-32") == "QFN-32"
    assert normalize_package("qfn32") == "QFN-32"
    assert normalize_package("QFN 32 (4x4mm)") == "QFN-32"
    assert normalize_package("LQFP-48 package") == "LQFP-48"
    assert normalize_package("") == ""
