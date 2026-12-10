"""Record and verify the explicit human G1 decision for a specific draft."""

import json
from datetime import datetime
from pathlib import Path

from .report import digest, parse_time, read_json, utc, write_json

APPROVAL = "g1_review.json"
REVIEW_REQUEST = "g1_review_request.json"
APPROVAL_VERSION = "1.1"
DESIGN_FILES = ("arch_plan.md", "netlist_spec.json", "pcb_constraints.json")
REPORTS = {"spec_lint_report.json": "hw-spec-lint", "bom_audit_report.json": "lcsc-bom-audit"}


class GateBlocked(Exception):
    """The provided draft cannot pass or retain G1 approval."""


def require_digest(path: Path, expected: str, name: str):
    if not path.is_file() or digest(path.read_bytes()) != expected:
        raise GateBlocked(f"Audit evidence has changed or is missing: {name}")


def evaluate(project: Path, now: datetime, *, extracted: Path | None = None, bom_paths: dict[str, Path] | None = None):
    files = {}
    for name in DESIGN_FILES:
        data = (project / name).read_bytes()
        if not data.strip():
            raise GateBlocked(f"{name} is empty")
        files[name] = digest(data)
    reports = {}
    for name, tool in REPORTS.items():
        data, checksum = read_json(project / name)
        if not isinstance(data, dict) or data.get("schema_version") != "1.0" or data.get("tool") != tool:
            raise ValueError(f"unexpected report format in {name}")
        if data.get("status") != "ready" or any(item["severity"] in {"incomplete", "error"} for item in data["diagnostics"]):
            raise GateBlocked(f"{name} contains blocking diagnostics")
        for contract in ("netlist_spec.json", "pcb_constraints.json") if tool == "hw-spec-lint" else ("netlist_spec.json",):
            if data["inputs_sha256"].get(contract) != files[contract]:
                raise GateBlocked(f"{name} is out of date for {contract}")
        files[name] = checksum
        reports[tool] = data
    lint_inputs = reports["hw-spec-lint"]["inputs_sha256"]
    bom_inputs = reports["lcsc-bom-audit"]["inputs_sha256"]
    if not isinstance(reports["hw-spec-lint"].get("source_requirements"), list):
        raise GateBlocked("Rerun electrical lint to check individual source requirements")
    lint_index = lint_inputs.get("extracted/project_index.json")
    bom_index = bom_inputs.get("extracted/project_index.json")
    if lint_index != bom_index:
        raise GateBlocked("Audits used different Phase 0 indexes")
    for name in lint_inputs.keys() & bom_inputs.keys():
        if name.startswith("extracted/") and lint_inputs[name] != bom_inputs[name]:
            raise GateBlocked(f"Audits used different versions of {name}")
    source_files = {name: checksum for name, checksum in (lint_inputs | bom_inputs).items() if name.startswith("extracted/")}
    if source_files:
        if extracted is None:
            raise GateBlocked("Pass the reviewed Phase 0 input with --extracted")
        root = extracted.resolve()
        for name, checksum in source_files.items():
            path = (root / name.removeprefix("extracted/")).resolve()
            if not path.is_relative_to(root):
                raise ValueError(f"Phase 0 report path leaves the extracted root: {name}")
            require_digest(path, checksum, name)
    for name in ("stock_snapshot.json", "procurement.json", "fee_policy.json"):
        path = (bom_paths or {}).get(name, project / name)
        require_digest(path, bom_inputs[name], name)
    bom = reports["lcsc-bom-audit"]
    if bom.get("inventory_environment") != "production":
        raise GateBlocked("Rerun the BOM audit with production inventory evidence")
    if parse_time(bom["as_of"]) > now:
        raise GateBlocked("BOM report has a future audit time")
    expires = bom["valid_until"]
    if expires is not None and parse_time(expires) <= now:
        raise GateBlocked("Inventory evidence has expired")
    return files, expires


def review_request(files: dict[str, str], expires: str | None) -> dict:
    content = {"schema_version": "1.0", "files_sha256": files, "valid_until": expires}
    serialized = json.dumps(content, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {**content, "review_id": digest(serialized)}


def prepare(project: Path, now: datetime, **evidence) -> str:
    files, expires = evaluate(project, now, **evidence)
    request = review_request(files, expires)
    write_json(project / REVIEW_REQUEST, request)
    return request["review_id"]


def archive_legacy_approval(path: Path) -> None:
    try:
        approval, checksum = read_json(path)
    except (FileNotFoundError, ValueError):
        return
    if isinstance(approval, dict) and approval.get("schema_version") == "1.0":
        archive = path.with_name(f"g1_review_legacy_{checksum}.json")
        if not archive.is_file():
            write_json(archive, approval)


def record(project: Path, reviewer: str, review_id: str, now: datetime, **evidence):
    if not reviewer.strip():
        raise ValueError("a named human reviewer is required")
    path = project / REVIEW_REQUEST
    if not path.is_file():
        raise GateBlocked("Prepare a G1 review request before recording approval")
    request, _ = read_json(path)
    if not isinstance(request, dict) or request.get("review_id") != review_id:
        raise GateBlocked("The approved review ID does not match the prepared G1 request")
    files, expires = evaluate(project, now, **evidence)
    if request != review_request(files, expires):
        prepared_files = request.get("files_sha256")
        if isinstance(prepared_files, dict):
            changed = sorted(name for name, sha in files.items() if prepared_files.get(name) != sha)
            if changed:
                raise GateBlocked(f"Files changed since G1 was prepared: {', '.join(changed)}")
        raise GateBlocked("G1 review request no longer matches the current evidence")
    approval = project / APPROVAL
    archive_legacy_approval(approval)
    write_json(approval, {"schema_version": APPROVAL_VERSION, "decision": "approved",
                         "review_id": review_id, "reviewer": reviewer.strip(),
                         "reviewed_at": utc(now), "valid_until": expires, "files_sha256": files})


def verify(project: Path, now: datetime, **evidence):
    files, expires = evaluate(project, now, **evidence)
    if not (project / APPROVAL).is_file():
        raise GateBlocked("This draft has no human G1 approval")
    approval, _ = read_json(project / APPROVAL)
    if isinstance(approval, dict) and approval.get("schema_version") == "1.0":
        raise GateBlocked("This approval predates review IDs; prepare a new G1 review")
    if (not isinstance(approval, dict) or approval.get("schema_version") != APPROVAL_VERSION or approval.get("decision") != "approved"
            or not isinstance(approval.get("reviewer"), str) or not approval["reviewer"].strip()
            or parse_time(approval["reviewed_at"]) > now):
        raise GateBlocked("Invalid G1 approval record")
    if (files != approval.get("files_sha256") or expires != approval.get("valid_until")
            or review_request(files, expires)["review_id"] != approval.get("review_id")):
        raise GateBlocked("G1 artifacts changed after approval")
