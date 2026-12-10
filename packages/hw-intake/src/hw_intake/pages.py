"""Tiny HTML helper: collect absolute PDF links from a product page."""

from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

MAX_LINKS = 5


class _AnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "a":
            return
        for key, value in attrs:
            if key.lower() == "href" and value:
                self.hrefs.append(value)


def pdf_links(html: str, base_url: str, *, limit: int = MAX_LINKS) -> list[str]:
    parser = _AnchorParser()
    try:
        parser.feed(html or "")
    except Exception:
        return []
    found: list[str] = []
    for href in parser.hrefs:
        absolute = urljoin(base_url, href.strip())
        parts = urlsplit(absolute)
        if parts.scheme not in ("http", "https"):
            continue
        if not parts.path.lower().endswith(".pdf"):
            continue
        if absolute not in found:
            found.append(absolute)
        if len(found) >= limit:
            break
    return found
