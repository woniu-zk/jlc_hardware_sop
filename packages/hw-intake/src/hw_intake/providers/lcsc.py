"""LCSC (立创商城) credential-free provider.

The public product page ``https://www.lcsc.com/product-detail/<C-number>.html``
embeds the catalogue record in its Next.js payload, including a direct
``pdfUrl`` on ``datasheet.lcsc.com``. No API key is involved: the page is the
same one a browser loads, and the C-number is the only input needed.

Verified against the real page for ``C2913202`` (ESP32-S3-WROOM-1-N16R8): the
embedded payload carries ``pdfUrl``, ``productCode``, ``productModel``,
``brandNameEn``, ``encapStandard`` and ``stockNumber``.
"""

from __future__ import annotations

import re
from typing import Any

from hw_intake.providers.base import Candidate, DiscoveryContext, ProviderStatus
from hw_intake.transport import FetchError

PRODUCT_PAGE = "https://www.lcsc.com/product-detail/{code}.html"

_PDF_URL_RE = re.compile(r'"pdfUrl"\s*:\s*"(?P<value>[^"\\]+)"')
_CODE_RE = re.compile(r'"productCode"\s*:\s*"(?P<value>[^"\\]+)"')
_MODEL_RE = re.compile(r'"productModel"\s*:\s*"(?P<value>[^"\\]+)"')
_BRAND_RE = re.compile(r'"(?:brandNameEn|manufacturerName)"\s*:\s*"(?P<value>[^"\\]+)"')
_PACKAGE_RE = re.compile(r'"encapStandard"\s*:\s*"(?P<value>[^"\\]+)"')
_STOCK_RE = re.compile(r'"stockNumber"\s*:\s*(?P<value>\d+)')


def product_page_url(lcsc_id: str) -> str:
    return PRODUCT_PAGE.format(code=lcsc_id.strip().upper())


def _first(pattern: re.Pattern[str], html: str) -> str:
    match = pattern.search(html)
    return match.group("value").strip() if match else ""


def parse_product_page(html: str) -> dict[str, str]:
    """Extract the catalogue record from a public LCSC product page."""
    return {
        "pdf_url": _first(_PDF_URL_RE, html),
        "product_code": _first(_CODE_RE, html),
        "product_model": _first(_MODEL_RE, html),
        "brand": _first(_BRAND_RE, html),
        "package": _first(_PACKAGE_RE, html),
        "stock": _first(_STOCK_RE, html),
    }


class LcscProvider:
    name = "lcsc"

    def status(self, ctx: DiscoveryContext) -> ProviderStatus:
        if ctx.offline:
            return ProviderStatus(self.name, "unavailable", "offline mode")
        return ProviderStatus(
            self.name,
            "available",
            "credential-free public product page lookup by C-number",
        )

    def candidates(self, entry: dict[str, Any], ctx: DiscoveryContext) -> list[Candidate]:
        if ctx.offline:
            return []
        code = str(entry.get("lcsc_id", "") or "").strip().upper()
        if not code:
            return [
                Candidate(
                    provider=self.name,
                    kind="metadata",
                    status="miss",
                    reason=(
                        "the credential-free LCSC lookup needs a C-number; add lcsc_id to the "
                        "manifest entry or pass a URL with `hw-intake add --url`"
                    ),
                )
            ]
        if ctx.transport is None:
            return [
                Candidate(
                    provider=self.name,
                    kind="metadata",
                    status="error",
                    reason="no transport configured",
                )
            ]
        page_url = product_page_url(code)
        try:
            status, _headers, body, final_url = ctx.transport.request(
                page_url, accept="text/html,application/xhtml+xml"
            )
        except FetchError as exc:
            return [
                Candidate(
                    provider=self.name,
                    kind="metadata",
                    status="error",
                    reason=f"LCSC page request failed ({exc.render()})",
                )
            ]
        if status >= 400:
            return [
                Candidate(
                    provider=self.name,
                    kind="metadata",
                    status="error",
                    reason=f"LCSC page returned HTTP {status} for {code} "
                    "(domestic-only parts may have no international page; pass a URL with "
                    "`hw-intake add --url`)",
                )
            ]
        html = body.decode("utf-8", errors="replace")
        record = parse_product_page(html)
        page_code = record["product_code"].upper()
        if page_code and page_code != code:
            return [
                Candidate(
                    provider=self.name,
                    kind="metadata",
                    status="error",
                    reason=f"LCSC page for {code} reports a different product code ({page_code})",
                )
            ]
        candidates: list[Candidate] = []
        if record["pdf_url"].lower().startswith(("http://", "https://")):
            candidates.append(
                Candidate(
                    provider=self.name,
                    url=record["pdf_url"],
                    kind="file",
                    reason=f"LCSC catalogue PDF link for {record['product_code'] or code}",
                )
            )
        candidates.append(
            Candidate(
                provider=self.name,
                url=final_url or page_url,
                kind="page",
                reason=f"LCSC product page for {code}",
            )
        )
        summary = ", ".join(
            part
            for part in (
                record["product_code"],
                record["product_model"],
                record["brand"],
                record["package"],
                f"stock {record['stock']}" if record["stock"] else "",
            )
            if part
        )
        candidates.append(
            Candidate(
                provider=self.name,
                kind="metadata",
                reason=f"LCSC catalogue confirms: {summary or code}",
            )
        )
        return candidates
