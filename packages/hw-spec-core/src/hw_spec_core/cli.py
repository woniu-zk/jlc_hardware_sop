"""Two console entry points for Phase 1."""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from . import __version__, gate
from .bom import run_bom
from .lint import run_lint
from .models import FeePolicy, NetlistSpec, PcbConstraints, Procurement, StockSnapshot
from .phase0 import Phase0
from .report import Report, parse_time, read_json, read_model, write_json
from .snapshot import LCSC_HOSTS, csv_snapshot, refresh_jlc_public, refresh_lcsc, refresh_lcsc_public

LINT = "hw-spec-lint"
BOM = "lcsc-bom-audit"
NETLIST = "netlist_spec.json"
PCB = "pcb_constraints.json"
SNAPSHOT = "stock_snapshot.json"
PROCUREMENT = "procurement.json"
FEES = "fee_policy.json"


def project_arg(parser):
    parser.add_argument("--project", type=Path, default=Path.cwd(), metavar="DIR", help="Phase 1 draft directory")


def exposed_schema(parsers, models):
    schema = parsers.add_parser("schema", help="Print a JSON Schema to stdout")
    schema.add_argument("contract", choices=models)
    schema.set_defaults(action=lambda args: emit_schema(models[args.contract]))


def emit_schema(model):
    print(json.dumps(model.model_json_schema(), indent=2))
    return 0


def parser_for(tool):
    parser = argparse.ArgumentParser(prog=tool, description="Phase 1 hardware design review")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser, parser.add_subparsers(required=True, dest="command")


def save_report(path: Path, result: dict) -> int:
    write_json(path, result)
    print(f"{result['status']}: {path}")
    return int(result["status"] != "ready")


def lint_check(args) -> int:
    spec, spec_hash = read_model(args.project / NETLIST, NetlistSpec)
    pcb, pcb_hash = read_model(args.project / PCB, PcbConstraints)
    report = Report(LINT, {NETLIST: spec_hash, PCB: pcb_hash})
    phase0 = Phase0(args.extracted, report)
    return save_report(args.project / "spec_lint_report.json", run_lint(spec, pcb, phase0, report))


def gate_prepare(args) -> int:
    review_id = gate.prepare(args.project, datetime.now(UTC),
                             extracted=args.extracted, bom_paths=bom_paths(args))
    print(f"pending human approval: {review_id} ({args.project / gate.REVIEW_REQUEST})")
    return 0


def gate_record(args) -> int:
    gate.record(args.project, args.reviewer, args.review_id, datetime.now(UTC),
                extracted=args.extracted, bom_paths=bom_paths(args))
    print(f"approved: {args.project / gate.APPROVAL}")
    return 0


def gate_verify(args) -> int:
    gate.verify(args.project, datetime.now(UTC), extracted=args.extracted, bom_paths=bom_paths(args))
    print(f"verified: {args.project / gate.APPROVAL}")
    return 0


def lint_main(argv=None) -> int:
    parser, parsers = parser_for(LINT)
    check = parsers.add_parser("check", help="Check netlist and PCB intent entirely offline")
    project_arg(check)
    check.add_argument("--extracted", type=Path, metavar="DIR", help="Verified hw-ds v3 project directory")
    check.set_defaults(action=lint_check)
    exposed_schema(parsers, {"netlist": NetlistSpec, "pcb": PcbConstraints})
    review = parsers.add_parser("gate", help="Record or verify the human G1 decision")
    decisions = review.add_subparsers(required=True, dest="decision")
    prepare = decisions.add_parser("prepare", help="Prepare a specific draft for human review")
    project_arg(prepare)
    evidence_args(prepare)
    prepare.set_defaults(action=gate_prepare)
    record = decisions.add_parser("record", help="Bind an explicit approval to the reviewed draft")
    project_arg(record)
    record.add_argument("--reviewer", required=True, help="Name of the human who approved the draft")
    record.add_argument("--review-id", required=True, help="Review ID explicitly approved by the reviewer")
    record.set_defaults(action=gate_record)
    verify = decisions.add_parser("verify", help="Check the approval against the current files")
    project_arg(verify)
    evidence_args(record)
    evidence_args(verify)
    verify.set_defaults(action=gate_verify)
    return execute(parser, argv)


def evidence_args(parser):
    parser.add_argument("--extracted", type=Path, metavar="DIR")
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--procurement", type=Path)
    parser.add_argument("--fees", type=Path)


def bom_paths(args):
    return {SNAPSHOT: args.snapshot or args.project / SNAPSHOT,
            PROCUREMENT: args.procurement or args.project / PROCUREMENT,
            FEES: args.fees or args.project / FEES}


