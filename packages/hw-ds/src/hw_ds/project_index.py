"""Project-level dual inverted index (by_designator / by_lcsc_id), drift gate & 4 board-level summary tables."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from hw_ds import SCHEMA_VERSION
from hw_ds.renderer import _md_table, _write_json_lf, _write_text_lf, split_designators
from hw_ds.schemas import format_provenance
from hw_ds.validator import verify_part_sync


def _load_json_if_exists(path: Path) -> Any:
    if path.exists() and path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def _raw_note_text(item: Any) -> str:
    if isinstance(item, dict):
        txt = str(item.get("text", "") or "").strip()
        sp = item.get("source_page")
        loc = str(item.get("source_location", "") or "").strip()
        prov = format_provenance(sp if isinstance(sp, int) else None, loc)
        return f"{txt} ({prov})" if prov else txt
    return str(item)


def build_project_index(out_dir: Path) -> dict[str, Any]:
    """Aggregate all verified, hash-consistent v3.0 parts into project_index.json and bom_hardware_summary.md."""
    out_dir = out_dir.resolve()
    batch_plan = _load_json_if_exists(out_dir / "batch_plan.json") or {}
    missing_datasheets: list[dict[str, Any]] = list(batch_plan.get("missing_datasheets", []))

    parts_index: dict[str, dict[str, Any]] = {}
    failed_or_unverified: list[dict[str, Any]] = []
    failed_slugs: set[str] = set()
    by_designator: dict[str, dict[str, Any]] = {}
    by_lcsc_id: dict[str, dict[str, Any]] = {}
    critical_alerts: list[dict[str, Any]] = []

    # Data accumulators for the 4 board-level tables
    conflict_rows: list[list[str]] = []
    power_rows: list[list[str]] = []
    power_sequences: list[str] = []
    bus_rows: list[list[str]] = []
    pcb_rows: list[list[str]] = []

    for sub in sorted(out_dir.iterdir(), key=lambda p: p.name.lower()):
        if not sub.is_dir():
            continue
        manifest_path = sub / "manifest.json"
        if not manifest_path.exists():
            continue

        slug = sub.name
        manifest = _load_json_if_exists(manifest_path) or {}
        audit = _load_json_if_exists(sub / "spec" / "audit.json") or {}
        if not isinstance(manifest, dict):
            manifest = {}
        if not isinstance(audit, dict):
            audit = {}

        if manifest.get("status") != "verified":
            failed_slugs.add(slug)
            last_errs = audit.get("last_errors") or manifest.get("last_errors") or []
            err_codes = list(manifest.get("error_codes") or [])
            if not err_codes:
                err_codes = sorted({e.get("code", "") for e in last_errs if isinstance(e, dict) and e.get("code")})
            failed_or_unverified.append(
                {
                    "part_slug": slug,
                    "part_dir": str(sub),
                    "part_number": manifest.get("part_number", slug),
                    "designator": manifest.get("designator_hint", ""),
                    "lcsc_id": manifest.get("lcsc_id", ""),
                    "status": manifest.get("status", "unverified"),
                    "attempts": manifest.get("attempts", 0),
                    "error_codes": err_codes,
                    "last_errors": last_errs,
                }
            )
            continue

        # Dual-track SHA-256 anti-drift hard gate
        sync_res = verify_part_sync(sub)
        if not sync_res.ok:
            failed_slugs.add(slug)
            src_hint = str(
                manifest.get("source_filename")
                or audit.get("source_filename")
                or "<source_pdf>"
            )
            failed_or_unverified.append(
                {
                    "part_slug": slug,
                    "part_dir": str(sub),
                    "part_number": manifest.get("part_number", slug),
                    "designator": manifest.get("designator_hint", ""),
                    "lcsc_id": manifest.get("lcsc_id", ""),
                    "status": "stale_guides",
                    "attempts": 0,
                    "error_codes": ["STALE_GUIDES"],
                    "drift_files": sync_res.drift_files,
                    "fix_command": f"hw-ds sync {sub} --source {src_hint}",
                    "last_errors": [],
                }
            )
            continue

        part_number = manifest.get("part_number", slug)
        lcsc_id = str(manifest.get("lcsc_id", "") or "").strip()
        designators = list(manifest.get("designators") or [])
        if not designators and manifest.get("designator_hint"):
            designators = split_designators(str(manifest["designator_hint"]))
        des_display = ", ".join(designators) if designators else slug
        guides_dir_rel = f"{slug}/guides"

        sch = _load_json_if_exists(sub / "spec" / "schematic_spec.json") or {}
        pcb = _load_json_if_exists(sub / "spec" / "pcb_spec.json") or {}

        source_conflicts = list(audit.get("source_conflicts") or [])
        jlc_dfm_alerts = list(audit.get("jlc_dfm_alerts") or [])
        critical_warnings = list(audit.get("critical_warnings") or [])
        counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}

        entry_summary = {
            "part_slug": slug,
            "part_dir": str(sub),
            "guides_dir": guides_dir_rel,
            "part_number": part_number,
            "manufacturer": manifest.get("manufacturer", ""),
            "designator_hint": manifest.get("designator_hint", ""),
            "designators": designators,
            "lcsc_id": lcsc_id,
            "selected_variant": manifest.get("selected_variant", ""),
            "device_class": manifest.get("device_class", ""),
            "package_or_connector": manifest.get("package_or_connector", ""),
            "pin_count": manifest.get("pin_count", 0),
            "has_exposed_pad": bool(manifest.get("has_exposed_pad", False)),
            "has_critical_dfm": bool(manifest.get("has_critical_dfm", False)),
            "status": manifest.get("status", "verified"),
            "warning_count": int(counts.get("warnings", len(critical_warnings))),
            "conflict_count": int(counts.get("conflicts", len(source_conflicts))),
            "jlc_dfm_alert_count": int(counts.get("jlc_dfm_alerts", len(jlc_dfm_alerts))),
            "figures_count": int(counts.get("figures", 0)),
        }
        parts_index[slug] = entry_summary

        for d in designators:
            by_designator[d] = {
                "part_slug": slug,
                "part_dir": str(sub),
                "guides_dir": guides_dir_rel,
                "part_number": part_number,
                "lcsc_id": lcsc_id,
                "package_or_connector": manifest.get("package_or_connector", ""),
                "device_class": manifest.get("device_class", ""),
                "status": "verified",
            }

        if lcsc_id:
            by_lcsc_id[lcsc_id] = {
                "part_slug": slug,
                "part_dir": str(sub),
                "guides_dir": guides_dir_rel,
                "part_number": part_number,
                "designators": designators,
                "package_or_connector": manifest.get("package_or_connector", ""),
                "device_class": manifest.get("device_class", ""),
                "status": "verified",
            }

        # 1. Conflicts & Alerts (from spec/audit.json)
        for c in source_conflicts:
            critical_alerts.append(
                {
                    "type": "source_conflict",
                    "conflict_type": c.get("conflict_type", "datasheet_internal"),
                    "designator": des_display,
                    "part_number": part_number,
                    "lcsc_id": lcsc_id,
                    "topic": c.get("topic", ""),
                    "detail": f"{c.get('location_a', '')} vs {c.get('location_b', '')} -> {c.get('resolution', '')}",
                }
            )
            conflict_rows.append(
                [
                    des_display,
                    part_number,
                    c.get("conflict_type", ""),
                    c.get("topic", ""),
                    c.get("location_a", ""),
                    c.get("location_b", ""),
                    c.get("resolution", ""),
                ]
            )

        for alert in jlc_dfm_alerts:
            critical_alerts.append(
                {
                    "type": "jlc_dfm_alert",
                    "designator": des_display,
                    "part_number": part_number,
                    "lcsc_id": lcsc_id,
                    "detail": alert,
                }
            )

        for w in critical_warnings:
            if w.get("code") in (
                "W01_UNINSPECTED_CAD_PAGE",
                "W02_MISSING_LAND_PATTERN",
                "W05_MULTI_VARIANT_AMBIGUITY",
                "W06_PIN_NUMBER_GAP",
            ):
                critical_alerts.append(
                    {
                        "type": "warning",
                        "code": w.get("code", ""),
                        "designator": des_display,
                        "part_number": part_number,
                        "lcsc_id": lcsc_id,
                        "detail": w.get("message", ""),
                    }
                )

        # 2. Power Rails & Sequencing (from spec/schematic_spec.json)
        for rail in sch.get("power_rails", []):
            power_rows.append(
                [
                    des_display,
                    part_number,
                    rail.get("rail_name", ""),
                    rail.get("voltage_min", ""),
                    rail.get("voltage_typ", ""),
                    rail.get("voltage_max", ""),
                    rail.get("abs_max", ""),
                    rail.get("max_current", ""),
                    rail.get("decoupling_requirement", ""),
                ]
            )
        for seq in sch.get("power_sequence", []):
            power_sequences.append(f"**{des_display} ({part_number})**: {_raw_note_text(seq)}")

        # 3. Shared Buses & Interfaces
        for iface in sch.get("interfaces", []):
            sigs = ", ".join(iface.get("signals", []))
            bus_rows.append(
                [
                    des_display,
                    part_number,
                    iface.get("interface_name", ""),
                    sigs,
                    iface.get("logic_voltage", ""),
                    iface.get("max_frequency_or_rate", ""),
                    iface.get("address_or_id_config", ""),
                    iface.get("pull_up_down_or_termination", ""),
                ]
            )

        # 4. PCB Mechanical / EasyEDA Verify / JLC DFM (from spec/pcb_spec.json + spec/audit.json)
        cutouts = "; ".join(_raw_note_text(x) for x in pcb.get("pcb_cutouts_and_holes", []))
        keepout_thermal = "; ".join(
            [_raw_note_text(x) for x in pcb.get("keepout_and_mechanical_clearance", [])]
            + [_raw_note_text(x) for x in pcb.get("thermal_and_via_requirements", [])]
        )
        lceda_checks = "; ".join(_raw_note_text(x) for x in pcb.get("lceda_footprint_verify_points", []))
        dfm_alerts_list = jlc_dfm_alerts or pcb.get("jlc_dfm_alerts") or []
        dfm_msl = "; ".join(
            [str(x) for x in dfm_alerts_list]
            + [_raw_note_text(x) for x in pcb.get("soldering_and_msl_notes", [])]
        )
        view_str = f"Pinout: {pcb.get('pinout_view', 'unspecified')} / Land: {pcb.get('land_pattern_view', 'unspecified')}"
        pcb_rows.append(
            [
                des_display,
                part_number,
                pcb.get("package_or_connector_type", manifest.get("package_or_connector", "")),
                view_str,
                cutouts or "-",
                keepout_thermal or "-",
                lceda_checks or "-",
                dfm_msl or "-",
            ]
        )

    # Catch any planned parts from batch_plan.json that were never verified and have no manifest
    for grp in batch_plan.get("groups", []):
        for p in grp.get("parts", []):
            pslug = str(p.get("part_slug", "") or "").strip()
            if pslug and pslug not in parts_index and pslug not in failed_slugs:
                failed_slugs.add(pslug)
                failed_or_unverified.append(
                    {
                        "part_slug": pslug,
                        "part_dir": p.get("output_dir", str(out_dir / pslug)),
                        "part_number": p.get("model", pslug),
                        "designator": p.get("designator", ""),
                        "lcsc_id": p.get("lcsc_id", ""),
                        "status": "unverified_incomplete",
                        "attempts": 0,
                        "error_codes": [],
                        "last_errors": [],
                    }
                )

    stale_parts = [f for f in failed_or_unverified if f.get("status") == "stale_guides"]
    other_failed = [f for f in failed_or_unverified if f.get("status") != "stale_guides"]

    index_data = {
        "schema_version": SCHEMA_VERSION,
        "out_dir": str(out_dir),
        "stats": {
            "verified_parts": len(parts_index),
            "failed_or_unverified_count": len(failed_or_unverified),
            "stale_guides_count": len(stale_parts),
            "missing_datasheets_count": len(missing_datasheets),
            "total_designators": len(by_designator),
            "total_lcsc_ids": len(by_lcsc_id),
            "critical_alerts_count": len(critical_alerts),
        },
        "parts": parts_index,
        "by_designator": by_designator,
        "by_lcsc_id": by_lcsc_id,
        "missing_datasheets": missing_datasheets,
        "failed_or_unverified": failed_or_unverified,
        "critical_alerts": critical_alerts,
    }
    _write_json_lf(out_dir / "project_index.json", index_data)

    # Render bom_hardware_summary.md with the 4 board-level tables
    md: list[str] = [
        "# Board-Level Hardware Design Summary (全板硬件设计总表)",
        "",
        (
            f"- **Verified Parts**: `{len(parts_index)}` | **Failed / Unverified**: `{len(failed_or_unverified)}` "
            f"(Stale Guides: `{len(stale_parts)}`) | **Mapped Designators**: `{len(by_designator)}` | "
            f"**LCSC IDs**: `{len(by_lcsc_id)}` | **Missing Datasheets**: `{len(missing_datasheets)}` | "
            f"**Critical Alerts**: `{len(critical_alerts)}`"
        ),
        "",
    ]

    # Table 1: Red-line Alerts, Stale Guides, Failed/Unverified, Source Conflicts & Missing Datasheets
    md.append("## 1. 红线冲突、双轨漂移、校验未通过与缺失手册置顶区 (Critical Conflicts, Stale Guides & Missing Datasheets)")
    md.append("")
    if stale_parts:
        md.append("> [!CAUTION]")
        md.append(
            f"> 检测到 **{len(stale_parts)}** 颗器件发生双轨哈希漂移（`stale_guides`），已被硬拦截禁止进入已验证索引！"
            "严禁直接使用过期或被篡改的 `guides/`，请先执行 `hw-ds sync` 严格复查 E01–E12 并刷新哈希："
        )
        md.append("")
        stale_rows = [
            [
                f.get("designator", "") or f.get("part_slug", ""),
                f.get("lcsc_id", ""),
                f.get("part_number", ""),
                ", ".join(f"{d.get('file', '')} ({d.get('reason', '')})" for d in f.get("drift_files", [])) or "-",
                f"`{f.get('fix_command', '')}`",
            ]
            for f in stale_parts
        ]
        md.append(_md_table(["Designator", "LCSC ID", "Part", "Drifted Files", "Fix Command"], stale_rows))
        md.append("")

    if other_failed:
        md.append("> [!CAUTION]")
        md.append(f"> 共发现 **{len(other_failed)}** 颗器件校验失败或尚未完成（已保留 `_work/` 供排障，严禁忽略）：")
        md.append("")
        fail_rows = [
            [
                f.get("designator", "") or f.get("part_slug", ""),
                f.get("lcsc_id", ""),
                f.get("part_number", ""),
                f.get("status", ""),
                str(f.get("attempts", 0)),
                ", ".join(f.get("error_codes", [])) or "-",
            ]
            for f in other_failed
        ]
        md.append(_md_table(["Designator", "LCSC ID", "Part", "Status", "Attempts", "Error Codes"], fail_rows))
        md.append("")

    if missing_datasheets:
        md.append("> [!WARNING]")
        md.append(f"> 共发现 **{len(missing_datasheets)}** 颗器件缺失原厂 PDF 手册，在立创EDA Pro 放置器件前请手动补充原厂规格书或核对实物！")
        md.append("")
        miss_rows = [
            [
                m.get("designator", ""),
                m.get("lcsc_id", ""),
                m.get("model", ""),
                m.get("role", ""),
                m.get("error", ""),
            ]
            for m in missing_datasheets
        ]
        md.append(_md_table(["Designator", "LCSC ID", "Model", "Role", "Error"], miss_rows))
        md.append("")
    else:
        md.append("- 无缺失手册记录。")
        md.append("")

    if conflict_rows:
        md.append("### 数据冲突汇总 (`bom_vs_datasheet` / `datasheet_internal` / `lceda_lib_vs_datasheet`)")
        md.append("")
        md.append(
            _md_table(
                ["Designator", "Part", "Conflict Type", "Topic", "Source A", "Source B", "Resolution"],
                conflict_rows,
            )
        )
        md.append("")
    else:
        md.append("- 无数据源冲突记录。")
        md.append("")

    # Table 2: Board Power Rails, Sequencing & Current Budget
    md.append("## 2. 全板电源域、上电时序与峰值电流预算表 (Power Rails & Current Budget)")
    md.append("")
    if power_rows:
        md.append(
            _md_table(
                ["Designator", "Part", "Rail", "Min", "Typ", "Max", "Abs Max", "Max Current", "Decoupling"],
                power_rows,
            )
        )
        md.append("")
    else:
        md.append("- 暂无供电轨记录。")
        md.append("")
    if power_sequences:
        md.append("### 上电/掉电时序要求")
        md.append("")
        for seq in power_sequences:
            md.append(f"- {seq}")
        md.append("")

    # Table 3: Shared Bus Address & Logic Level Matrix
    md.append("## 3. 全板共享总线（I2C / SPI / UART / I2S）地址与电平域矩阵 (Bus & Address Matrix)")
    md.append("")
    if bus_rows:
        md.append(
            _md_table(
                ["Designator", "Part", "Interface", "Signals", "Logic Voltage", "Max Rate", "Address / ID", "Pull-up / Termination"],
                bus_rows,
            )
        )
        md.append("")
    else:
        md.append("- 暂无共享总线记录。")
        md.append("")

    # Table 4: Board PCB Mechanical Constraints, EasyEDA Pro Footprint Checks & JLC DFM
    md.append("## 4. 全板特殊 PCB 机械约束、立创封装复核项与嘉立创 DFM 工艺汇总表 (PCB / EasyEDA Pro / JLC DFM)")
    md.append("")
    if pcb_rows:
        md.append(
            _md_table(
                [
                    "Designator",
                    "Part",
                    "Package",
                    "View (Pinout / Land)",
                    "PCB Cutouts & Holes",
                    "Keepout & Thermal Vias",
                    "EasyEDA Pro Footprint Verify",
                    "JLC DFM & MSL Alerts",
                ],
                pcb_rows,
            )
        )
        md.append("")
    else:
        md.append("- 暂无 PCB 工艺记录。")
        md.append("")

    _write_text_lf(out_dir / "bom_hardware_summary.md", "\n".join(md) + "\n")
    return index_data
