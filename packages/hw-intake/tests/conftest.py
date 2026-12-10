"""Shared fixtures: synthetic datasheet PDFs and an offline HTTP opener."""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Mapping
from urllib.error import HTTPError

import pymupdf
import pytest


def make_pdf(
    path: Path,
    *,
    title: str = "Everest Semiconductor ES7210 Datasheet",
    package: str = "QFN-32 Package",
    revision: str = "Rev 1.2",
    pages: int = 2,
    body_text: bool = True,
    extra: str = "",
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open()
    for _ in range(pages):
        page = document.new_page(width=595, height=842)
        if body_text:
            page.insert_text((50, 80), title, fontsize=14)
            page.insert_text((50, 120), package, fontsize=11)
            page.insert_text((50, 150), revision, fontsize=11)
            if extra:
                page.insert_text((50, 180), extra, fontsize=11)
    document.save(str(path))
    document.close()
    return path


class FakeResponse:
    def __init__(self, status: int, body: bytes, headers: Mapping[str, str] | None = None) -> None:
        self.status = status
        self._body = body
        self.headers = dict(headers or {})
        self._offset = 0

    def read(self, amount: int = -1) -> bytes:
        if amount is None or amount < 0:
            amount = len(self._body) - self._offset
        chunk = self._body[self._offset : self._offset + amount]
        self._offset += len(chunk)
        return chunk

    def close(self) -> None:
        pass

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


Handler = FakeResponse | Callable[[object], FakeResponse]


class FakeOpener:
    def __init__(self, routes: Mapping[str, Handler]) -> None:
        self.routes = dict(routes)
        self.requested: list[str] = []

    def open(self, request, timeout=None):  # noqa: ANN001, ANN201
        url = request.full_url
        self.requested.append(url)
        handler = self.routes.get(url)
        if handler is None:
            raise HTTPError(url, 404, "not found", None, None)
        return handler(request) if callable(handler) else handler


@pytest.fixture
def make_datasheet_pdf() -> Callable[..., Path]:
    return make_pdf
