"""Command line entry point for ``hw-intake`` (Phase 0 datasheet acquisition)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Sequence

from hw_intake import CONTRACT_VERSION, __version__
from hw_intake.executor import ACCEPT_LEVELS, Resolver, ResolverOptions
from hw_intake.manifest import (
    ManifestDoc,
    ManifestError,
    entry_key,
    iter_entries,
    load_manifest,
    manifest_path,
)
from hw_intake.models import manifest_schema, report_schema
from hw_intake.providers import build_providers
from hw_intake.providers.base import DiscoveryContext
from hw_intake.report import default_report_path, now_iso, write_report
from hw_intake.transport import DEFAULT_MAX_BYTES, DEFAULT_TIMEOUT, Transport
from hw_intake.vendors import load_rules

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_CONTRACT = 2
EXIT_NEEDS_HUMAN = 3

_ENTRY_FIELDS = ("designator", "model", "manufacturer", "lcsc_id", "package", "role", "category")


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except Exception:
                pass


def _print_json(payload: object) -> None:
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def parse_accept(value: str) -> frozenset[str]:
    levels = {item.strip().lower() for item in (value or "").split(",") if item.strip()}
    unknown = levels - set(ACCEPT_LEVELS)
    if unknown:
        raise ValueError(f"unknown accept level(s): {', '.join(sorted(unknown))}")
    return frozenset(levels or {"exact"})


def _add_common(parser: argparse.ArgumentParser, *, allow_offline: bool) -> None:
    parser.add_argument("--manifest", default=None, help="Path to datasheets_manifest.json")
    parser.add_argument("--report", default=None, help="Run report path (default <src_dir>/.intake/acquisition_report.json)")
    parser.add_argument(
        "--accept",
        default="exact",
        help="Comma-separated identity levels to accept without asking: exact,partial,unknown",
    )
    parser.add_argument("--force", action="store_true", help="Replace an existing file with a different sha256")
    parser.add_argument("--refresh", action="store_true", help="Re-resolve entries that are already satisfied")
    parser.add_argument("--dry-run", action="store_true", help="Report what would happen without writing files")
    parser.add_argument("--rules", default=None, help="JSON rules file extending manufacturer hosts/patterns")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    if allow_offline:
        parser.add_argument("--offline", action="store_true", help="Only use files already present locally")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hw-intake",
        description="Resolve, download, verify and record manufacturer datasheets into datasheets_manifest.json",
    )
    parser.add_argument("--version", action="version", version=f"hw-intake {__version__} (contract {CONTRACT_VERSION})")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doctor = sub.add_parser("doctor", help="Report which acquisition providers are available")
    p_doctor.add_argument("--src-dir", default=None, help="Datasheet directory to check")
    p_doctor.add_argument("--rules", default=None, help="JSON rules file extending manufacturer hosts/patterns")

    p_schema = sub.add_parser("schema", help="Print a JSON Schema")
    p_schema.add_argument("target", choices=["manifest", "report"], default="manifest", nargs="?")

    p_fetch = sub.add_parser("fetch", help="Resolve every manifest entry (or the selected designators)")
    p_fetch.add_argument("src_dir")
    p_fetch.add_argument("--designator", action="append", default=[], help="Only resolve these designators")
    p_fetch.add_argument("--extra-dir", action="append", default=[], help="Additional directory to search for existing files")
    _add_common(p_fetch, allow_offline=True)

    p_add = sub.add_parser("add", help="Persist a datasheet supplied by file, URL or already in the directory")
    p_add.add_argument("src_dir")
    p_add.add_argument("--designator", default="")
    p_add.add_argument("--model", default="", help="Manufacturer order code, suffix included")
    p_add.add_argument("--manufacturer", default="")
    p_add.add_argument("--lcsc-id", default="")
    p_add.add_argument("--package", default="")
    p_add.add_argument("--role", default="")
    p_add.add_argument("--category", default="")
    p_add.add_argument("--file", default=None)
    p_add.add_argument("--url", default=None)
    _add_common(p_add, allow_offline=False)

    p_adopt = sub.add_parser("adopt", help="Register datasheets already dropped into the directory")
    p_adopt.add_argument("src_dir")
    _add_common(p_adopt, allow_offline=False)

    return parser


def _resolve_manifest_path(args: argparse.Namespace, src_dir: Path) -> Path:
    return Path(args.manifest) if args.manifest else manifest_path(src_dir)


def _resolve_report_path(args: argparse.Namespace, src_dir: Path) -> Path:
    return Path(args.report) if args.report else default_report_path(src_dir)


def _load_doc(args: argparse.Namespace, src_dir: Path) -> ManifestDoc:
    return load_manifest(_resolve_manifest_path(args, src_dir), missing_ok=True)


def _build_resolver(args: argparse.Namespace, src_dir: Path, doc: ManifestDoc) -> Resolver:
    rules = load_rules(Path(args.rules)) if args.rules else load_rules()
    transport = None if getattr(args, "offline", False) else Transport(
        timeout=args.timeout,
        max_bytes=args.max_bytes,
        # Local tests inject their own opener; production uses urllib defaults.
    )
    return Resolver(
        ResolverOptions(
            src_dir=src_dir,
            doc=doc,
            accept=parse_accept(args.accept),
            force=args.force,
            dry_run=args.dry_run,
            refresh=args.refresh,
            offline=bool(getattr(args, "offline", False)),
            transport=transport,
            providers=tuple(build_providers(rules)),
            extra_dirs=[Path(item) for item in getattr(args, "extra_dir", [])],
            env=dict(os.environ),
            rules=rules,
        )
    )


def _exit_code(items: list) -> int:
    decisions = {item.decision for item in items}
    if decisions & {"needs_human", "conflict"}:
        return EXIT_NEEDS_HUMAN
    if "failed" in decisions:
        return EXIT_ERROR
    return EXIT_OK


def _emit_report(
    args: argparse.Namespace,
    src_dir: Path,
    mode: str,
    started: str,
    items: list,
) -> int:
    from hw_intake.models import RunReport

    report = RunReport(
        src_dir=str(src_dir),
        mode=mode,
        started_at=started,
        finished_at=now_iso(),
        items=items,
    )
    path = _resolve_report_path(args, src_dir)
    if not args.dry_run:
        write_report(path, report)
    payload = report.model_dump(mode="json")
    payload["report_path"] = str(path) if not args.dry_run else ""
    payload["dry_run"] = bool(args.dry_run)
    _print_json(payload)
    return _exit_code(items)


def _cmd_doctor(args: argparse.Namespace) -> int:
    rules = load_rules(Path(args.rules)) if args.rules else load_rules()
    src_dir = Path(args.src_dir) if args.src_dir else None
    ctx = DiscoveryContext(
        src_dir=src_dir or Path.cwd(),
        offline=False,
        transport=None,
        env=dict(os.environ),
    )
    providers = build_providers(rules)
    writable = None
    checked = src_dir or Path.cwd()
    if checked.exists():
        writable = os.access(checked, os.W_OK)
    else:
        parent = checked.parent
        writable = parent.exists() and os.access(parent, os.W_OK)
    payload = {
        "version": __version__,
        "contract_version": CONTRACT_VERSION,
        "src_dir": str(src_dir) if src_dir else "",
        "src_dir_writable": writable,
        "vendor_pattern_count": rules.pattern_count,
        "providers": [provider.status(ctx).as_record() for provider in providers],
    }
    _print_json(payload)
    return EXIT_OK


def _cmd_schema(args: argparse.Namespace) -> int:
    _print_json(manifest_schema() if args.target == "manifest" else report_schema())
    return EXIT_OK


def _cmd_fetch(args: argparse.Namespace) -> int:
    started = now_iso()
    src_dir = Path(args.src_dir)
    if not src_dir.exists():
        raise FileNotFoundError(f"src_dir does not exist: {src_dir}")
    doc = _load_doc(args, src_dir)
    entries = iter_entries(doc, args.designator)
    if args.designator and not entries:
        raise ValueError(f"no manifest entry matches designator(s): {', '.join(args.designator)}")
    if not entries:
        raise ValueError(f"manifest has no entries: {_resolve_manifest_path(args, src_dir)}")
    resolver = _build_resolver(args, src_dir, doc)
    items = [resolver.resolve(entry) for entry in entries]
    return _emit_report(args, src_dir, "fetch", started, items)


def _cmd_add(args: argparse.Namespace) -> int:
    started = now_iso()
    if bool(args.file) == bool(args.url):
        raise ValueError("pass exactly one of --file or --url")
    if not args.model:
        raise ValueError("--model is required to verify the datasheet identity")
    src_dir = Path(args.src_dir)
    src_dir.mkdir(parents=True, exist_ok=True)
    doc = _load_doc(args, src_dir)
    entry: dict = {field: str(getattr(args, field, "") or "").strip() for field in _ENTRY_FIELDS}
    existing = doc.find(entry_key(entry))
    if existing is not None:
        entry = existing
        for field in _ENTRY_FIELDS:
            value = str(getattr(args, field, "") or "").strip()
            if value:
                entry[field] = value
    elif not entry.get("designator") and not entry.get("model"):
        raise ValueError("an entry needs at least a model")
    else:
        doc.items.append(entry)
    resolver = _build_resolver(args, src_dir, doc)
    if args.file:
        item = resolver.ingest_file(entry, Path(args.file))
    else:
        item = resolver.ingest_url(entry, args.url)
    return _emit_report(args, src_dir, "add", started, [item])


def _cmd_adopt(args: argparse.Namespace) -> int:
    started = now_iso()
    src_dir = Path(args.src_dir)
    if not src_dir.exists():
        raise FileNotFoundError(f"src_dir does not exist: {src_dir}")
    doc = _load_doc(args, src_dir)
    resolver = _build_resolver(args, src_dir, doc)
    items = resolver.adopt()
    return _emit_report(args, src_dir, "adopt", started, items)


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            return _cmd_doctor(args)
        if args.command == "schema":
            return _cmd_schema(args)
        if args.command == "fetch":
            return _cmd_fetch(args)
        if args.command == "add":
            return _cmd_add(args)
        if args.command == "adopt":
            return _cmd_adopt(args)
        raise ValueError(f"unknown command: {args.command}")
    except ManifestError as exc:
        sys.stderr.write(json.dumps({"error": "manifest_invalid", "detail": str(exc)}, ensure_ascii=False) + "\n")
        return EXIT_CONTRACT
    except (ValueError, FileNotFoundError) as exc:
        sys.stderr.write(json.dumps({"error": str(exc)}, ensure_ascii=False) + "\n")
        return EXIT_ERROR
    except Exception as exc:  # pragma: no cover - last-resort guard
        sys.stderr.write(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False) + "\n")
        return EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
