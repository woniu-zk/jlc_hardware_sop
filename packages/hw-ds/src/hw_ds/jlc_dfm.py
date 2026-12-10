"""Deterministic, versioned JLCPCB (嘉立创) DFM capability rules engine.

Subagents extract strictly physical facts from the manufacturer datasheet into
``PcbSpec.dfm_facts`` (and note lists); this module deterministically compares
those physical facts against a dated JLCPCB manufacturing capability baseline so
DFM alerts never rely on stale or hallucinated LLM memory.
"""

from __future__ import annotations

import re

from hw_ds.schemas import PcbSpec, note_to_text

JLC_CAPABILITY_VERSION = "2026-Q4"

# Dated JLCPCB capability baseline (standard 2/4-layer & SMT defaults)
JLC_STD_MIN_VIA_DRILL_MM = 0.30
JLC_ADV_MIN_VIA_DRILL_MM = 0.20
JLC_MIN_NPTH_DRILL_MM = 0.50
JLC_STD_STENCIL_UM = 120.0
JLC_STENCIL_DIFF_ALERT_UM = 20.0
JLC_FINE_PITCH_THRESHOLD_MM = 0.40

_VIA_DRILL_RE = re.compile(r"(?:Ø|ø|dia\.?|drill|via)[^\d]{0,12}(\d+(?:\.\d+)?)\s*mm", re.IGNORECASE)
_STENCIL_UM_RE = re.compile(r"(?:stencil|钢网|t\s*=)[^\d]{0,16}(\d+(?:\.\d+)?)\s*(?:µm|μm|um)", re.IGNORECASE)
_MSL_RE = re.compile(r"\bMSL\s*[-:]?\s*([1-6][aA]?)\b", re.IGNORECASE)
_PITCH_NUM_RE = re.compile(r"(\d+(?:\.\d+)?)")


def _tag(msg: str) -> str:
    return f"[JLC-{JLC_CAPABILITY_VERSION}] {msg}"