def bom_check(args) -> int:
    inputs = {}
    spec, inputs[NETLIST] = read_model(args.project / NETLIST, NetlistSpec)
    paths = bom_paths(args)
    snapshot, inputs[SNAPSHOT] = read_model(paths[SNAPSHOT], StockSnapshot)
    procurement, inputs[PROCUREMENT] = read_model(paths[PROCUREMENT], Procurement)
    fees, inputs[FEES] = read_model(paths[FEES], FeePolicy)
    comparative = None
    if args.compare_to:
        comparative, inputs["comparison_report.json"] = read_json(args.compare_to)
        if not isinstance(comparative, dict):
            raise ValueError("--compare-to must contain a JSON object")
    as_of = parse_time(args.as_of) if args.as_of else datetime.now(UTC)
    report = Report(BOM, inputs)
    phase0 = Phase0(args.extracted, report)
    result = run_bom(spec, snapshot, procurement, fees, as_of, phase0, report, comparative)
    return save_report(args.project / "bom_audit_report.json", result)


def stock_import(args) -> int:
    snapshot = csv_snapshot(args.csv)
    write_json(args.out, snapshot.model_dump(mode="json"))
    return 0


def stock_codes(args) -> set[str]:
    if args.netlist is not None:
        spec, _ = read_model(args.netlist, NetlistSpec)
        return {part.lcsc_id for part in spec.components if part.lcsc_id is not None and part.assembly != "dnp"}
    return set(args.code)


def stock_base(args) -> StockSnapshot:
    if args.snapshot is not None:
        snapshot, _ = read_model(args.snapshot, StockSnapshot)
        return snapshot
    if args.out.exists():
        snapshot, _ = read_model(args.out, StockSnapshot)
        return snapshot
    return StockSnapshot(schema_version="1.0", records=[])


def stock_refresh(args) -> int:
    updated = refresh_lcsc(stock_codes(args), stock_base(args), args.environment)
    write_json(args.out, updated.model_dump(mode="json"))
    return 0


def stock_refresh_lcsc_public(args) -> int:
    updated = refresh_lcsc_public(stock_codes(args), stock_base(args))
    write_json(args.out, updated.model_dump(mode="json"))
    return 0


def stock_refresh_jlc_public(args) -> int:
    updated = refresh_jlc_public(stock_codes(args), stock_base(args))
    write_json(args.out, updated.model_dump(mode="json"))
    return 0


def stock_source_args(parser):
    parts = parser.add_mutually_exclusive_group(required=True)
    parts.add_argument("--code", action="append", metavar="CNUMBER")
    parts.add_argument("--netlist", type=Path)
    parser.add_argument("--snapshot", type=Path, help="Snapshot to merge, defaults to the existing output if available")
    parser.add_argument("--out", type=Path, required=True)


def bom_main(argv=None) -> int:
    parser, parsers = parser_for(BOM)
    audit = parsers.add_parser("audit", help="Audit using an inventory snapshot")
    project_arg(audit)
    evidence_args(audit)
    audit.add_argument("--as-of", metavar="TIMESTAMP", help="RFC 3339 timestamp for reproducible offline replays")
    audit.add_argument("--compare-to", type=Path, metavar="REPORT", help="Compare two draft fee estimates")
    audit.set_defaults(action=bom_check)
    exposed_schema(parsers, {"snapshot": StockSnapshot, "procurement": Procurement, "fees": FeePolicy})
    ingest = parsers.add_parser("import-stock", help="Convert documented CSV inventory into a stock snapshot")
    ingest.add_argument("--csv", type=Path, required=True)
    ingest.add_argument("--out", type=Path, required=True)
    ingest.set_defaults(action=stock_import)
    refresh = parsers.add_parser("refresh-lcsc", help="Refresh LCSC marketplace inventory using an approved partner account")
    stock_source_args(refresh)
    refresh.add_argument("--environment", choices=LCSC_HOSTS, default="production")
    refresh.set_defaults(action=stock_refresh)
    public_lcsc = parsers.add_parser("refresh-lcsc-public",
                                     help="Refresh LCSC inventory from the public product-detail endpoint (no credentials)")
    stock_source_args(public_lcsc)
    public_lcsc.set_defaults(action=stock_refresh_lcsc_public)
    public_jlc = parsers.add_parser("refresh-jlc-public",
                                    help="Refresh the JLC SMT channel from the public JLCPCB component list (no credentials)")
    stock_source_args(public_jlc)
    public_jlc.set_defaults(action=stock_refresh_jlc_public)
    return execute(parser, argv)


def execute(parser, argv) -> int:
    args = parser.parse_args(argv)
    try:
        return args.action(args)
    except gate.GateBlocked as error:
        print(f"blocked: {error}", file=sys.stderr)
        return 1
    except ValidationError as error:
        for issue in error.errors(include_input=False, include_context=False, include_url=False):
            location = ".".join(map(str, issue["loc"]))
            print(f"invalid input: {location} {issue['msg']}", file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
        print(f"invalid input or run failed: {error}", file=sys.stderr)
    return 2
