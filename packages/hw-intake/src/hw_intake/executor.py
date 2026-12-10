"""Entry resolution state machine: discover -> download -> verify -> persist -> record.

Every step that needs judgement is reduced to a recorded decision: the accepted
identity levels are explicit, failed candidates keep their reason, and the manifest
is written *before* the file lands so an interrupted run leaves an honest "missing"
entry instead of an anonymous PDF that ``hw-ds batch-plan`` would treat as a new part.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import unquote, urlsplit
from urllib.request import url2pathname

from hw_intake import naming
from hw_intake.identity import PdfProbe, classify, probe_pdf
from hw_intake.manifest import ManifestDoc, entry_key
from hw_intake.models import Attempt, CandidateRecord, Identity, ReportItem
from hw_intake.pages import pdf_links
from hw_intake.providers.base import Candidate, DiscoveryContext, Provider
from hw_intake.report import now_iso
from hw_intake.storage import (
    SUPPORTED_DATASHEET_EXTS,
    archive_superseded,
    copy_to_temp,
    move_into_place,
    sha256_file,
    temp_path,
)
from hw_intake.transport import FetchError, Transport
from hw_intake.vendors import AcquisitionRules, host_matches_manufacturer, load_rules

ACCEPT_LEVELS = ("exact", "partial", "unknown")
_DESIGNATOR_LIST_RE = re.compile(r"[A-Za-z]{1,4}\d{1,3}(?:[-/&,+][A-Za-z]{1,4}\d{1,3})+")


@dataclass
class ResolverOptions:
    src_dir: Path
    doc: ManifestDoc
    accept: frozenset[str] = frozenset({"exact"})
    force: bool = False
    dry_run: bool = False
    refresh: bool = False
    offline: bool = False
    transport: Transport | None = None
    providers: tuple[Provider, ...] = ()
    extra_dirs: list[Path] = field(default_factory=list)
    env: Mapping[str, str] = field(default_factory=dict)
    rules: AcquisitionRules = field(default_factory=load_rules)


class Resolver:
    def __init__(self, options: ResolverOptions) -> None:
        self.options = options
        self.src_dir = options.src_dir
        self.doc = options.doc
        self.rules = options.rules
        self._stamp = ""
        self.tmp_dir = self.src_dir / ".intake" / "tmp"

    # -- public entry points --------------------------------------------------
    def resolve(self, entry: dict[str, Any]) -> ReportItem:
        model = _text(entry, "model")
        lcsc_id = _text(entry, "lcsc_id")
        designator = _text(entry, "designator")
        package = _text(entry, "package")
        filename = _text(entry, "filename") or naming.build_filename(designator, model, lcsc_id)
        report = ReportItem(
            designator=designator,
            model=model,
            lcsc_id=lcsc_id,
            filename=filename,
        )
        target = self.src_dir / filename
        recorded_sha = _recorded_sha(entry)

        state = self._existing_state(entry, report, target, recorded_sha, model, package)
        if state is not None:
            return state

        return self._discover(entry, report, filename, model, package)

    def adopt(self) -> list[ReportItem]:
        known = self.doc.filenames()
        results: list[ReportItem] = []
        if not self.src_dir.exists():
            return results
        for path in sorted(self.src_dir.iterdir(), key=lambda item: item.name.casefold()):
            if not path.is_file():
                continue
            if path.name.casefold() == "datasheets_manifest.json":
                continue
            if path.suffix.lower() not in SUPPORTED_DATASHEET_EXTS:
                continue
            if path.name.casefold() in known:
                continue
            entry = self._adopt_entry(path)
            results.append(self._adopt_file(entry, path))
        return results

    def ingest_file(self, entry: dict[str, Any], source: Path) -> ReportItem:
        designator = _text(entry, "designator")
        model = _text(entry, "model")
        lcsc_id = _text(entry, "lcsc_id")
        package = _text(entry, "package")
        filename = naming.build_filename(designator, model, lcsc_id, extension=source.suffix.lower() or ".pdf")
        report = ReportItem(
            designator=designator,
            model=model,
            lcsc_id=lcsc_id,
            filename=filename,
        )
        try:
            temp = copy_to_temp(source, self.tmp_dir)
        except OSError as exc:
            return self._fail(entry, report, f"write_failed: cannot copy {source}: {exc}")
        candidate = Candidate(provider="user-file", url=source.resolve().as_uri(), kind="file")
        return self._ingest_temp(entry, report, filename, model, package, temp, candidate)

    def ingest_url(self, entry: dict[str, Any], url: str) -> ReportItem:
        designator = _text(entry, "designator")
        model = _text(entry, "model")
        lcsc_id = _text(entry, "lcsc_id")
        package = _text(entry, "package")
        filename = naming.build_filename(designator, model, lcsc_id)
        report = ReportItem(
            designator=designator,
            model=model,
            lcsc_id=lcsc_id,
            filename=filename,
        )
        if self.options.transport is None:
            return self._fail(entry, report, "provider_unavailable: no transport configured")
        temp = temp_path(self.tmp_dir)
        try:
            result = self.options.transport.download(url, temp)
        except FetchError as exc:
            report.candidates.append(
                CandidateRecord(
                    provider="user-url",
                    url=url,
                    kind="file",
                    status="error",
                    reason=exc.render(),
                )
            )
            return self._fail(entry, report, f"{exc.code}: {exc.detail or url}")
        candidate = Candidate(
            provider="user-url",
            url=result.final_url,
            kind="file",
            reason=f"downloaded {result.size_bytes} bytes",
            http_status=result.status,
        )
        source = self._source_record(
            provider="user-url",
            url=result.final_url,
            sha256=result.sha256,
            size_bytes=result.size_bytes,
            content_type=result.content_type,
            probe=None,
            identity=None,
            entry=entry,
        )
        return self._ingest_temp(
            entry, report, filename, model, package, temp, candidate, preset_source=source
        )

    # -- existing file handling ----------------------------------------------
    def _existing_state(
        self,
        entry: dict[str, Any],
        report: ReportItem,
        target: Path,
        recorded_sha: str,
        model: str,
        package: str,
    ) -> ReportItem | None:
        if self.options.refresh or not target.exists():
            return None
        actual_sha = sha256_file(target)
        if recorded_sha and recorded_sha == actual_sha:
            report.decision = "cached"
            report.sha256 = actual_sha
            report.identity = _identity_from_entry(entry)
            if _text(entry, "filename") != report.filename or entry.get("ok") is not True:
                entry.update({"filename": report.filename, "ok": True, "error": ""})
                if not self.options.dry_run:
                    self.doc.save()
            return report
        if recorded_sha and recorded_sha != actual_sha:
            if not (self.options.force or self.options.refresh):
                report.decision = "conflict"
                report.error = (
                    "conflict_existing_file: recorded sha256 differs from the file on disk "
                    f"({recorded_sha[:12]} != {actual_sha[:12]}); pass --force to replace it"
                )
                self._mark_failure(entry, report.filename, report.error, None)
                return report
            # --force / --refresh: fall through to discovery so the file is replaced.
            return None
        probe = probe_for(target)
        identity = classify(probe, model, package)
        report.identity = identity
        report.sha256 = actual_sha
        if identity.match in self.options.accept:
            if not self.options.dry_run:
                source = self._source_record(
                    provider="existing-file",
                    url=target.resolve().as_uri(),
                    sha256=actual_sha,
                    size_bytes=target.stat().st_size,
                    content_type="application/pdf" if target.suffix.lower() == ".pdf" else "",
                    probe=probe,
                    identity=identity,
                    entry=entry,
                )
                report.decision = "resolved"
                self._write_entry(entry, report.filename, source, identity, attempts=[])
                self.doc.save()
            else:
                report.decision = "planned"
            return report
        report.decision = "needs_human"
        report.error = f"identity_{identity.match}: {'; '.join(identity.evidence) or 'no evidence'}"
        self._mark_failure(entry, report.filename, report.error, None)
        return report

    # -- discovery ------------------------------------------------------------
    def _discover(
        self,
        entry: dict[str, Any],
        report: ReportItem,
        filename: str,
        model: str,
        package: str,
    ) -> ReportItem:
        ctx = DiscoveryContext(
            src_dir=self.src_dir,
            extra_dirs=list(self.options.extra_dirs),
            offline=self.options.offline,
            transport=self.options.transport,
            env=self.options.env,
        )
        attempts: list[Attempt] = []
        saw_file_candidate = False
        last_error = ""
        for provider in self.options.providers:
            state = provider.status(ctx)
            attempts.append(Attempt(provider=provider.name, status=state.status, detail=state.reason))
            if state.status != "available":
                continue
            try:
                candidates = provider.candidates(entry, ctx)
            except Exception as exc:  # pragma: no cover - provider bug guard
                attempts.append(Attempt(provider=provider.name, status="error", detail=str(exc)))
                continue
            for candidate in candidates:
                report.candidates.append(CandidateRecord(**candidate.as_record()))
                if candidate.status == "error":
                    attempts.append(
                        Attempt(provider=provider.name, status="error", detail=candidate.reason)
                    )
            for candidate in candidates:
                if candidate.status != "candidate" or candidate.kind not in ("file", "page"):
                    continue
                saw_file_candidate = True
                in_place = self._in_place_path(candidate.url)
                if in_place is not None:
                    resolved = self._resolve_in_place(
                        entry, report, candidate, in_place, model, package, attempts
                    )
                    if resolved is not None:
                        return resolved
                    continue
                for download in self._candidate_files(candidate, report, attempts):
                    record_candidate, temp, provider_name, resolved_url, size_bytes, content_type, sha = download
                    probe = probe_for(temp)
                    identity = classify(probe, model, package)
                    _attach_identity(report, record_candidate, identity)
                    report.identity = identity
                    if identity.match not in self.options.accept:
                        temp.unlink(missing_ok=True)
                        last_error = (
                            f"identity_{identity.match}: {'; '.join(identity.evidence) or 'no evidence'}"
                        )
                        _set_candidate_status(report, record_candidate, "rejected", last_error)
                        continue
                    source = self._source_record(
                        provider=provider_name,
                        url=resolved_url,
                        sha256=sha,
                        size_bytes=size_bytes,
                        content_type=content_type,
                        probe=probe,
                        identity=identity,
                        entry=entry,
                    )
                    if self.options.dry_run:
                        temp.unlink(missing_ok=True)
                        report.decision = "planned"
                        report.sha256 = sha
                        report.error = ""
                        return report
                    if not self._write_entry_and_file(
                        entry, report, filename, temp, source, identity, attempts
                    ):
                        report.attempts = attempts
                        return report
                    report.decision = "resolved"
                    report.sha256 = sha
                    report.attempts = attempts
                    return report
        if self.options.dry_run and saw_file_candidate:
            report.decision = "planned"
            return report
        error_attempts = [attempt for attempt in attempts if attempt.status == "error"]
        available_attempts = [attempt for attempt in attempts if attempt.status == "available"]
        if not last_error and error_attempts:
            # Keep the concrete transport failure (http_404, timeout, ...) instead of
            # collapsing every failed download into a generic "not found".
            last_error = error_attempts[-1].detail or error_attempts[-1].provider
        if not last_error:
            if not available_attempts:
                last_error = (
                    "provider_unavailable: no provider is available in this environment "
                    "(see attempts for each reason)"
                )
            elif not saw_file_candidate:
                last_error = "not_found: no provider produced a downloadable candidate"
            else:
                last_error = "not_found: no candidate matched the requested identity"
        report.decision = "needs_human"
        report.error = last_error
        report.attempts = attempts
        self._mark_failure(entry, filename, report.error, attempts)
        return report

    def _resolve_in_place(
        self,
        entry: dict[str, Any],
        report: ReportItem,
        candidate: Candidate,
        path: Path,
        model: str,
        package: str,
        attempts: list[Attempt],
    ) -> ReportItem | None:
        """Adopt a matching file that already sits directly in ``src_dir`` (no copy)."""
        probe = probe_for(path)
        identity = classify(probe, model, package)
        _attach_identity(report, candidate, identity)
        report.identity = identity
        sha = sha256_file(path)
        report.filename = path.name
        report.sha256 = sha
        if identity.match not in self.options.accept:
            _set_candidate_status(
                report, candidate, "rejected", f"identity_{identity.match}: {'; '.join(identity.evidence)}"
            )
            return None
        source = self._source_record(
            provider=candidate.provider,
            url=path.resolve().as_uri(),
            sha256=sha,
            size_bytes=path.stat().st_size,
            content_type=_content_type(path),
            probe=probe,
            identity=identity,
            entry=entry,
        )
        if self.options.dry_run:
            report.decision = "planned"
            return report
        self._write_entry(entry, path.name, source, identity, attempts)
        self.doc.save()
        report.decision = "resolved"
        report.error = ""
        return report

    def _in_place_path(self, url: str) -> Path | None:
        parts = urlsplit(url)
        if parts.scheme != "file":
            return None
        path = Path(url2pathname(unquote(parts.path)))
        try:
            if path.resolve().parent != self.src_dir.resolve():
                return None
            if not path.is_file():
                return None
        except OSError:
            return None
        return path

    def _candidate_files(
        self,
        candidate: Candidate,
        report: ReportItem,
        attempts: list[Attempt],
    ) -> list[tuple[Candidate, Path, str, str, int, str, str]]:
        """Turn a candidate into downloaded temp files (page candidates yield links)."""
        if candidate.kind == "page":
            if self.options.transport is None:
                _set_candidate_status(report, candidate, "miss", "no transport configured")
                return []
            try:
                _status, _headers, body, final_url = self.options.transport.request(
                    candidate.url, accept="text/html,application/xhtml+xml"
                )
            except FetchError as exc:
                _set_candidate_status(report, candidate, "error", exc.render())
                attempts.append(Attempt(provider=candidate.provider, status="error", detail=exc.render()))
                return []
            links = pdf_links(body.decode("utf-8", errors="replace"), final_url)
            if not links:
                _set_candidate_status(report, candidate, "miss", "no PDF link found on the page")
                return []
            results: list[tuple[Candidate, Path, str, str, int, str, str]] = []
            for link in links:
                record = Candidate(
                    provider=f"{candidate.provider}:page",
                    url=link,
                    kind="file",
                    reason=f"PDF link found on {candidate.url}",
                )
                report.candidates.append(CandidateRecord(**record.as_record()))
                fetched = self._fetch_source(link)
                if isinstance(fetched, FetchError):
                    _set_candidate_status(report, record, "error", fetched.render())
                    attempts.append(
                        Attempt(provider=record.provider, status="error", detail=fetched.render())
                    )
                    continue
                temp, resolved_url, size_bytes, content_type, sha = fetched
                results.append(
                    (record, temp, record.provider, resolved_url, size_bytes, content_type, sha)
                )
            return results
        fetched = self._fetch_source(candidate.url)
        if isinstance(fetched, FetchError):
            _set_candidate_status(report, candidate, "error", fetched.render())
            attempts.append(Attempt(provider=candidate.provider, status="error", detail=fetched.render()))
            return []
        temp, resolved_url, size_bytes, content_type, sha = fetched
        return [(candidate, temp, candidate.provider, resolved_url, size_bytes, content_type, sha)]

    def _fetch_source(self, url: str) -> tuple[Path, str, int, str, str] | FetchError:
        parts = urlsplit(url)
        if parts.scheme == "file":
            local = Path(url2pathname(unquote(parts.path)))
            try:
                temp = copy_to_temp(local, self.tmp_dir)
            except OSError as exc:
                return FetchError("write_failed", f"cannot copy {local}: {exc}")
            return temp, local.resolve().as_uri(), local.stat().st_size, "", sha256_file(temp)
        if parts.scheme not in ("http", "https"):
            return FetchError("bad_url", f"unsupported scheme in {url}")
        if self.options.transport is None:
            return FetchError("provider_unavailable", "no transport configured")
        temp = temp_path(self.tmp_dir)
        try:
            result = self.options.transport.download(url, temp)
        except FetchError as exc:
            return exc
        return (
            temp,
            result.final_url,
            result.size_bytes,
            result.content_type,
            result.sha256,
        )

    # -- ingest helper for add -------------------------------------------------
    def _ingest_temp(
        self,
        entry: dict[str, Any],
        report: ReportItem,
        filename: str,
        model: str,
        package: str,
        temp: Path,
        candidate: Candidate,
        *,
        preset_source: dict[str, Any] | None = None,
    ) -> ReportItem:
        report.candidates.append(CandidateRecord(**candidate.as_record()))
        probe = probe_for(temp)
        identity = classify(probe, model, package)
        report.identity = identity
        _attach_identity(report, candidate, identity)
        if identity.match not in self.options.accept:
            temp.unlink(missing_ok=True)
            report.decision = "needs_human"
            report.error = f"identity_{identity.match}: {'; '.join(identity.evidence) or 'no evidence'}"
            _set_candidate_status(report, candidate, "rejected", report.error)
            self._mark_failure(entry, filename, report.error, None)
            return report
        sha = sha256_file(temp)
        source = preset_source or self._source_record(
            provider=candidate.provider,
            url=candidate.url,
            sha256=sha,
            size_bytes=temp.stat().st_size,
            content_type="application/pdf" if temp.suffix.lower() == ".pdf" else "",
            probe=probe,
            identity=identity,
            entry=entry,
        )
        source["sha256"] = sha
        source["doc_rev"] = identity.doc_rev
        source["page_count"] = probe.page_count
        if self.options.dry_run:
            temp.unlink(missing_ok=True)
            report.decision = "planned"
            report.sha256 = sha
            return report
        if self._write_entry_and_file(entry, report, filename, temp, source, identity, []):
            report.decision = "resolved"
            report.sha256 = sha
            report.error = ""
        return report

    # -- persistence ----------------------------------------------------------
    def _write_entry_and_file(
        self,
        entry: dict[str, Any],
        report: ReportItem,
        filename: str,
        temp: Path,
        source: dict[str, Any],
        identity: Identity,
        attempts: list[Attempt],
    ) -> bool:
        target = self.src_dir / filename
        if target.exists():
            existing_sha = sha256_file(target)
            if existing_sha != source["sha256"]:
                if not self.options.force:
                    report.decision = "conflict"
                    report.error = (
                        "conflict_existing_file: target exists with a different sha256; "
                        "pass --force to replace it"
                    )
                    temp.unlink(missing_ok=True)
                    self._mark_failure(entry, filename, report.error, attempts)
                    return False
                archived = archive_superseded(target, self.src_dir / "_superseded", stamp=self._archive_stamp())
                report.candidates.append(
                    CandidateRecord(
                        provider=source.get("provider", ""),
                        url=archived.resolve().as_uri(),
                        kind="metadata",
                        status="archived",
                        reason="previous file archived under _superseded/",
                    )
                )
        entry.update(
            {
                "designator": _text(entry, "designator"),
                "model": _text(entry, "model"),
                "filename": filename,
                "ok": False,
                "error": "pending: file written, manifest confirmation pending",
            }
        )
        self.doc.save()
        move_into_place(temp, target)
        self._write_entry(entry, filename, source, identity, attempts)
        self.doc.save()
        return True

    def _write_entry(
        self,
        entry: dict[str, Any],
        filename: str,
        source: dict[str, Any],
        identity: Identity,
        attempts: list[Attempt],
    ) -> None:
        entry.update(
            {
                "filename": filename,
                "ok": True,
                "error": "",
                "source": source,
                "identity": identity.model_dump(mode="json"),
                "attempts": [attempt.model_dump(mode="json") for attempt in attempts],
            }
        )

    def _mark_failure(
        self,
        entry: dict[str, Any],
        filename: str,
        error: str,
        attempts: list[Attempt] | None,
    ) -> None:
        entry.update({"filename": filename, "ok": False, "error": error})
        if attempts is not None:
            entry["attempts"] = [attempt.model_dump(mode="json") for attempt in attempts]
        if not self.options.dry_run:
            self.doc.save()

    def _fail(self, entry: dict[str, Any], report: ReportItem, error: str) -> ReportItem:
        report.decision = "failed"
        report.error = error
        self._mark_failure(entry, report.filename, error, None)
        return report

    def _adopt_entry(self, path: Path) -> dict[str, Any]:
        parsed = parse_filename(path.stem)
        if parsed["model"] and not any(char.isdigit() for char in parsed["model"]):
            # A filename like "mystery_board" is not an order code; keep identity unknown.
            parsed["model"] = ""
        existing = self.doc.find(entry_key(parsed))
        if existing is not None:
            return existing
        entry = {
            "designator": parsed.get("designator", ""),
            "model": parsed.get("model", ""),
            "lcsc_id": parsed.get("lcsc_id", ""),
            "manufacturer": "",
            "role": "",
            "filename": path.name,
            "ok": True,
        }
        self.doc.items.append(entry)
        return entry

    def _adopt_file(self, entry: dict[str, Any], path: Path) -> ReportItem:
        model = _text(entry, "model")
        package = _text(entry, "package")
        report = ReportItem(
            designator=_text(entry, "designator"),
            model=model,
            lcsc_id=_text(entry, "lcsc_id"),
            filename=path.name,
        )
        probe = probe_for(path) if path.suffix.lower() == ".pdf" else PdfProbe(path=path, error="non-PDF source")
        identity = classify(probe, model, package)
        report.identity = identity
        report.sha256 = sha256_file(path)
        if identity.match not in self.options.accept:
            report.decision = "needs_human"
            report.error = f"identity_{identity.match}: {'; '.join(identity.evidence) or 'no evidence'}"
            self._mark_failure(entry, path.name, report.error, None)
            return report
        source = self._source_record(
            provider="adopted",
            url=path.resolve().as_uri(),
            sha256=report.sha256,
            size_bytes=path.stat().st_size,
            content_type="application/pdf" if path.suffix.lower() == ".pdf" else "",
            probe=probe,
            identity=identity,
            entry=entry,
        )
        if self.options.dry_run:
            report.decision = "planned"
            return report
        self._write_entry(entry, path.name, source, identity, attempts=[])
        self.doc.save()
        report.decision = "resolved"
        return report

    def _source_record(
        self,
        *,
        provider: str,
        url: str,
        sha256: str,
        size_bytes: int,
        content_type: str,
        probe: PdfProbe | None,
        identity: Identity | None,
        entry: dict[str, Any],
    ) -> dict[str, Any]:
        manufacturer = _text(entry, "manufacturer")
        return {
            "provider": provider,
            "url": url,
            "retrieved_at": now_iso(),
            "sha256": sha256,
            "size_bytes": size_bytes,
            "content_type": content_type,
            "doc_rev": identity.doc_rev if identity else "",
            "page_count": probe.page_count if probe else None,
            "is_manufacturer_host": host_matches_manufacturer(url, manufacturer, self.rules),
        }

    def _archive_stamp(self) -> str:
        if not self._stamp:
            self._stamp = now_iso().replace(":", "").replace("-", "").replace("T", "-").rstrip("Z")
        return self._stamp


# -- module helpers -----------------------------------------------------------
def _text(entry: dict[str, Any], key: str) -> str:
    return str(entry.get(key, "") or "").strip()


def _recorded_sha(entry: dict[str, Any]) -> str:
    source = entry.get("source")
    if isinstance(source, dict):
        sha = str(source.get("sha256", "") or "").strip()
        if sha:
            return sha
    return str(entry.get("sha256", "") or "").strip()


def _identity_from_entry(entry: dict[str, Any]) -> Identity | None:
    raw = entry.get("identity")
    if isinstance(raw, dict):
        try:
            return Identity.model_validate(raw)
        except Exception:
            return None
    return None


def probe_for(path: Path) -> PdfProbe:
    if path.suffix.lower() != ".pdf":
        return PdfProbe(path=path, error="non-PDF source; identity not verified")
    return probe_pdf(path)


def _content_type(path: Path) -> str:
    return "application/pdf" if path.suffix.lower() == ".pdf" else ""


def parse_filename(stem: str) -> dict[str, str]:
    tokens = [token for token in stem.split("_") if token]
    designator = ""
    if len(tokens) > 1:
        head = tokens[0]
        if naming.DESIGNATOR_TOKEN.fullmatch(head):
            designator = tokens.pop(0)
        elif _DESIGNATOR_LIST_RE.fullmatch(head):
            # "Q1-Q2", "D3/D4": keep the first designator, drop the list token.
            designator = naming.first_designator(head)
            tokens.pop(0)
    lcsc_id = ""
    if tokens and naming.normalize_lcsc_id(tokens[-1]):
        lcsc_id = naming.normalize_lcsc_id(tokens.pop())
    model = "_".join(tokens) or stem
    return {"designator": designator, "model": model, "lcsc_id": lcsc_id}


def _attach_identity(report: ReportItem, candidate: Candidate, identity: Identity) -> None:
    for record in reversed(report.candidates):
        if record.provider == candidate.provider and record.url == candidate.url:
            record.identity = identity
            return


def _set_candidate_status(report: ReportItem, candidate: Candidate, status: str, reason: str) -> None:
    for record in reversed(report.candidates):
        if record.provider == candidate.provider and record.url == candidate.url:
            record.status = status
            record.reason = reason
            return
