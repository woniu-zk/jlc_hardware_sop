"""Download transport: redirects, magic bytes, limits, retries — all offline."""

from __future__ import annotations

import pytest

from conftest import FakeOpener, FakeResponse
from hw_intake.transport import FetchError, Transport

PDF_BYTES = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


def make_transport(routes, **kwargs) -> Transport:
    return Transport(
        opener=FakeOpener(routes),
        sleep=lambda _seconds: None,
        clock=lambda: 0.0,
        min_interval=0.0,
        **kwargs,
    )


def test_download_pdf_records_size_and_hash(tmp_path) -> None:
    transport = make_transport({"https://example.test/a.pdf": FakeResponse(200, PDF_BYTES, {"Content-Type": "application/pdf"})})
    dest = tmp_path / "out" / "a.pdf"
    result = transport.download("https://example.test/a.pdf", dest)
    assert result.status == 200
    assert result.content_type == "application/pdf"
    assert result.size_bytes == len(PDF_BYTES)
    assert result.sha256 == __import__("hashlib").sha256(PDF_BYTES).hexdigest()
    assert dest.read_bytes() == PDF_BYTES


def test_html_is_rejected_and_temp_removed(tmp_path) -> None:
    transport = make_transport({"https://example.test/page": FakeResponse(200, b"<html>login</html>", {"Content-Type": "text/html"})})
    dest = tmp_path / "page.pdf"
    with pytest.raises(FetchError) as caught:
        transport.download("https://example.test/page", dest)
    assert caught.value.code == "not_pdf"
    assert not dest.exists()


def test_redirect_chain_is_followed_and_recorded(tmp_path) -> None:
    routes = {
        "https://example.test/start": FakeResponse(302, b"", {"Location": "https://cdn.example.test/final.pdf"}),
        "https://cdn.example.test/final.pdf": FakeResponse(200, PDF_BYTES, {"Content-Type": "application/pdf"}),
    }
    transport = make_transport(routes)
    result = transport.download("https://example.test/start", tmp_path / "final.pdf")
    assert result.final_url == "https://cdn.example.test/final.pdf"
    assert result.redirects == ["https://example.test/start"]


def test_http_error_is_mapped(tmp_path) -> None:
    transport = make_transport({})
    with pytest.raises(FetchError) as caught:
        transport.download("https://example.test/missing.pdf", tmp_path / "missing.pdf")
    assert caught.value.code == "http_404"


def test_transient_error_is_retried_once(tmp_path) -> None:
    calls = {"count": 0}

    def handler(_request):
        calls["count"] += 1
        if calls["count"] == 1:
            return FakeResponse(503, b"")
        return FakeResponse(200, PDF_BYTES, {"Content-Type": "application/pdf"})

    transport = make_transport({"https://example.test/a.pdf": handler}, retries=1)
    result = transport.download("https://example.test/a.pdf", tmp_path / "a.pdf")
    assert calls["count"] == 2
    assert result.status == 200


def test_size_cap_aborts(tmp_path) -> None:
    transport = make_transport(
        {"https://example.test/big.pdf": FakeResponse(200, b"%PDF-" + b"x" * 100)},
        max_bytes=10,
    )
    with pytest.raises(FetchError) as caught:
        transport.download("https://example.test/big.pdf", tmp_path / "big.pdf")
    assert caught.value.code == "too_large"
    assert not (tmp_path / "big.pdf").exists()


def test_non_http_scheme_is_refused(tmp_path) -> None:
    transport = make_transport({})
    with pytest.raises(FetchError) as caught:
        transport.download("file:///etc/passwd", tmp_path / "x.pdf")
    assert caught.value.code == "bad_url"


def test_timeout_is_mapped(tmp_path) -> None:
    def handler(_request):
        raise TimeoutError("timed out")

    transport = make_transport({"https://example.test/slow.pdf": handler}, retries=0)
    with pytest.raises(FetchError) as caught:
        transport.download("https://example.test/slow.pdf", tmp_path / "slow.pdf")
    assert caught.value.code == "timeout"


def test_request_returns_json_body() -> None:
    transport = make_transport({"https://api.example.test/x": FakeResponse(200, b'{"ok": true}', {"Content-Type": "application/json"})})
    status, headers, body, final = transport.request("https://api.example.test/x")
    assert status == 200
    assert headers["Content-Type"] == "application/json"
    assert body == b'{"ok": true}'
    assert final == "https://api.example.test/x"
