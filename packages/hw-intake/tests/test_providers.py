"""Provider chain: order, availability and LCSC page parsing (offline fixtures)."""

from __future__ import annotations

import json
from pathlib import Path

from hw_intake.providers import LOOKUP_ORDER, build_providers
from hw_intake.providers.base import DiscoveryContext
from hw_intake.providers.lcsc import LcscProvider, parse_product_page, product_page_url
from hw_intake.providers.local_repo import LocalRepoProvider
from hw_intake.providers.search_api import SearchApiProvider
from hw_intake.providers.vendor_patterns import VendorPatternProvider
from hw_intake.vendors import load_rules

FIXTURE = Path(__file__).parent / "fixtures" / "lcsc_product_C2913202.html"
PDF_URL = (
    "https://datasheet.lcsc.com/datasheet/pdf/"
    "24a44651a4767a6582addcdaa9cab2ca.pdf?productCode=C2913202"
)


class StubTransport:
    def __init__(self, body: bytes | str, status: int = 200) -> None:
        self.body = body.encode("utf-8") if isinstance(body, str) else body
        self.status = status
        self.calls: list[tuple[str, dict]] = []

    def request(self, url, *, headers=None, accept="application/json", max_bytes=2_000_000):  # noqa: ANN001
        self.calls.append((url, dict(headers or {})))
        return self.status, {"Content-Type": "text/html"}, self.body, url


def ctx(tmp_path: Path, *, offline: bool = False, transport=None, env=None) -> DiscoveryContext:
    return DiscoveryContext(
        src_dir=tmp_path,
        offline=offline,
        transport=transport,
        env=env if env is not None else {},
    )


ESP32 = {"model": "ESP32-S3-WROOM-1-N16R8", "lcsc_id": "C2913202"}


def test_lookup_order_matches_documentation() -> None:
    assert [provider.name for provider in build_providers()] == list(LOOKUP_ORDER)


def test_lcsc_is_available_without_credentials(tmp_path: Path) -> None:
    state = LcscProvider().status(ctx(tmp_path))
    assert state.status == "available"
    assert "credential-free" in state.reason


def test_lcsc_product_page_yields_file_page_and_metadata(tmp_path: Path) -> None:
    transport = StubTransport(FIXTURE.read_bytes())
    candidates = LcscProvider().candidates(ESP32, ctx(tmp_path, transport=transport))

    assert [candidate.kind for candidate in candidates] == ["file", "page", "metadata"]
    assert candidates[0].url == PDF_URL
    assert candidates[1].url == product_page_url("C2913202")
    assert "C2913202" in candidates[2].reason
    assert "ESPRESSIF" in candidates[2].reason
    assert transport.calls[0][0] == "https://www.lcsc.com/product-detail/C2913202.html"


def test_lcsc_requires_a_c_number(tmp_path: Path) -> None:
    candidates = LcscProvider().candidates({"model": "ESP32-S3"}, ctx(tmp_path, transport=StubTransport(b"")))
    assert candidates[0].status == "miss"
    assert "C-number" in candidates[0].reason


def test_lcsc_detects_product_code_mismatch(tmp_path: Path) -> None:
    html = FIXTURE.read_text(encoding="utf-8").replace('"productCode":"C2913202"', '"productCode":"C999999"')
    candidates = LcscProvider().candidates(ESP32, ctx(tmp_path, transport=StubTransport(html)))
    assert candidates[0].status == "error"
    assert "different product code" in candidates[0].reason


def test_lcsc_http_error_is_reported(tmp_path: Path) -> None:
    candidates = LcscProvider().candidates(
        ESP32, ctx(tmp_path, transport=StubTransport(b"not found", status=404))
    )
    assert candidates[0].status == "error"
    assert "HTTP 404" in candidates[0].reason
    assert "add --url" in candidates[0].reason


def test_lcsc_offline_is_silent(tmp_path: Path) -> None:
    assert LcscProvider().status(ctx(tmp_path, offline=True)).status == "unavailable"
    assert LcscProvider().candidates(ESP32, ctx(tmp_path, offline=True)) == []


def test_parse_product_page_reads_real_values() -> None:
    record = parse_product_page(FIXTURE.read_text(encoding="utf-8"))
    assert record == {
        "pdf_url": PDF_URL,
        "product_code": "C2913202",
        "product_model": "ESP32-S3-WROOM-1-N16R8",
        "brand": "ESPRESSIF",
        "package": "SMD,25.5x18mm",
        "stock": "30345",
    }


def test_vendor_provider_uses_rules(tmp_path: Path) -> None:
    provider = VendorPatternProvider(load_rules())
    candidates = provider.candidates(
        {"manufacturer": "Texas Instruments", "model": "TPS5430DDA", "lcsc_id": "C1234"},
        ctx(tmp_path),
    )
    assert [candidate.url for candidate in candidates] == [
        "https://www.ti.com/lit/ds/symlink/tps5430dda.pdf"
    ]


def test_vendor_provider_offline_is_silent(tmp_path: Path) -> None:
    provider = VendorPatternProvider(load_rules())
    assert provider.status(ctx(tmp_path, offline=True)).status == "unavailable"
    assert provider.candidates({"manufacturer": "ti", "model": "X1"}, ctx(tmp_path, offline=True)) == []


def test_custom_rules_file_extends_patterns(tmp_path: Path) -> None:
    rules_file = tmp_path / "rules.json"
    rules_file.write_text(
        json.dumps({"vendor_patterns": {"acme": ["https://acme.test/{model_lower}.pdf"]}}),
        encoding="utf-8",
    )
    rules = load_rules(rules_file)
    provider = VendorPatternProvider(rules)
    candidates = provider.candidates({"manufacturer": "Acme", "model": "ACME123"}, ctx(tmp_path))
    assert candidates[0].url == "https://acme.test/acme123.pdf"


def test_local_repo_finds_matching_files_only(tmp_path: Path) -> None:
    (tmp_path / "ES7210_eval.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "notes.txt").write_text("ignore me", encoding="utf-8")
    provider = LocalRepoProvider()
    candidates = provider.candidates({"model": "ES7210"}, ctx(tmp_path))
    assert [Path(candidate.url).name for candidate in candidates] == ["ES7210_eval.pdf"]


def test_search_provider_is_deferred(tmp_path: Path) -> None:
    provider = SearchApiProvider()
    state = provider.status(ctx(tmp_path))
    assert state.status == "deferred"
    assert provider.candidates({"model": "X"}, ctx(tmp_path)) == []


def test_acquisition_rules_pattern_count() -> None:
    rules = load_rules()
    assert rules.pattern_count >= 2
    assert rules.hosts_for("Texas Instruments") == ("ti.com",)
