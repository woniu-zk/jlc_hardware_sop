"""Run report location and serialization.

The report is written under ``<src_dir>/.intake/`` on purpose: ``hw-ds batch-plan``
scans only top-level regular files of ``<src_dir>``, so a hidden directory can never
be mistaken for a datasheet part even though ``.json`` is a supported input suffix.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from hw_intake.jsonio import write_json_atomic
from hw_intake.models import RunReport

REPORT_DIR = ".intake"
REPORT_NAME = "acquisition_report.json"


def default_report_path(src_dir: Path) -> Path:
    return src_dir / REPORT_DIR / REPORT_NAME


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_report(path: Path, report: RunReport) -> None:
    write_json_atomic(path, report.model_dump(mode="json"))
