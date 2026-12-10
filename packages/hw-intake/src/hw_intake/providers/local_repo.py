"""Look for an already-present datasheet file in the target project."""

from __future__ import annotations

from typing import Any

from hw_intake.providers.base import Candidate, DiscoveryContext, ProviderStatus
from hw_intake.storage import SUPPORTED_DATASHEET_EXTS


def _needles(entry: dict[str, Any]) -> list[str]:
    values = [entry.get("model", ""), entry.get("lcsc_id", "")]
    return [str(value).strip() for value in values if str(value or "").strip()]


class LocalRepoProvider:
    name = "repo"

    def status(self, ctx: DiscoveryContext) -> ProviderStatus:
        return ProviderStatus(
            name=self.name,
            status="available",
            reason="scan existing datasheet directories for a matching file",
        )

    def candidates(self, entry: dict[str, Any], ctx: DiscoveryContext) -> list[Candidate]:
        needles = _needles(entry)
        if not needles:
            return []
        directories = [ctx.src_dir, *ctx.extra_dirs]
        found: list[Candidate] = []
        for directory in directories:
            try:
                if not directory.exists() or not directory.is_dir():
                    continue
                entries = sorted(directory.iterdir(), key=lambda path: path.name.casefold())
            except OSError:
                continue
            for path in entries:
                if not path.is_file() or path.suffix.lower() not in SUPPORTED_DATASHEET_EXTS:
                    continue
                folded = path.name.casefold()
                if not any(needle.casefold() in folded for needle in needles):
                    continue
                found.append(
                    Candidate(
                        provider=self.name,
                        url=path.resolve().as_uri(),
                        kind="file",
                        reason=f"existing file {path.name}",
                    )
                )
        return found
