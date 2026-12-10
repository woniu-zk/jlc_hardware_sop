"""Provider registry: the single place that defines the documented lookup order."""

from __future__ import annotations

from hw_intake.providers.base import Candidate, DiscoveryContext, Provider, ProviderStatus
from hw_intake.providers.lcsc import LcscProvider
from hw_intake.providers.local_repo import LocalRepoProvider
from hw_intake.providers.search_api import SearchApiProvider
from hw_intake.providers.vendor_patterns import VendorPatternProvider
from hw_intake.vendors import AcquisitionRules, load_rules

# Documented order: LCSC marketplace -> target repository -> internet -> user-supplied.
LOOKUP_ORDER = ("lcsc", "repo", "vendor", "search")


def build_providers(rules: AcquisitionRules | None = None) -> list[Provider]:
    active = rules or load_rules()
    return [
        LcscProvider(),
        LocalRepoProvider(),
        VendorPatternProvider(active),
        SearchApiProvider(),
    ]


def provider_statuses(
    providers: list[Provider], ctx: DiscoveryContext
) -> list[dict[str, str]]:
    return [provider.status(ctx).as_record() for provider in providers]


__all__ = [
    "Candidate",
    "DiscoveryContext",
    "LOOKUP_ORDER",
    "Provider",
    "ProviderStatus",
    "build_providers",
    "provider_statuses",
]
