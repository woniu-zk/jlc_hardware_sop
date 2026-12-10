"""Optional web-search provider.

v1 deliberately does not implement a search engine client: deterministic discovery
needs an API key and a vendor-specific result filter, and an agent-side search plus
``hw-intake add --url`` already routes the result through the same verify/persist
path. The provider stays in the chain as an explicit ``deferred`` status so
``doctor`` never overstates what the tool can do.
"""

from __future__ import annotations

from typing import Any

from hw_intake.providers.base import Candidate, DiscoveryContext, ProviderStatus


class SearchApiProvider:
    name = "search"

    def status(self, ctx: DiscoveryContext) -> ProviderStatus:
        if ctx.offline:
            return ProviderStatus(self.name, "unavailable", "offline mode")
        return ProviderStatus(
            self.name,
            "deferred",
            "web search is not implemented in v1; search manually, then pass the URL "
            "with `hw-intake add --url`",
        )

    def candidates(self, entry: dict[str, Any], ctx: DiscoveryContext) -> list[Candidate]:
        return []
