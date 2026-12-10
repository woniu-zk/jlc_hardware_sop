"""Offline supplier snapshot audit and domestic feeder fee estimates."""

import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from .models import Component, FeePolicy, NetlistSpec, Package, Procurement, StockRecord, StockSnapshot
from .phase0 import DatasheetPart, Phase0, same_identity
from .report import Report, utc

CHANNELS = ("lcsc", "jlc_cn")
REQUIRED_CHANNEL = {"lcsc_purchase": "lcsc", "jlc_smt": "jlc_cn"}
CODE_PATTERN = re.compile(r"C[0-9]+\Z")


def package_key(name: str) -> str:
    return " ".join(name.casefold().split())


def alias_map(procurement: Procurement, report: Report) -> dict[str, str]:
    result = {}
    for entry in procurement.package_aliases:
        canonical = package_key(entry.canonical)
        for name in [entry.canonical, *entry.aliases]:
            alias = package_key(name)
            previous = result.setdefault(alias, canonical)
            if previous != canonical:
                report.add("BOM_PACKAGE_ALIAS", "error", name, "Alias maps to two different packages", entry.source)
    return result


def phase0_package(part: DatasheetPart) -> Package | None:
    name = part.pcb.get("package_or_connector_type") or part.manifest.get("package_or_connector")
    if not name:
        return None
    pitch = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*(?:mm)?\s*", part.pcb.get("pitch_mm") or "")
    return Package(name=name, pin_count=part.manifest.get("pin_count"),
                   pitch_mm=Decimal(pitch[1]) if pitch and Decimal(pitch[1]) > 0 else None,
                   exposed_pad=part.manifest.get("has_exposed_pad"))


def check_package(component: Component, part: DatasheetPart | None, catalog: StockRecord | None,
                  aliases: dict[str, str], report: Report):
    if component.package is None:
        report.add("BOM_PACKAGE_MISSING", "incomplete", component.ref, "Declare the planned package")
        return
    evidence = []
    if part is not None:
        evidence.append((phase0_package(part), part.source("spec/pcb_spec.json")))
    elif not component.evidence:
        report.add("BOM_PACKAGE_SOURCE", "incomplete", component.ref, "Provide independent package evidence if Phase 0 has no entry")
    if catalog is not None and catalog.package is not None:
        # Inventory records may legitimately omit package evidence; that is not a missing source package.
        evidence.append((catalog.package, catalog.source))
    expected = component.package
    expected_key = package_key(expected.name)
    reference = expected.model_dump()
    for package, source in evidence:
        if package is None:
            report.add("BOM_PACKAGE_MISSING", "incomplete", component.ref, "Source does not identify the package", source)
            continue
        observed_key = package_key(package.name)
        if aliases.get(expected_key, expected_key) != aliases.get(observed_key, observed_key):
            report.add("BOM_PACKAGE_NAME", "error", component.ref,
                       f"Planned package {expected.name} differs from {package.name}", source)
        for field in ("pin_count", "pitch_mm", "exposed_pad"):
            observed = getattr(package, field)
            reference_value = reference[field]
            if observed is not None and reference_value is not None and observed != reference_value:
                report.add("BOM_PACKAGE_GEOMETRY", "error", component.ref,
                           f"{field}: expected {reference_value}, source reports {observed}", source)
            if observed is not None and reference_value is None:
                reference[field] = observed
    for field in ("pin_count", "pitch_mm", "exposed_pad"):
        if getattr(expected, field) is not None and evidence and all(package is None or getattr(package, field) is None for package, _ in evidence):
            report.add("BOM_PACKAGE_DETAIL", "incomplete", component.ref, f"No independent source confirms {field}")


