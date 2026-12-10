"""Deterministic diagnostics and atomic JSON output."""

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal

from pydantic import BaseModel

from . import __version__

Severity = Literal["error", "incomplete", "warning"]


def utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_time(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if result.utcoffset() is None:
        raise ValueError("timestamps must include a timezone")
    return result


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path):
    data = path.read_bytes()
    return json.loads(data.decode("utf-8-sig")), digest(data)


def read_model(path: Path, model: type[BaseModel]):
    data, checksum = read_json(path)
    return model.model_validate(data), checksum


def write_json(path: Path, data) -> None:
    content = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(content)
            stream.close()
            os.replace(temp, path)
        finally:
            stream.close()
            temp.unlink(missing_ok=True)


class Report:
    def __init__(self, tool: str, inputs: dict[str, str]):
        self.tool = tool
        self.inputs = inputs
        self.items: list[dict[str, str]] = []

    def add(self, code: str, severity: Severity, location: str, message: str, source: str = "netlist_spec.json"):
        self.items.append(dict(code=code, severity=severity, location=location, message=message, source=source))

    def result(self, **details) -> dict:
        items = sorted(self.items, key=lambda item: tuple(item[key] for key in ("code", "location", "source", "message")))
        counts = {level: sum(item["severity"] == level for item in items) for level in ("error", "incomplete", "warning")}
        return {
            "schema_version": "1.0", "tool": self.tool, "tool_version": __version__,
            "status": "blocked" if counts["error"] or counts["incomplete"] else "ready",
            "inputs_sha256": self.inputs, "counts": counts, "diagnostics": items, **details,
        }
