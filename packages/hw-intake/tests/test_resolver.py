"""Resolver state machine: resolution, conflicts, dry-run, crash safety and adopt."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from conftest import make_pdf
from hw_intake import executor
from hw_intake.executor import Resolver, ResolverOptions, parse_filename
from hw_intake.manifest import ManifestDoc, load_manifest, manifest_path
from hw_intake.providers.base import Candidate, DiscoveryContext, ProviderStatus
from hw_intake.transport import FetchError


class StubProvider:
    name = "stub"

    def __init__(self, candidates: list[Candidate] | None = None, *, status: str = "available") -> None:
        self._candidates = list(candidates or [])
        self._status = status
        self.calls = 0

    def status(self, ctx: DiscoveryContext) -> ProviderStatus:
        if ctx.offline and self._status == "network":
            return ProviderStatus(self.name, "unavailable", "offline mode")
        return ProviderStatus(self.name, "available", "stub provider")

    def candidates(self, entry: dict, ctx: DiscoveryContext) -> list[Candidate]:
        self.calls += 1
        return list(self._candidates)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_manifest(src_dir: Path, items: list[dict]) -> Path:
    path = manifest_path(src_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": "2", "items": items}, indent=2), encoding="utf-8")
    return path


def make_resolver(
    src_dir: Path,
    *,
    providers: tuple = (),
    accept: tuple[str, ...] = ("exact",),
    force: bool = False,
    dry_run: bool = False,
    refresh: bool = False,
    offline: bool = False,
    transport=None,
) -> tuple[Resolver, ManifestDoc]:
    doc = load_manifest(manifest_path(src_dir))
    resolver = Resolver(
        ResolverOptions(
            src_dir=src_dir,
            doc=doc,
            accept=frozenset(accept),
            force=force,
            dry_run=dry_run,
            refresh=refresh,
            offline=offline,
            transport=transport,
            providers=providers,
            extra_dirs=[],
            env={},
        )
    )
    return resolver, doc


def entry(model: str = "ES7210", *, designator: str = "U9", package: str = "QFN-32", lcsc_id: str = "C365743") -> dict:
    return {
        "designator": designator,
        "model": model,
        "package": package,
        "lcsc_id": lcsc_id,
        "manufacturer": "Everest Semiconductor",
    }


def stored_items(src_dir: Path) -> list[dict]:
    return json.loads(manifest_path(src_dir).read_text(encoding="utf-8"))["items"]


def test_resolve_persists_file_and_provenance(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    source = make_pdf(tmp_path / "download.pdf")
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    resolver, doc = make_resolver(src_dir, providers=(StubProvider([Candidate("stub", source.as_uri())]),))
    item = resolver.resolve(doc.items[0])

    assert item.decision == "resolved"
    target = src_dir / "U9_ES7210_C365743.pdf"
    assert target.exists()
    stored = stored_items(src_dir)[0]
    assert stored["ok"] is True
    assert stored["filename"] == target.name
    assert stored["source"]["sha256"] == sha256(target)
    assert stored["source"]["provider"] == "stub"
    assert stored["source"]["retrieved_at"].endswith("Z")
    assert stored["identity"]["match"] == "exact"


def test_second_run_is_zero_write(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    source = make_pdf(tmp_path / "download.pdf")
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    provider = StubProvider([Candidate("stub", source.as_uri())])
    resolver, doc = make_resolver(src_dir, providers=(provider,))
    resolver.resolve(doc.items[0])
    before = manifest_path(src_dir).read_bytes()

    resolver2, doc2 = make_resolver(src_dir, providers=(provider,))
    item = resolver2.resolve(doc2.items[0])

    assert item.decision == "cached"
    assert provider.calls == 1, "a satisfied entry must not query providers again"
    assert manifest_path(src_dir).read_bytes() == before


def test_identity_mismatch_keeps_file_out(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    wrong = make_pdf(tmp_path / "wrong.pdf", title="Texas Instruments TPS5430 Datasheet", package="SOIC-8")
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    resolver, doc = make_resolver(src_dir, providers=(StubProvider([Candidate("stub", wrong.as_uri())]),))
    item = resolver.resolve(doc.items[0])

    assert item.decision == "needs_human"
    assert item.error.startswith("identity_")
    assert not (src_dir / "U9_ES7210_C365743.pdf").exists()
    assert not (src_dir / "_rejected").exists()
    stored = stored_items(src_dir)[0]
    assert stored["ok"] is False
    assert stored["error"].startswith("identity_")
    assert "rejected" in [candidate.status for candidate in item.candidates]


def test_existing_file_with_changed_sha_is_a_conflict_then_force_replaces(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    source = make_pdf(tmp_path / "download.pdf")
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    resolver, doc = make_resolver(src_dir, providers=(StubProvider([Candidate("stub", source.as_uri())]),))
    resolver.resolve(doc.items[0])
    target = src_dir / "U9_ES7210_C365743.pdf"
    target.write_bytes(make_pdf(tmp_path / "other.pdf", pages=3).read_bytes())

    resolver2, doc2 = make_resolver(src_dir)
    item = resolver2.resolve(doc2.items[0])
    assert item.decision == "conflict"
    assert "conflict_existing_file" in item.error

    resolver3, doc3 = make_resolver(
        src_dir, force=True, providers=(StubProvider([Candidate("stub", source.as_uri())]),)
    )
    item3 = resolver3.resolve(doc3.items[0])
    assert item3.decision == "resolved"
    assert any((src_dir / "_superseded").iterdir())


def test_conflict_on_persist_requires_force(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    download = make_pdf(tmp_path / "download.pdf")
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    target = src_dir / "U9_ES7210_C365743.pdf"
    target.write_bytes(make_pdf(tmp_path / "existing.pdf", pages=3).read_bytes())
    resolver, doc = make_resolver(
        src_dir, refresh=True, providers=(StubProvider([Candidate("stub", download.as_uri())]),)
    )
    item = resolver.resolve(doc.items[0])
    assert item.decision == "conflict"
    assert "conflict_existing_file" in item.error


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    source = make_pdf(tmp_path / "download.pdf")
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    before = manifest_path(src_dir).read_bytes()
    resolver, doc = make_resolver(
        src_dir, dry_run=True, providers=(StubProvider([Candidate("stub", source.as_uri())]),)
    )
    item = resolver.resolve(doc.items[0])
    assert item.decision == "planned"
    assert not (src_dir / "U9_ES7210_C365743.pdf").exists()
    assert manifest_path(src_dir).read_bytes() == before


def test_crash_between_manifest_and_file_keeps_honest_entry(tmp_path: Path, monkeypatch) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    source = make_pdf(tmp_path / "download.pdf")
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    resolver, doc = make_resolver(src_dir, providers=(StubProvider([Candidate("stub", source.as_uri())]),))

    def explode(source_path, target_path):  # noqa: ANN001
        raise RuntimeError("disk full")

    monkeypatch.setattr(executor, "move_into_place", explode)
    with pytest.raises(RuntimeError):
        resolver.resolve(doc.items[0])

    stored = stored_items(src_dir)[0]
    assert stored["ok"] is False
    assert stored["error"].startswith("pending")
    assert stored["filename"] == "U9_ES7210_C365743.pdf"
    assert not (src_dir / "U9_ES7210_C365743.pdf").exists()


def test_provider_order_continues_after_rejection(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    wrong = make_pdf(tmp_path / "wrong.pdf", title="Texas Instruments TPS5430 Datasheet", package="SOIC-8")
    right = make_pdf(tmp_path / "right.pdf")
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    first = StubProvider([Candidate("first", wrong.as_uri())], status="network")
    second = StubProvider([Candidate("second", right.as_uri())], status="network")
    resolver, doc = make_resolver(src_dir, providers=(first, second))
    item = resolver.resolve(doc.items[0])
    assert item.decision == "resolved"
    assert stored_items(src_dir)[0]["source"]["provider"] == "second"
    assert first.calls == 1 and second.calls == 1


def test_offline_marks_network_provider_unavailable(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    network = StubProvider([Candidate("net", "https://example.test/a.pdf")], status="network")
    resolver, doc = make_resolver(src_dir, offline=True, providers=(network,))
    item = resolver.resolve(doc.items[0])
    assert item.decision == "needs_human"
    assert item.error.startswith("provider_unavailable")
    assert network.calls == 0
    assert any(attempt.status == "unavailable" for attempt in item.attempts)


def test_repo_file_is_adopted_in_place_without_copy(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    make_pdf(src_dir / "ES7210_eval_board.pdf")
    write_manifest(src_dir, [{**entry(), "filename": ""}])
    provider = StubProvider(
        [Candidate("repo", (src_dir / "ES7210_eval_board.pdf").resolve().as_uri())]
    )
    resolver, doc = make_resolver(src_dir, providers=(provider,))
    item = resolver.resolve(doc.items[0])
    assert item.decision == "resolved"
    assert item.filename == "ES7210_eval_board.pdf"
    assert sorted(path.name for path in src_dir.iterdir()) == [
        "ES7210_eval_board.pdf",
        "datasheets_manifest.json",
    ]
    assert stored_items(src_dir)[0]["source"]["provider"] == "repo"


def test_ingest_file_records_user_supplied_source(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    supplied = make_pdf(tmp_path / "user.pdf")
    resolver, doc = make_resolver(src_dir)
    document_entry = {"designator": "U9", "model": "ES7210", "package": "QFN-32", "lcsc_id": "C365743"}
    doc.items.append(document_entry)
    item = resolver.ingest_file(document_entry, supplied)
    assert item.decision == "resolved"
    target = src_dir / "U9_ES7210_C365743.pdf"
    assert target.exists()
    assert stored_items(src_dir)[0]["source"]["provider"] == "user-file"
    assert stored_items(src_dir)[0]["source"]["url"].startswith("file:///")


def test_ingest_url_without_transport_fails_cleanly(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    resolver, doc = make_resolver(src_dir)
    document_entry = {"designator": "U9", "model": "ES7210"}
    doc.items.append(document_entry)
    item = resolver.ingest_url(document_entry, "https://example.test/a.pdf")
    assert item.decision == "failed"
    assert "provider_unavailable" in item.error


def test_ingest_url_download_failure_is_recorded(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()

    class FailingTransport:
        def download(self, url, dest):  # noqa: ANN001
            raise FetchError("http_404", "not found")

    resolver, doc = make_resolver(src_dir, transport=FailingTransport())
    document_entry = {"designator": "U9", "model": "ES7210"}
    doc.items.append(document_entry)
    item = resolver.ingest_url(document_entry, "https://example.test/a.pdf")
    assert item.decision == "failed"
    assert item.error.startswith("http_404")


def test_adopt_registers_dropped_file(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    make_pdf(src_dir / "U9_ES7210_C365743.pdf")
    resolver, _doc = make_resolver(src_dir)
    items = resolver.adopt()
    assert len(items) == 1
    assert items[0].decision == "resolved"
    stored = stored_items(src_dir)[0]
    assert stored["designator"] == "U9"
    assert stored["model"] == "ES7210"
    assert stored["lcsc_id"] == "C365743"
    assert stored["source"]["provider"] == "adopted"


def test_adopt_rejects_unverifiable_identity_unless_accepted(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    make_pdf(src_dir / "mystery_board.pdf")
    resolver, _doc = make_resolver(src_dir)
    items = resolver.adopt()
    assert items[0].decision == "needs_human"
    assert items[0].error.startswith("identity_")

    manifest_path(src_dir).unlink()
    resolver2, _doc2 = make_resolver(src_dir, accept=("unknown",))
    items2 = resolver2.adopt()
    assert items2[0].decision == "resolved"


def test_parse_filename_round_trip() -> None:
    assert parse_filename("U9_ES7210_C365743") == {
        "designator": "U9",
        "model": "ES7210",
        "lcsc_id": "C365743",
    }
    assert parse_filename("TPS5430DDA_C1234") == {
        "designator": "",
        "model": "TPS5430DDA",
        "lcsc_id": "C1234",
    }
    assert parse_filename("ES7210") == {"designator": "", "model": "ES7210", "lcsc_id": ""}
    assert parse_filename("Q1-Q2_NPN_C300") == {"designator": "Q1", "model": "NPN", "lcsc_id": "C300"}


def test_download_failure_keeps_concrete_error(tmp_path: Path) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    write_manifest(src_dir, [{**entry(), "filename": ""}])

    class MissingTransport:
        def download(self, url, dest):  # noqa: ANN001
            raise FetchError("http_404", f"{url} -> HTTP 404")

        def request(self, *args, **kwargs):  # noqa: ANN002, ANN003
            raise FetchError("http_404", "not found")

    provider = StubProvider([Candidate("stub", "https://example.test/missing.pdf")])
    resolver, doc = make_resolver(src_dir, providers=(provider,), transport=MissingTransport())
    item = resolver.resolve(doc.items[0])
    assert item.decision == "needs_human"
    assert item.error.startswith("http_404")