def evaluate_jlc_dfm(pcb: PcbSpec) -> list[str]:
    """Deterministically derive JLCPCB DFM alerts from datasheet physical facts."""
    alerts: list[str] = []
    facts = pcb.dfm_facts

    # Gather text corpus from datasheet-derived note fields as conservative fallback
    via_text = " ".join(note_to_text(x) for x in pcb.thermal_and_via_requirements)
    stencil_text = " ".join(note_to_text(x) for x in pcb.stencil_and_solder_mask_notes)
    solder_text = " ".join(note_to_text(x) for x in pcb.soldering_and_msl_notes)
    cutout_text = " ".join(note_to_text(x) for x in pcb.pcb_cutouts_and_holes)
    keepout_text = " ".join(note_to_text(x) for x in pcb.keepout_and_mechanical_clearance)

    # 1. Via drill & via-in-pad (盘中孔 / 树脂塞孔)
    min_via = facts.min_via_drill_mm if facts is not None else None
    has_vip = facts.has_via_in_pad if facts is not None else False
    if min_via is None and via_text:
        drills = [float(m.group(1)) for m in _VIA_DRILL_RE.finditer(via_text)]
        if drills:
            min_via = min(drills)
    if not has_vip and via_text:
        if any(k in via_text.lower() for k in ("via-in-pad", "via in pad", "thermal pad", "盘中孔", "热焊盘")):
            has_vip = True

    if min_via is not None and min_via <= JLC_ADV_MIN_VIA_DRILL_MM:
        if has_vip:
            alerts.append(
                _tag(
                    f"热焊盘/盘中孔钻径 Ø{min_via:.2f}mm ≤ {JLC_ADV_MIN_VIA_DRILL_MM:.2f}mm："
                    "嘉立创 2/4 层标准免费工艺最小过孔为 Ø0.30mm 且不含免费树脂塞孔，"
                    "盘中孔需确认加价盘中孔工艺（或改用 6 层免费盘中孔 / 适当放宽至 Ø0.30mm 并做背面阻焊盖油防漏锡）。"
                )
            )
        else:
            alerts.append(
                _tag(
                    f"过孔钻径 Ø{min_via:.2f}mm 小于嘉立创标准免费线宽孔径（Ø{JLC_STD_MIN_VIA_DRILL_MM:.2f}mm），"
                    "投板前请确认选配小孔径加价工艺或调整至 Ø0.30mm。"
                )
            )
    elif min_via is not None and min_via < JLC_STD_MIN_VIA_DRILL_MM:
        alerts.append(
            _tag(
                f"过孔钻径 Ø{min_via:.2f}mm < 标准免费 Ø{JLC_STD_MIN_VIA_DRILL_MM:.2f}mm，请核对嘉立创对应层数工艺费用。"
            )
        )

    # 2. NPTH / Acoustic hole minimum drill
    min_npth = facts.min_npth_drill_mm if facts is not None else None
    if min_npth is not None and min_npth < JLC_MIN_NPTH_DRILL_MM:
        alerts.append(
            _tag(
                f"非金属化孔/声孔 Ø{min_npth:.2f}mm < 嘉立创标准 NPTH 最小钻径 Ø{JLC_MIN_NPTH_DRILL_MM:.2f}mm，"
                "需确认按 PTH 无铜环/工艺孔加工或与原厂确认 PCB 实际开孔直径（注意区分器件本体孔与 PCB 开孔）。"
            )
        )

    # 3. Stencil thickness conflict vs JLCPCB 120µm standard
    stencil_um = facts.recommended_stencil_um if facts is not None else None
    if stencil_um is None and stencil_text:
        m = _STENCIL_UM_RE.search(stencil_text)
        if m:
            stencil_um = float(m.group(1))
    if stencil_um is not None and abs(stencil_um - JLC_STD_STENCIL_UM) >= JLC_STENCIL_DIFF_ALERT_UM:
        alerts.append(
            _tag(
                f"原厂推荐钢网厚度 {stencil_um:.0f}µm 与嘉立创 SMT 整板默认 {JLC_STD_STENCIL_UM:.0f}µm 存在差异："
                "请评估局部阶梯钢网、调整开口面积比或核对整板细间距器件锡量平衡。"
            )
        )

    # 4. No-wash / ultrasonic cleaning ban (MEMS mic, barometer, etc.)
    no_wash = facts.no_wash_or_ultrasonic_ban if facts is not None else False
    if not no_wash:
        combined_clean = f"{solder_text} {cutout_text}".lower()
        if any(k in combined_clean for k in ("no-wash", "no wash", "ultrasonic", "禁洗", "免洗", "超声波")):
            no_wash = True
    if no_wash:
        alerts.append(
            _tag(
                "器件禁止水洗/超声波清洗（含声孔或敏感腔体）：嘉立创 SMT 下单须备注免洗焊膏工艺并禁止板级超声波清洗。"
            )
        )

    # 5. MSL >= 3 baking / floor life control
    msl_raw = (facts.msl_level if facts is not None else "") or ""
    if not msl_raw and solder_text:
        m = _MSL_RE.search(solder_text)
        if m:
            msl_raw = f"MSL {m.group(1)}"
    m_msl = _MSL_RE.search(msl_raw)
    if m_msl:
        lvl_str = m_msl.group(1).upper()
        lvl_num = int(lvl_str[0])
        if lvl_num >= 3:
            alerts.append(
                _tag(
                    f"器件湿敏等级 {msl_raw.strip()}（≥ MSL 3）：SMT 贴片前须确认防潮袋密封状态及车间寿命，超期须按 IPC/JEDEC J-STD-033 烘烤。"
                )
            )

    # 6. Fine-pitch solder mask bridge / stencil aperture risk
    if pcb.pitch_mm:
        pm = _PITCH_NUM_RE.search(pcb.pitch_mm)
        if pm:
            pitch_val = float(pm.group(1))
            if 0 < pitch_val <= JLC_FINE_PITCH_THRESHOLD_MM:
                alerts.append(
                    _tag(
                        f"细间距引脚 pitch={pitch_val:.2f}mm ≤ {JLC_FINE_PITCH_THRESHOLD_MM:.2f}mm："
                        "嘉立创阻焊桥最小能力受限（绿油约 0.08–0.10mm，黑/白油更宽），请检查相邻焊盘间是否掉桥并控制钢网内缩防连锡。"
                    )
                )

    # 7. Board-edge overhang & antenna keepout
    if facts is not None and facts.board_edge_overhang:
        alerts.append(
            _tag("器件存在板边伸出结构：拼板/V-Cut/邮票孔设计须预留避让槽并核对 SMT 轨道夹边净空。")
        )
    if (facts is not None and facts.antenna_keepout_required) or (
        "antenna" in keepout_text.lower() or "天线" in keepout_text
    ):
        alerts.append(
            _tag("板载天线全层净空要求：天线区域所有铜层禁止铺铜/走线且优先伸出板边，投板前核对铺铜挖空区。")
        )

    return alerts


def merge_jlc_dfm_alerts(pcb: PcbSpec) -> list[str]:
    """Merge deterministic JLCPCB DFM alerts with any datasheet-sourced alerts (deduplicated)."""
    computed = evaluate_jlc_dfm(pcb)
    merged: list[str] = list(computed)
    seen = {a.strip().lower() for a in merged}
    for existing in pcb.jlc_dfm_alerts:
        norm = existing.strip().lower()
        if norm and norm not in seen:
            merged.append(existing.strip())
            seen.add(norm)
    return merged
