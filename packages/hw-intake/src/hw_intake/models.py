"""Pydantic models for the manifest v2 contract, identity reports and run reports.

Raw manifest dicts are always written back verbatim (unknown keys preserved); these
models exist to describe the contract, export JSON Schema, and build the run report.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

IdentityMatch = Literal["exact", "partial", "mismatch", "unknown"]
Decision = Literal["resolved", "cached", "planned", "needs_human", "failed", "conflict"]
CandidateKind = Literal["file", "page", "metadata"]


class Identity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    match: IdentityMatch = "unknown"
    mpn: str = ""
    package: str = ""
    doc_rev: str = ""
    evidence: list[str] = Field(default_factory=list)


class SourceRecord(BaseModel):
    model_config = ConfigDict(extra="allow")
    provider: str = ""
    url: str = ""
    retrieved_at: str = ""
    sha256: str = ""
    size_bytes: int | None = None
    content_type: str = ""
    doc_rev: str = ""
    page_count: int | None = None
    is_manufacturer_host: bool | None = None


class Attempt(BaseModel):
    model_config = ConfigDict(extra="allow")
    provider: str = ""
    status: str = ""
    detail: str = ""


class ManifestEntry(BaseModel):
    model_config = ConfigDict(extra="allow")
    designator: str = ""
    model: str = ""
    manufacturer: str = ""
    lcsc_id: str = ""
    role: str = ""
    package: str = ""
    filename: str = ""
    category: str = ""
    ok: bool = True
    error: str = ""
    source: SourceRecord | None = None
    identity: Identity | None = None
    attempts: list[Attempt] = Field(default_factory=list)


class Manifest(BaseModel):
    model_config = ConfigDict(extra="allow")
    schema_version: str = "2"
    items: list[ManifestEntry] = Field(default_factory=list)


class CandidateRecord(BaseModel):
    model_config = ConfigDict(extra="allow")
    provider: str = ""
    url: str = ""
    kind: CandidateKind = "file"
    status: str = "candidate"
    reason: str = ""
    http_status: int | None = None
    identity: Identity | None = None


class ReportItem(BaseModel):
    model_config = ConfigDict(extra="allow")
    designator: str = ""
    model: str = ""
    lcsc_id: str = ""
    decision: Decision = "failed"
    filename: str = ""
    sha256: str = ""
    identity: Identity | None = None
    candidates: list[CandidateRecord] = Field(default_factory=list)
    attempts: list[Attempt] = Field(default_factory=list)
    error: str = ""


class RunReport(BaseModel):
    model_config = ConfigDict(extra="allow")
    schema_version: Literal["1"] = "1"
    src_dir: str = ""
    mode: str = ""
    started_at: str = ""
    finished_at: str = ""
    items: list[ReportItem] = Field(default_factory=list)


def manifest_schema() -> dict[str, Any]:
    return Manifest.model_json_schema()


def report_schema() -> dict[str, Any]:
    return RunReport.model_json_schema()
