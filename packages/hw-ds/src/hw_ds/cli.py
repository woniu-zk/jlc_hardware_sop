"""hw-ds CLI entry point (9 deterministic subcommands, cold start <100ms)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from hw_ds import SCHEMA_VERSION, __version__


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8")
            except Exception:
                pass


def _print_json(data: object) -> None:
    sys.stdout.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def _parse_bbox(raw: str) -> tuple[float, float, float, float]:
    parts = [p.strip() for p in raw.split(",")]
    if len(parts) != 4:
        raise ValueError(f"--bbox expects 4 comma-separated numbers x0,y0,x1,y1; got '{raw}'")
    vals = tuple(float(p) for p in parts)
    return vals[0], vals[1], vals[2], vals[3]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hw-ds",
        description="Zero-MCP, visual-first hardware datasheet extractor CLI for EasyEDA Pro",
    )
    parser.add_argument("--version", action="version", version=f"hw-ds {__version__} (schema {SCHEMA_VERSION})")
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. inspect
    p_ins = sub.add_parser("inspect", help="Inspect datasheet files and initialize _work/")
    p_ins.add_argument("inputs", nargs="+", help="One or more input files (PDF/Image/XLSX/CSV/JSON)")
    p_ins.add_argument("-o", "--output", required=True, help="Output part directory")
    p_ins.add_argument("--part-name", default="")
    p_ins.add_argument("--designator", default="")
    p_ins.add_argument("--lcsc-id", default="")
    p_ins.add_argument("--variant", default="")
    p_ins.add_argument("--package", default="")
    p_ins.add_argument("--role-hint", default="")
    p_ins.add_argument("--expected-class", default="")
    p_ins.add_argument("--auto-render-max-pages", type=int, default=12)

    # 2. render-pages
    p_ren = sub.add_parser("render-pages", help="Render selected PDF pages to _work/page_renders/")
    p_ren.add_argument("pdf", help="Path to source PDF")
    p_ren.add_argument("-o", "--output", required=True, help="Output part directory")
    p_ren.add_argument("--pages", required=True, help="Page range spec, e.g. '1-5,10,26-28'")
    p_ren.add_argument("--dpi", type=int, default=200)
    p_ren.add_argument("--max-dim", type=int, default=3600)
    p_ren.add_argument("--grid", action=argparse.BooleanOptionalAction, default=True)

    # 3. crop-figure
    p_crop = sub.add_parser("crop-figure", help="Crop/archive figure from PDF or image source into figures/")
    p_crop.add_argument("source", help="Source PDF or image path")
    p_crop.add_argument("-o", "--output", required=True, help="Output part directory")
    p_crop.add_argument("--id", dest="figure_id", required=True, help="Figure ID, e.g. fig_01")
    p_crop.add_argument("--page", type=int, default=None, help="1-indexed page number (required for PDF)")
    p_crop.add_argument("--mode", choices=["full", "crop"], default="crop")
    p_crop.add_argument("--bbox", default=None, help="Normalized 0-1000 bbox: x0,y0,x1,y1")
    p_crop.add_argument("--rotate", type=int, choices=[0, 90, 180, 270], default=0)
    p_crop.add_argument("--dpi", type=int, default=220)
    p_crop.add_argument("--max-dim", type=int, default=3600)
    p_crop.add_argument("--trim", action="store_true", default=False)
    p_crop.add_argument("--type", dest="figure_type", default="other")
    p_crop.add_argument("--title", default="")

    # 4. schemas
    p_sch = sub.add_parser("schemas", help="Print Schema v3 JSON schemas")
    p_sch.add_argument("target", nargs="?", default="all", choices=["pins", "schematic", "pcb", "figures", "all"])

    # 5. render
    p_out = sub.add_parser("render", help="Validate spec/ JSONs, render guides/, slim manifest & audit, clean _work/")
    p_out.add_argument("part_dir", help="Part directory containing spec/ JSON files")
    p_out.add_argument("--keep-work", action="store_true", default=False)
    p_out.add_argument("--max-attempts", type=int, default=3)

    # 6. batch-plan
    p_bp = sub.add_parser("batch-plan", help="Scan project datasheets dir and generate parallel dispatch plan")
    p_bp.add_argument("src_dir", help="Source datasheets directory")
    p_bp.add_argument("-o", "--output", required=True, help="Output project directory")
    p_bp.add_argument("--manifest", default=None, help="Optional BOM/datasheets manifest (.json or .csv)")
    p_bp.add_argument("--force", action="store_true", default=False)
    p_bp.add_argument("--max-group-size", type=int, default=4)

    # 7. build-project-index
    p_idx = sub.add_parser("build-project-index", help="Build dual inverted index and 4 board-level summary tables")
    p_idx.add_argument("out_dir", help="Output project directory containing verified part subdirs")

    # 8. sync
    p_sync = sub.add_parser("sync", help="Strictly revalidate E01-E12 against source PDF and re-render guides/ & hashes")
    p_sync.add_argument("target", help="Part directory or project output directory")
    p_sync.add_argument("--source", default=None, help="Path to original datasheet file (single-part mode)")
    p_sync.add_argument("--src-dir", default=None, help="Source datasheets directory for SHA-256 matching")
    p_sync.add_argument("--only-stale", action="store_true", default=False, help="Skip up-to-date parts in batch mode")
    p_sync.add_argument("--keep-work", action="store_true", default=False)

    # 9. migrate-v3
    p_mig = sub.add_parser("migrate-v3", help="One-time migration of v2.0 extracted/ directories to v3.0 dual-track layout")
    p_mig.add_argument("target", help="v2.0 extracted directory or single part directory")
    p_mig.add_argument("--src-dir", required=True, help="Source datasheets directory containing original PDFs")
    p_mig.add_argument("--dry-run", action="store_true", default=False, help="Preview migration without writing files")
    p_mig.add_argument("--keep-work", action="store_true", default=False)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "inspect":
            from hw_ds.inspector import inspect_sources

            res = inspect_sources(
                inputs=[Path(p) for p in args.inputs],
                output_dir=Path(args.output),
                part_name=args.part_name,
                designator=args.designator,
                lcsc_id=args.lcsc_id,
                variant=args.variant,
                package=args.package,
                role_hint=args.role_hint,
                expected_device_class=args.expected_class,
                auto_render_max_pages=args.auto_render_max_pages,
            )
            _print_json(res)
            return 0

        if args.command == "render-pages":
            from hw_ds.pdf_renderer import render_pdf_pages

            res = render_pdf_pages(
                source_pdf=Path(args.pdf),
                output_dir=Path(args.output),
                pages_spec=args.pages,
                dpi=args.dpi,
                max_dim=args.max_dim,
                grid=args.grid,
            )
            _print_json(res)
            return 0

        if args.command == "crop-figure":
            from hw_ds.pdf_renderer import crop_figure

            bbox = _parse_bbox(args.bbox) if args.bbox else None
            res = crop_figure(
                source=Path(args.source),
                output_dir=Path(args.output),
                figure_id=args.figure_id,
                figure_type=args.figure_type,
                title=args.title,
                page=args.page,
                mode=args.mode,
                bbox=bbox,
                rotate=args.rotate,
                dpi=args.dpi,
                max_dim=args.max_dim,
                trim=args.trim,
            )
            _print_json(res)
            return 0

        if args.command == "schemas":
            from hw_ds.schemas import export_schemas

            _print_json(export_schemas(args.target))
            return 0

        if args.command == "render":
            from hw_ds.renderer import render_part_dir

            code, payload = render_part_dir(
                Path(args.part_dir),
                keep_work=args.keep_work,
                max_attempts=args.max_attempts,
            )
            _print_json(payload)
            return code

        if args.command == "batch-plan":
            from hw_ds.batch_planner import create_batch_plan

            res = create_batch_plan(
                src_dir=Path(args.src_dir),
                out_dir=Path(args.output),
                manifest_path=Path(args.manifest) if args.manifest else None,
                force=args.force,
                max_group_size=args.max_group_size,
            )
            _print_json(res)
            return 0

        if args.command == "build-project-index":
            from hw_ds.project_index import build_project_index

            res = build_project_index(Path(args.out_dir))
            _print_json(res)
            return 0

        if args.command == "sync":
            from hw_ds.renderer import sync_target

            code, payload = sync_target(
                Path(args.target),
                source_path=Path(args.source) if args.source else None,
                src_dir=Path(args.src_dir) if args.src_dir else None,
                only_stale=args.only_stale,
                keep_work=args.keep_work,
            )
            _print_json(payload)
            return code

        if args.command == "migrate-v3":
            from hw_ds.renderer import migrate_v2_to_v3

            code, payload = migrate_v2_to_v3(
                Path(args.target),
                Path(args.src_dir),
                dry_run=args.dry_run,
                keep_work=args.keep_work,
            )
            _print_json(payload)
            return code

        sys.stderr.write(f"Unknown command: {args.command}\n")
        return 1
    except Exception as exc:
        sys.stderr.write(json.dumps({"error": str(exc)}, ensure_ascii=False) + "\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
