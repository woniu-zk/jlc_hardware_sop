"""Provider protocol, shared records and discovery context."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Protocol


@dataclass
class Candidate:
    provider: str
    url: str = ""
    kind: str = "file"  # file | page | metadata
    status: str = "candidate"  # candidate | error | miss
    reason: str = ""
    http_status: int | None = None

    def as_record(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "url": self.url,
            "kind": self.kind,
            "status": self.status,
            "reason": self.reason,
            "http_status": self.http_status,
        }


@dataclass
class ProviderStatus:
    name: str
    status: str  # available | unavailable | deferred
    reason: str = ""
    detail: str = ""

    def as_record(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status,
            "reason": self.reason,
            "detail": self.detail,
        }


@dataclass
class DiscoveryContext:
    src_dir: Path
    extra_dirs: list[Path] = field(default_factory=list)
    offline: bool = False
    transport: Any = None
    env: Mapping[str, str] = field(default_factory=dict)

    def env_value(self, name: str) -> str:
        return str(self.env.get(name, "") or "").strip()


class Provider(Protocol):
    name: str

    def status(self, ctx: DiscoveryContext) -> ProviderStatus: ...

    def candidates(self, entry: dict[str, Any], ctx: DiscoveryContext) -> list[Candidate]: ...
