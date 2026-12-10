"""Manufacturer direct-URL patterns declared by the rules file."""

from __future__ import annotations

from typing import Any

from hw_intake.providers.base import Candidate, DiscoveryContext, ProviderStatus
from hw_intake.vendors import AcquisitionRules, load_rules, pattern_urls


class VendorPatternProvider:
    name = "vendor"

    def __init__(self, rules: AcquisitionRules | None = None) -> None:
        self.rules = rules or load_rules()

    def status(self, ctx: DiscoveryContext) -> ProviderStatus:
        if ctx.offline:
            return ProviderStatus(self.name, "unavailable", "offline mode")
        if not self.rules.pattern_count:
            return ProviderStatus(self.name, "unavailable", "no vendor URL patterns configured")
        return ProviderStatus(
            self.name,
            "available",
            f"{self.rules.pattern_count} manufacturer URL pattern(s) from the rules file",
        )

    def candidates(self, entry: dict[str, Any], ctx: DiscoveryContext) -> list[Candidate]:
        if ctx.offline:
            return []
        manufacturer = str(entry.get("manufacturer", "") or "")
        model = str(entry.get("model", "") or "")
        lcsc_id = str(entry.get("lcsc_id", "") or "")
        return [
            Candidate(
                provider=self.name,
                url=url,
                kind="file",
                reason=f"manufacturer URL pattern for {manufacturer or 'unknown manufacturer'}",
            )
            for url in pattern_urls(manufacturer, model, lcsc_id, self.rules)
        ]
