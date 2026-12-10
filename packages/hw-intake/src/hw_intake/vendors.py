"""Manufacturer host map and direct-document URL patterns.

Patterns are only shipped for vendors whose document URLs are stable enough to be
worth trying; everything else is left to ``--url`` so the tool never guesses an
arbitrary link. A JSON rules file can extend or override both maps.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping
from urllib.parse import urlsplit

_NON_ALNUM = re.compile(r"[^a-z0-9]+")

DEFAULT_MANUFACTURER_HOSTS: dict[str, tuple[str, ...]] = {
    "texas instruments": ("ti.com",),
    "ti": ("ti.com",),
    "stmicroelectronics": ("st.com",),
    "st": ("st.com",),
    "microchip": ("microchip.com",),
    "espressif": ("espressif.com",),
    "nxp": ("nxp.com",),
    "infineon": ("infineon.com",),
    "analog devices": ("analog.com",),
    "adi": ("analog.com",),
    "renesas": ("renesas.com",),
    "onsemi": ("onsemi.com",),
    "nordic semiconductor": ("nordicsemi.com",),
    "silicon labs": ("silabs.com",),
    "wch": ("wch-ic.com",),
    "diodes": ("diodes.com",),
    "holtek": ("holtek.com",),
    "everest semiconductor": ("everest-semi.com",),
    "顺芯": ("everest-semi.com",),
}

# {model}: order code as written, {model_lower}: lower-cased, {lcsc_digits}: C-number digits.
DEFAULT_VENDOR_PATTERNS: dict[str, tuple[str, ...]] = {
    "ti": ("https://www.ti.com/lit/ds/symlink/{model_lower}.pdf",),
    "st": ("https://www.st.com/resource/en/datasheet/{model_lower}.pdf",),
}

# Normalized manufacturer name -> pattern/host key.
MANUFACTURER_ALIASES: dict[str, str] = {
    "texasinstruments": "ti",
    "ti": "ti",
    "stmicroelectronics": "st",
    "st": "st",
}


def _norm(value: str) -> str:
    return _NON_ALNUM.sub("", (value or "").casefold())


@dataclass
class AcquisitionRules:
    hosts: dict[str, tuple[str, ...]] = field(default_factory=dict)
    patterns: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def hosts_for(self, manufacturer: str) -> tuple[str, ...]:
        raw = (manufacturer or "").strip().casefold()
        if raw in self.hosts:
            return self.hosts[raw]
        normalized = _norm(manufacturer)
        alias = MANUFACTURER_ALIASES.get(normalized, normalized)
        return self.hosts.get(alias) or self.hosts.get(normalized, ())

    def patterns_for(self, manufacturer: str) -> tuple[str, ...]:
        raw = (manufacturer or "").strip().casefold()
        if raw in self.patterns:
            return self.patterns[raw]
        normalized = _norm(manufacturer)
        alias = MANUFACTURER_ALIASES.get(normalized, normalized)
        return self.patterns.get(alias) or self.patterns.get(normalized, ())

    @property
    def pattern_count(self) -> int:
        return sum(len(items) for items in self.patterns.values())


def load_rules(path: Path | None = None) -> AcquisitionRules:
    hosts: dict[str, tuple[str, ...]] = {
        key: tuple(value) for key, value in DEFAULT_MANUFACTURER_HOSTS.items()
    }
    patterns: dict[str, tuple[str, ...]] = {
        key: tuple(value) for key, value in DEFAULT_VENDOR_PATTERNS.items()
    }
    if path is not None:
        raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict):
            raise ValueError("rules file must contain a JSON object")
        for key, value in (raw.get("manufacturer_hosts") or {}).items():
            if isinstance(value, list) and all(isinstance(item, str) for item in value):
                hosts[str(key).casefold()] = tuple(value)
        for key, value in (raw.get("vendor_patterns") or {}).items():
            if isinstance(value, list) and all(isinstance(item, str) for item in value):
                patterns[str(key).casefold()] = tuple(value)
    return AcquisitionRules(hosts=hosts, patterns=patterns)


def host_matches_manufacturer(url: str, manufacturer: str, rules: AcquisitionRules | None = None) -> bool | None:
    """``True``/``False`` when the manufacturer maps to a known host, else ``None``."""
    active = rules or load_rules()
    hosts = active.hosts_for(manufacturer)
    if not hosts:
        return None
    host = (urlsplit(url).hostname or "").casefold()
    if not host:
        return None
    return any(host == candidate or host.endswith("." + candidate) for candidate in hosts)


def pattern_urls(
    manufacturer: str,
    model: str,
    lcsc_id: str,
    rules: AcquisitionRules | None = None,
) -> list[str]:
    active = rules or load_rules()
    templates = active.patterns_for(manufacturer)
    if not templates or not model:
        return []
    digits = ""
    match = re.fullmatch(r"(?i)C(\d+)", (lcsc_id or "").strip())
    if match:
        digits = match.group(1)
    values: Mapping[str, str] = {
        "model": model,
        "model_lower": model.casefold(),
        "lcsc_id": (lcsc_id or "").strip(),
        "lcsc_digits": digits,
    }
    urls: list[str] = []
    for template in templates:
        try:
            url = template.format(**values)
        except (KeyError, IndexError, ValueError):
            continue
        if url and url not in urls:
            urls.append(url)
    return urls
