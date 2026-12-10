"""HTTP transport with explicit redirect handling, size caps and PDF magic checks.

Only ``http``/``https`` are followed. Redirects are resolved by hand so the full
hop chain can be recorded as evidence and cross-scheme tricks are refused. The
opener is injectable, which keeps the whole test suite offline.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

CHUNK_SIZE = 64 * 1024
DEFAULT_MAX_BYTES = 50 * 1024 * 1024
DEFAULT_TIMEOUT = 20.0
DEFAULT_RETRIES = 1
MAX_REDIRECTS = 5
PDF_MAGIC = b"%PDF-"
TRANSIENT_CODES = frozenset(
    {"timeout", "network", "http_429", "http_500", "http_502", "http_503", "http_504"}
)


class FetchError(RuntimeError):
    """A download failed with a machine-readable reason code."""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(detail or code)
        self.code = code
        self.detail = detail

    def render(self) -> str:
        return f"{self.code}: {self.detail}" if self.detail else self.code


@dataclass
class DownloadResult:
    url: str
    final_url: str
    redirects: list[str] = field(default_factory=list)
    status: int = 0
    content_type: str = ""
    size_bytes: int = 0
    sha256: str = ""
    path: Path | None = None


class ResponseLike(Protocol):
    status: int
    headers: Any

    def read(self, amount: int = -1) -> bytes: ...

    def close(self) -> None: ...

    def __enter__(self) -> "ResponseLike": ...

    def __exit__(self, *exc_info: object) -> None: ...


class OpenerLike(Protocol):
    def open(self, request: Request, timeout: float | None = None) -> ResponseLike: ...


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object):  # noqa: D102
        return None


@dataclass
class _Opened:
    response: ResponseLike
    final_url: str
    redirects: list[str]
    status: int
    content_type: str


class Transport:
    def __init__(
        self,
        *,
        opener: OpenerLike | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_bytes: int = DEFAULT_MAX_BYTES,
        retries: int = DEFAULT_RETRIES,
        user_agent: str = "hw-intake/0.1 (datasheet acquisition)",
        min_interval: float = 0.5,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._opener: OpenerLike = opener or build_opener(_NoRedirect())
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.retries = max(0, retries)
        self.user_agent = user_agent
        self.min_interval = max(0.0, min_interval)
        self._sleep = sleep
        self._clock = clock
        self._last_request: dict[str, float] = {}

    # -- public API -----------------------------------------------------------
    def download(self, url: str, dest: Path) -> DownloadResult:
        attempt = 0
        while True:
            try:
                return self._download_once(url, dest)
            except FetchError as exc:
                if exc.code in TRANSIENT_CODES and attempt < self.retries:
                    attempt += 1
                    self._sleep(self.min_interval * 2)
                    continue
                raise

    def request(
        self,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        accept: str = "application/json",
        max_bytes: int = 2_000_000,
    ) -> tuple[int, Mapping[str, str], bytes, str]:
        opened = self._open(url, extra_headers={"Accept": accept, **(headers or {})})
        with opened.response:
            header_map = dict(opened.response.headers or {})
            body = bytearray()
            while True:
                chunk = opened.response.read(CHUNK_SIZE)
                if not chunk:
                    break
                body.extend(chunk)
                if len(body) > max_bytes:
                    raise FetchError("too_large", f"{opened.final_url} response exceeds {max_bytes} bytes")
        return opened.status, header_map, bytes(body), opened.final_url

    # -- internals ------------------------------------------------------------
    def _download_once(self, url: str, dest: Path) -> DownloadResult:
        opened = self._open(url, extra_headers={"Accept": "application/pdf,application/octet-stream;q=0.9,*/*;q=0.5"})
        with opened.response:
            return self._stream(
                opened.response,
                dest=dest,
                url=url,
                final_url=opened.final_url,
                redirects=opened.redirects,
                status=opened.status,
                content_type=opened.content_type,
            )

    def _open(self, url: str, *, extra_headers: Mapping[str, str]) -> _Opened:
        current = url
        redirects: list[str] = []
        seen: set[str] = set()
        while True:
            parts = urlsplit(current)
            if parts.scheme not in ("http", "https"):
                raise FetchError("bad_url", f"refusing scheme '{parts.scheme}': {current}")
            if current in seen:
                raise FetchError("redirect_loop", " -> ".join(redirects + [current]))
            seen.add(current)
            self._throttle(parts.hostname or "")
            request = Request(current, headers={"User-Agent": self.user_agent, **dict(extra_headers)})
            try:
                response = self._opener.open(request, timeout=self.timeout)
            except HTTPError as exc:
                raise FetchError(f"http_{exc.code}", f"{current} -> HTTP {exc.code}") from None
            except (URLError, TimeoutError, OSError) as exc:
                code = "timeout" if isinstance(exc, TimeoutError) else "network"
                raise FetchError(code, f"{current} -> {exc}") from None
            status = int(getattr(response, "status", 0) or 0)
            headers = response.headers
            location = headers.get("Location") if headers is not None else None
            if status in (301, 302, 303, 307, 308) and location:
                redirects.append(current)
                if len(redirects) > MAX_REDIRECTS:
                    response.close()
                    raise FetchError("too_many_redirects", " -> ".join(redirects + [str(location)]))
                response.close()
                current = urljoin(current, str(location))
                continue
            if status >= 400:
                response.close()
                raise FetchError(f"http_{status}", f"{current} -> HTTP {status}")
            raw_type = headers.get("Content-Type", "") if headers is not None else ""
            return _Opened(
                response=response,
                final_url=current,
                redirects=redirects,
                status=status,
                content_type=raw_type.split(";")[0].strip().lower(),
            )

    def _stream(
        self,
        response: ResponseLike,
        *,
        dest: Path,
        url: str,
        final_url: str,
        redirects: list[str],
        status: int,
        content_type: str,
    ) -> DownloadResult:
        dest.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256()
        size = 0
        head = b""
        try:
            with dest.open("wb") as handle:
                while True:
                    chunk = response.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    if not head:
                        head = chunk[:1024]
                    size += len(chunk)
                    if size > self.max_bytes:
                        raise FetchError("too_large", f"{final_url} exceeds {self.max_bytes} bytes")
                    digest.update(chunk)
                    handle.write(chunk)
        except FetchError:
            dest.unlink(missing_ok=True)
            raise
        except OSError as exc:
            dest.unlink(missing_ok=True)
            raise FetchError("write_failed", f"{dest}: {exc}") from None
        if PDF_MAGIC not in head:
            dest.unlink(missing_ok=True)
            raise FetchError(
                "not_pdf",
                f"{final_url} is not a PDF (content-type {content_type or 'unknown'})",
            )
        return DownloadResult(
            url=url,
            final_url=final_url,
            redirects=redirects,
            status=status,
            content_type=content_type,
            size_bytes=size,
            sha256=digest.hexdigest(),
            path=dest,
        )

    def _throttle(self, host: str) -> None:
        if not host or self.min_interval <= 0:
            return
        now = self._clock()
        last = self._last_request.get(host)
        if last is not None:
            wait = self.min_interval - (now - last)
            if wait > 0:
                self._sleep(wait)
        self._last_request[host] = self._clock()