def stock_view(record: StockRecord | None, demand: int, as_of: datetime, max_age: timedelta):
    if record is None:
        return {"status": "missing", "demand": demand, "available": None, "shortfall": None}, None
    expires = record.captured_at + max_age
    status = "ok"
    if record.captured_at > as_of:
        status = "future"
    elif expires <= as_of:
        status = "stale"
    elif record.available is None:
        status = "unknown"
    elif record.available == 0 and demand:
        status = "out_of_stock"
    elif record.available < demand:
        status = "shortage"
    shortfall = max(0, demand - record.available) if status in {"ok", "out_of_stock", "shortage"} else None
    view = {"status": status, "demand": demand, "available": record.available, "shortfall": shortfall,
            "source": record.source, "captured_at": utc(record.captured_at), "expires_at": utc(expires),
            "mpn": record.mpn, "library": record.library}
    return view, expires


def identity_issue(component: Component, catalog: StockRecord) -> tuple[str, str] | None:
    # A datasheet variant label may carry package qualifiers, so accept either it or the MPN.
    expected = [component.mpn]
    if component.variant:
        expected.append(component.variant)
    if not any(same_identity(item, catalog.mpn) for item in expected):
        return "BOM_MPN", f"{catalog.lcsc_id} has MPN {catalog.mpn}, expected {component.mpn}"
    if component.manufacturer and catalog.manufacturer and not same_identity(component.manufacturer, catalog.manufacturer):
        return "BOM_MANUFACTURER", f"Catalog manufacturer is {catalog.manufacturer}"
    return None


def run_bom(spec: NetlistSpec, snapshot: StockSnapshot, procurement: Procurement, fees: FeePolicy, as_of: datetime,
            phase0: Phase0, report: Report, comparison: dict | None = None):
    records = {(item.channel, item.lcsc_id): item for item in snapshot.records if item.environment == "production"}
    other_environments = defaultdict(set)
    for item in snapshot.records:
        if item.environment != "production":
            other_environments[item.channel, item.lcsc_id].add(item.environment)
    policy_ok = fees.effective_date <= as_of.astimezone(timezone(timedelta(hours=8))).date()
    rates = getattr(fees, procurement.smt_mode)
    aliases = alias_map(procurement, report)
    max_age = timedelta(hours=procurement.max_stock_age_hours)
    groups = defaultdict(list)
    excluded = []
    refs = Counter(component.ref for component in spec.components)
    for ref, count in refs.items():
        if count > 1:
            report.add("BOM_REF_DUPLICATE", "error", ref, "Duplicate designator")
    for component in spec.components:
        if component.lcsc_id is not None and not CODE_PATTERN.fullmatch(component.lcsc_id):
            report.add("BOM_CODE_FORMAT", "error", component.ref, "Expected C followed by digits")
        if component.assembly == "dnp":
            excluded.append(component.ref)
            continue
        if component.assembly in REQUIRED_CHANNEL and component.lcsc_id is None:
            report.add("BOM_CODE_MISSING", "incomplete", component.ref, "Declare the supplier C number")
        if component.lcsc_id is None or not CODE_PATTERN.fullmatch(component.lcsc_id):
            check_package(component, phase0.resolve(component), None, aliases, report)
            continue
        groups[component.lcsc_id].append(component)

    rows = []
    windows = []
    subtotal = Decimal(0)
    pending_fees = []
    for code, parts in sorted(groups.items()):
        required = Counter(REQUIRED_CHANNEL[part.assembly] for part in parts if part.assembly in REQUIRED_CHANNEL)
        total = sum(required.values()) * procurement.boards
        row = {"lcsc_id": code, "refs": sorted(part.ref for part in parts), "channels": {}, "feeder_fee": None,
               "smt_refs": sorted(part.ref for part in parts if part.assembly == "jlc_smt")}
        variants = {(part.variant or part.mpn).casefold() for part in parts}
        if len(variants) > 1:
            report.add("BOM_CODE_CONFLICT", "error", code, "The same C number is used for different MPNs")
        for part in parts:
            selected = records.get((REQUIRED_CHANNEL.get(part.assembly), code))
            check_package(part, phase0.resolve(part), selected, aliases, report)
        for channel in CHANNELS:
            reserve = procurement.reserve.get(channel, {}).get(code, 0)
            count = required[channel] * procurement.boards + reserve if required[channel] else total
            record = records.get((channel, code))
            view, expires = stock_view(record, count, as_of, max_age)
            ignored = other_environments.get((channel, code))
            if ignored:
                view["ignored_environments"] = sorted(ignored)
                if record is None:
                    view["status"] = "unverified" if "unverified" in ignored else "sandbox_only"
            view["required"] = bool(required[channel])
            row["channels"][channel] = view
            channel_parts = [part for part in parts if REQUIRED_CHANNEL.get(part.assembly) == channel] or parts
            if record is not None:
                for part in channel_parts:
                    issue = identity_issue(part, record)
                    if issue is not None:
                        view.update(status="identity_mismatch", shortfall=None)
                        report.add(issue[0], "error" if required[channel] else "warning", part.ref, issue[1], record.source)
            if not required[channel]:
                if reserve:
                    report.add("BOM_RESERVE_UNUSED", "warning", f"{channel}/{code}", "Reserve applies only to the selected supply channel")
                continue
            if expires is not None:
                windows.append(expires)
            status = view["status"]
            if status not in {"ok", "identity_mismatch"}:
                severity = "error" if status in {"out_of_stock", "shortage"} else "incomplete"
                message = f"Stock status: {status}; required {count}, observed {view['available']}"
                if status in {"sandbox_only", "unverified"}:
                    message = f"Production inventory evidence is missing; ignored {', '.join(sorted(ignored))} records"
                report.add(f"BOM_STOCK_{status.upper()}", severity, f"{channel}/{code}",
                           message, view.get("source", "stock_snapshot.json"))
        if required["jlc_cn"]:
            selected = records.get(("jlc_cn", code))
            tier = selected.library if selected else None
            if (tier is None or len(variants) > 1 or not policy_ok
                    or row["channels"]["jlc_cn"]["status"] in {"stale", "future", "identity_mismatch"}):
                pending_fees.append(code)
                report.add("BOM_FEE_PENDING", "incomplete", code, "Feeder fee requires a current matching SMT class and effective tariff",
                           selected.source if selected else fees.source)
            else:
                fee = rates[tier]
                row["feeder_fee"] = str(fee)
                subtotal += fee
        rows.append(row)

    unidentified = sorted(component.ref for component in spec.components if component.assembly == "jlc_smt"
                          and (component.lcsc_id is None or not CODE_PATTERN.fullmatch(component.lcsc_id)))
    summary = {"currency": fees.currency, "mode": procurement.smt_mode, "known_subtotal": str(subtotal),
               "pending_lcsc_ids": pending_fees, "unidentified_smt_refs": unidentified,
               "complete": not (pending_fees or unidentified), "source": fees.source,
               "effective_date": fees.effective_date.isoformat()}
    if comparison is not None:
        summary["comparison"] = compare_fees(summary, comparison, report)
    return report.result(inventory_environment="production", as_of=utc(as_of),
                         valid_until=utc(min(windows)) if windows else None, boards=procurement.boards,
                         rows=rows, dnp_refs=sorted(excluded), fees=summary)


def compare_fees(current: dict, prior: dict, report: Report) -> dict:
    if prior.get("schema_version") != "1.0" or prior.get("tool") != "lcsc-bom-audit":
        raise ValueError("--compare-to must be a Phase 1 BOM audit report")
    if prior.get("inventory_environment") != "production":
        return {"status": "incomparable", "reason": "Rerun the earlier audit with production inventory evidence"}
    before = prior["fees"]
    common_policy = report.inputs["fee_policy.json"] == prior["inputs_sha256"].get("fee_policy.json")
    if not common_policy or any(before[key] != current[key] for key in ("currency", "mode")):
        return {"status": "incomparable", "reason": "Use the same SMT mode, currency, and fee policy for both drafts"}
    if not before["complete"] or not current["complete"]:
        return {"status": "incomplete", "reason": "Both drafts require complete fee estimates"}
    delta = Decimal(current["known_subtotal"]) - Decimal(before["known_subtotal"])
    return {"status": "comparable", "delta": str(delta), "currency": current["currency"]}
