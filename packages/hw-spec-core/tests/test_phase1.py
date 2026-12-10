import hashlib
import json
import os
import shutil
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from hw_spec_core import gate, snapshot
from hw_spec_core.bom import identity_issue
from hw_spec_core.cli import bom_main, lint_main
from hw_spec_core.models import Component, NetlistSpec, PcbConstraints, StockRecord
from hw_spec_core.report import read_json, utc, write_json

EXTRACTED_PATHS = [parent / "extracted" for parent in Path(__file__).resolve().parents[3:5]]
DEFAULT_EXTRACTED = next((path for path in EXTRACTED_PATHS if (path / "project_index.json").is_file()), EXTRACTED_PATHS[0])
EXTRACTED = Path(os.environ.get("HW_SPEC_EXTRACTED", DEFAULT_EXTRACTED)).resolve()
MCU = "U4_ESP32-S3-WROOM-1-N16R8"
CHARGER = "U2_TP4056-42-ESOP8"
SOURCE = "fixture engineering evidence"


def pin(ref, number):
    return {"ref": ref, "pin": str(number)}


def fact(number, role="passive", disposition="either"):
    return {"pin": str(number), "role": role, "disposition": disposition, "source": SOURCE}


def component(ref, *pins, **changes):
    return {"ref": ref, "mpn": ref, "assembly": "self_supplied", "package": {"name": "Fixture"},
            "evidence": SOURCE, "pinout": list(pins), **changes}


def net(name, *pins, kind="signal"):
    return {"name": name, "kind": kind, "pins": list(pins)}


def voltage(low, high):
    return {"min_v": low, "max_v": high}


def current(continuous, peak):
    return {"continuous_ma": continuous, "peak_ma": peak, "source": SOURCE}


def driver(ref, number, high=3.0, max_v=3.6):
    return {"pin": pin(ref, number), "vol_max_v": 0.4, "voh_min_v": high,
            "output_range": voltage(0, max_v), "source": SOURCE}


def receiver(ref, number, high=2.0, max_v=3.6):
    return {"pin": pin(ref, number), "vil_max_v": 0.8, "vih_min_v": high,
            "input_range": voltage(-0.3, max_v), "source": SOURCE}


def pull(ref, target):
    return {"ref": ref, "to_net": target, "source": SOURCE}


@pytest.fixture
def design():
    spec = {"schema_version": "1.0", "components": [
        component("J1", fact(1), fact(2, "ground", "ground")),
        component("U1", fact("VDD", "power", "supply"), fact("GND", "ground", "ground"), fact("BOOT", "input"),
                  fact("A", "bidirectional"), fact("T", "output"), fact("NC", "nc", "nc")),
        component("U2", fact("A", "input"), fact("B", "output")),
        component("U3", fact("IN", "input")),
        component("R1", fact(1), fact(2), kind="resistor", resistance_ohm=10000),
        component("C1", fact(1), fact(2), kind="capacitor", capacitance_nf=100,
                  lcsc_id="C100", mpn="CAP100N", assembly="jlc_smt", package={"name": "0603", "pin_count": 2}),
        component("C2", fact(1), fact(2), kind="capacitor", capacitance_nf=100,
                  lcsc_id="C100", mpn="CAP100N", assembly="jlc_smt", package={"name": "0603", "pin_count": 2}),
    ], "nets": [
        net("3V3", pin("J1", 1), pin("U1", "VDD"), pin("R1", 2), pin("C1", 1), pin("C2", 1), kind="power"),
        net("GND", pin("J1", 2), pin("U1", "GND"), pin("C1", 2), pin("C2", 2), kind="ground"),
        net("BOOT", pin("U1", "BOOT"), pin("R1", 1)),
        net("LOGIC_3V3", pin("U1", "T"), pin("U2", "A")),
        net("LOGIC_1V8", pin("U2", "B"), pin("U3", "IN")),
    ], "nc": [pin("U1", "A"), pin("U1", "NC")], "modes": ["normal", "standby"],
        "rails": [{"net": "3V3", "ground_net": "GND", "voltage": voltage(3.1, 3.5), "provider": pin("J1", 1),
                   "capacity": current(100, 180), "source": SOURCE}],
        "loads": [{"pin": pin("U1", "VDD"), "operating": voltage(3.0, 3.6), "source": SOURCE,
                   "current_by_mode": {"normal": current(80, 150), "standby": current(10, 40)}}],
        "signals": [{"net": "LOGIC_3V3", "kind": "push_pull", "drivers": [driver("U1", "T")],
                     "receivers": [receiver("U2", "A")], "source": SOURCE},
                    {"net": "LOGIC_1V8", "kind": "push_pull", "drivers": [driver("U2", "B", 1.65, 1.95)],
                     "receivers": [receiver("U3", "IN", 1.3, 2.0)], "source": SOURCE}],
        "pulls": [pull("R1", "3V3")], "boot_straps": [{"pin": pin("U1", "BOOT"), "expected": "high", "source": SOURCE}],
        "pinmux": [{"pin": pin("U1", "T"), "mode": "normal", "function": "UART_TX", "allowed_functions": ["UART_TX", "GPIO"], "source": SOURCE},
                   {"pin": pin("U1", "T"), "mode": "standby", "function": "GPIO", "allowed_functions": ["UART_TX", "GPIO"], "source": SOURCE}],
        "decoupling": [{"pins": [pin("U1", "VDD")], "return_net": "GND", "min_count": 2, "min_nf": 90,
                        "max_nf": 110, "capacitors": ["C1", "C2"], "source": SOURCE}],
    }
    pcb = {"schema_version": "1.0", "constraints": [{"kind": "decoupling", "refs": ["C1", "C2"],
           "pins": [pin("U1", "VDD")], "max_distance_mm": 3, "source": SOURCE}]}
    return spec, pcb


def save_design(project, design):
    spec, pcb = design
    write_json(project / "netlist_spec.json", spec)
    write_json(project / "pcb_constraints.json", pcb)
    (project / "arch_plan.md").write_text("# Fixture architecture\n", encoding="utf-8")


def run_lint(project, extracted=None):
    args = ["check", "--project", str(project)]
    if extracted:
        args += ["--extracted", str(extracted)]
    status = lint_main(args)
    return status, read_json(project / "spec_lint_report.json")[0]


def codes(report):
    return {diagnostic["code"] for diagnostic in report["diagnostics"]}


def test_lint_ready(tmp_path, design):
    save_design(tmp_path, design)
    status, report = run_lint(tmp_path)
    assert status == 0, report["diagnostics"]
    assert report["status"] == "ready"


def test_lint_faults(tmp_path, design):
    spec, pcb = design
    spec["loads"][0]["current_by_mode"]["normal"] = current(101, 200)
    spec["signals"][1]["drivers"][0] = driver("U2", "B", 1.2, 3.6)
    spec["boot_straps"][0]["expected"] = "low"
    spec["nets"][2]["pins"].append(pin("U1", "NC"))
    spec["pinmux"][1]["mode"] = "normal"
    spec["components"][-1]["assembly"] = "dnp"
    pcb["constraints"].append({"kind": "keepout", "refs": ["U99"], "details": "test", "source": SOURCE})
    save_design(tmp_path, design)
    status, report = run_lint(tmp_path)
    assert status == 1
    assert {"PWR_CONTINUOUS", "PWR_PEAK", "LOGIC_HIGH", "LOGIC_OVERVOLTAGE", "BOOT_LEVEL_CONFLICT", "NC_CONNECTED",
            "NC_MUST_FLOAT", "MUX_CONFLICT", "DEC_CAP_NOT_FITTED", "DEC_COUNT", "PCB_REF_UNKNOWN"} <= codes(report)


def add_i2c(spec, segment, address):
    controller, device = f"HOST{segment}", f"DEV{segment}"
    spec["components"] += [component(controller, fact("D", "bidirectional"), fact("C", "output")),
                           component(device, fact("D", "bidirectional"), fact("C", "input"), fact("ADDR", "input"))]
    spec["nets"][1]["pins"].append(pin(device, "ADDR"))
    for line in ("D", "C"):
        net_name, ref = f"{segment}_{line}", f"RP{segment}{line}"
        spec["components"].append(component(ref, fact(1), fact(2), kind="resistor", resistance_ohm=4700))
        spec["nets"][0]["pins"].append(pin(ref, 2))
        spec["nets"].append(net(net_name, pin(controller, line), pin(device, line), pin(ref, 1)))
        drivers = [driver(controller, line), driver(device, line)] if line == "D" else [driver(controller, line)]
        receivers = [receiver(device, line), receiver(controller, line)] if line == "D" else [receiver(device, line)]
        spec["signals"].append({"kind": "open_drain", "net": net_name, "drivers": drivers, "receivers": receivers,
                                "pullups": [pull(ref, "3V3")], "source": SOURCE})
    spec.setdefault("i2c_segments", []).append({"name": segment, "sda": f"{segment}_D", "scl": f"{segment}_C", "source": SOURCE,
        "devices": [{"ref": device, "sda_pin": "D", "scl_pin": "C", "address": address, "source": SOURCE,
                     "address_options": [{"address": address, "straps": [{"pin": "ADDR", "level": "low", "source": SOURCE}], "source": SOURCE},
                                         {"address": address + 1, "straps": [{"pin": "ADDR", "level": "high", "source": SOURCE}], "source": SOURCE}]}]})


def test_i2c_segments_and_simultaneous_paths(tmp_path, design):
    spec, _ = design
    for segment, address in [("a", 0x40), ("b", 0x44), ("c", 0x40)]:
        add_i2c(spec, segment, address)
    spec["i2c_links"] = [{"segments": ["a", "b"], "modes": ["normal"], "source": SOURCE},
                         {"segments": ["b", "c"], "modes": ["standby"], "source": SOURCE}]
    save_design(tmp_path, design)
    status, report = run_lint(tmp_path)
    assert status == 0, report["diagnostics"]
    spec["i2c_links"][1]["modes"].append("normal")
    spec["i2c_segments"][0]["devices"][0]["address"] = 0x41
    save_design(tmp_path, design)
    status, report = run_lint(tmp_path)
    assert status == 1
    assert {"I2C_ADDRESS_CONFLICT", "I2C_ADDRESS_MISMATCH"} <= codes(report)
    assert [d["location"] for d in report["diagnostics"] if d["code"] == "I2C_ADDRESS_CONFLICT"] == ["normal/a+b+c"]


def bom_data(project, as_of, *, jlc=100, lcsc=500, age=1, pkg="0603", library="extended"):
    records = [{"channel": channel, "lcsc_id": "C100", "mpn": "CAP100N", "package": {"name": pkg, "pin_count": 2},
                "available": amount, "captured_at": utc(as_of - timedelta(hours=age)),
                "source": f"https://example.test/{channel}", "environment": "production"}
               for channel, amount in [("lcsc", lcsc), ("jlc_cn", jlc)]]
    records[1]["library"] = library
    write_json(project / "stock_snapshot.json", {"schema_version": "1.0", "records": records})
    write_json(project / "procurement.json", {"schema_version": "1.0", "boards": 10, "reserve": {"jlc_cn": {"C100": 3}}})
    write_json(project / "fee_policy.json", {"schema_version": "1.0", "currency": "CNY", "effective_date": "2025-01-01",
               "source": SOURCE, "economic": {"basic": 0, "preferred_extended": 0, "extended": 20},
               "standard": {"basic": 8, "preferred_extended": 8, "extended": 8}})


def run_bom(project, now, *extra):
    status = bom_main(["audit", "--project", str(project), "--as-of", utc(now), *extra])
    return status, read_json(project / "bom_audit_report.json")[0]


def prepare_g1(project, *evidence):
    assert lint_main(["gate", "prepare", "--project", str(project), *evidence]) == 0
    return read_json(project / gate.REVIEW_REQUEST)[0]["review_id"]


def test_bom_channels_fee_dedup_comparison_and_replay(tmp_path, design):
    now = datetime(2026, 6, 1, tzinfo=UTC)
    save_design(tmp_path, design)
    bom_data(tmp_path, now)
    status, ready = run_bom(tmp_path, now)
    assert status == 0, ready["diagnostics"]
    assert ready == run_bom(tmp_path, now)[1]
    assert ready["rows"][0]["channels"]["jlc_cn"]["demand"] == 23
    assert ready["fees"]["known_subtotal"] == "20"
    prior = tmp_path / "prior.json"
    shutil.copyfile(tmp_path / "bom_audit_report.json", prior)
    bom_data(tmp_path, now, jlc=0, library="preferred_extended", pkg="0402")
    status, blocked = run_bom(tmp_path, now, "--compare-to", str(prior))
    assert status == 1 and {"BOM_STOCK_OUT_OF_STOCK", "BOM_PACKAGE_NAME"} <= codes(blocked)
    assert blocked["rows"][0]["channels"]["lcsc"]["status"] == "ok"
    assert blocked["fees"]["comparison"]["delta"] == "-20"
    bom_data(tmp_path, now, age=24)
    assert "BOM_STOCK_STALE" in codes(run_bom(tmp_path, now)[1])


def test_gate_binds_files_and_enforces_stock_expiry(tmp_path, design):
    now = datetime.now(UTC)
    cli_args = ["--project", str(tmp_path)]
    save_design(tmp_path, design)
    assert run_lint(tmp_path)[0] == 0
    bom_data(tmp_path, now)
    assert run_bom(tmp_path, now)[0] == 0
    assert lint_main(["gate", "verify", *cli_args]) == 1
    record = ["gate", "record", *cli_args, "--reviewer", "Fixture reviewer", "--review-id"]
    assert lint_main([*record, "unprepared"]) == 1
    review_id = prepare_g1(tmp_path)
    assert not (tmp_path / gate.APPROVAL).exists()
    assert lint_main(["gate", "verify", *cli_args]) == 1
    assert lint_main([*record, review_id]) == 0
    assert lint_main(["gate", "verify", *cli_args]) == 0
    with pytest.raises(gate.GateBlocked, match="expired"):
        gate.verify(tmp_path, now + timedelta(hours=24))
    original = (tmp_path / "stock_snapshot.json").read_bytes()
    bom_data(tmp_path, now, jlc=0)
    assert lint_main(["gate", "verify", *cli_args]) == 1
    (tmp_path / "stock_snapshot.json").write_bytes(original)
    (tmp_path / "arch_plan.md").write_text("Changed", encoding="utf-8")
    assert lint_main(["gate", "verify", *cli_args]) == 1
    (tmp_path / "netlist_spec.json").write_text("{}", encoding="utf-8")
    assert lint_main([*record, review_id]) == 1


def test_gate_legacy_approval_requires_new_review_and_is_preserved(tmp_path, design):
    now = datetime.now(UTC)
    save_design(tmp_path, design)
    bom_data(tmp_path, now)
    assert run_lint(tmp_path)[0] == run_bom(tmp_path, now)[0] == 0
    review_id = prepare_g1(tmp_path)
    request = read_json(tmp_path / gate.REVIEW_REQUEST)[0]
    legacy = {"schema_version": "1.0", "decision": "approved", "reviewer": "Old fixture reviewer",
              "reviewed_at": utc(now), "files_sha256": request["files_sha256"], "valid_until": request["valid_until"]}
    write_json(tmp_path / gate.APPROVAL, legacy)
    args = ["--project", str(tmp_path)]
    assert lint_main(["gate", "verify", *args]) == 1
    assert lint_main(["gate", "record", *args, "--reviewer", "New fixture reviewer", "--review-id", review_id]) == 0
    archives = list(tmp_path.glob("g1_review_legacy_*.json"))
    assert len(archives) == 1 and read_json(archives[0])[0] == legacy
    assert lint_main(["gate", "verify", *args]) == 0


def test_phase0_module_missing_evidence_and_portable_index(tmp_path, design):
    moved = tmp_path / "relocated"
    moved.mkdir()
    for name in (MCU, "D2_SS34"):
        shutil.copytree(EXTRACTED / name, moved / name)
    shutil.copyfile(EXTRACTED / "project_index.json", moved / "project_index.json")
    spec, _ = design
    spec["components"].append({"ref": "D2", "mpn": "SS34", "assembly": "self_supplied", "package": {"name": "DO-214AC / SMA"}})
    spec["nets"].append(net("AUX", pin("D2", "K")))
    spec["nets"][1]["pins"].append(pin("D2", "A"))
    save_design(tmp_path, design)
    status, ready = run_lint(tmp_path, moved)
    assert status == 0, ready["diagnostics"]
    assert "extracted/D2_SS34/spec/pins.json" in ready["inputs_sha256"]

    spec["components"].append({"ref": "U41", "mpn": "ESP32-S3-WROOM-1-N16R8", "lcsc_id": "C2913202",
                               "assembly": "self_supplied"})
    spec["nc"].append(pin("U41", 41))
    save_design(tmp_path, design)
    status, blocked = run_lint(tmp_path, moved)
    assert status == 1
    assert {"NC_MUST_CONNECT", "PWR_PIN_INTENT", "SRC_INTENT_UNREVIEWED"} <= codes(blocked)
    assert f"extracted/{MCU}/spec/pins.json" in blocked["inputs_sha256"]
    spec["components"][-1]["variant"] = "ESP32-S3-WROOM-1-N4"
    save_design(tmp_path, design)
    assert "SRC_VARIANT" in codes(run_lint(tmp_path, moved)[1])


def test_microphone_aperture_note_does_not_require_a_second_pcb_hole(tmp_path):
    design = ({"schema_version": "1.0",
               "components": [{"ref": "MK1", "mpn": "SPU0410LR5H-QB", "assembly": "self_supplied"}],
               "nets": [], "nc": []}, {"schema_version": "1.0", "constraints": []})
    save_design(tmp_path, design)
    status, report = run_lint(tmp_path, EXTRACTED)
    assert status == 1
    cutouts = [item for item in report["source_requirements"] if item["kind"] == "cutout"]
    assert len(cutouts) == 2
    assert next(item for item in cutouts if "NOT PCB HOLE" in item["target"])["status"] == "not_applicable"
    assert next(item for item in cutouts if "PCB ACOUSTIC PORT" in item["target"])["status"] == "missing"


@pytest.fixture
def esp32_design():
    # Minimal module bring-up fixture using the actual Phase 0 ESP32 variant and pins.
    # Its supplier row is synthetic and must not be used for a real stock decision.
    mpn, code = "ESP32-S3-WROOM-1-N16R8", "C2913202"
    package = read_json(EXTRACTED / MCU / "spec/pcb_spec.json")[0]["package_or_connector_type"]
    source = f"extracted/{MCU}/spec/schematic_spec.json#p28"
    specs = [
        {"ref": "U4", "mpn": mpn, "variant": mpn, "lcsc_id": code, "assembly": "jlc_smt", "package": {"name": package},
         "pinout": [fact(3, "input", "connect"), fact(27, "bidirectional", "either")]},
        component("Jfixture", fact(1), fact(2)),
        component("Rfixture", fact(1), fact(2), kind="resistor", resistance_ohm=10000),
        component("Cbulk", fact(1), fact(2), kind="capacitor", capacitance_nf=22_000),
        component("Cbypass", fact(1), fact(2), kind="capacitor", capacitance_nf=100),
        component("Cen", fact(1), fact(2), kind="capacitor", capacitance_nf=1_000),
    ]
    power = net("3V3", pin("Jfixture", 1), pin("U4", 2), pin("Rfixture", 2), pin("Cbulk", 1), pin("Cbypass", 1), kind="power")
    ground = net("GND", pin("Jfixture", 2), pin("U4", 1), pin("U4", 40), pin("U4", 41), pin("Cbulk", 2),
                 pin("Cbypass", 2), pin("Cen", 2), kind="ground")
    reset = net("EN", pin("U4", 3), pin("Rfixture", 1), pin("Cen", 1))
    spec = {"schema_version": "1.0", "components": specs, "nets": [power, ground, reset],
            "nc": [pin("U4", num) for num in range(4, 40)],
            "pin_usage": [{"pin": pin("U4", 41), "state": "enabled", "source": source}],
            "rails": [{"net": "3V3", "ground_net": "GND", "voltage": voltage(3.1, 3.5), "provider": pin("Jfixture", 1),
                       "capacity": current(500, 600), "source": SOURCE}],
            "loads": [{"pin": pin("U4", 2), "operating": voltage(3.0, 3.6), "source": source,
                       "current_by_mode": {"normal": current(250, 500)}}],
            "pulls": [pull("Rfixture", "3V3")],
            "boot_straps": [{"pin": pin("U4", 27), "expected": "high", "internal_pull": "high", "source": source},
                            {"pin": pin("U4", 16), "expected": "low", "internal_pull": "low", "source": source}],
            "decoupling": [{"pins": [pin("U4", 2)], "return_net": "GND", "min_count": 1, "min_nf": value,
                            "max_nf": value, "capacitors": [ref], "purpose": purpose, "source": source}
                           for ref, value, purpose in (("Cbulk", 22_000, "bulk"), ("Cbypass", 100, "high_frequency"))]}
    pcb = {"schema_version": "1.0", "constraints": [{"kind": "decoupling", "refs": ["Cbulk", "Cbypass"],
           "pins": [pin("U4", 2)], "max_distance_mm": 3, "source": source}, {
               "kind": "antenna_keepout", "refs": ["U4"], "source": f"extracted/{MCU}/spec/pcb_spec.json#p33",
               "antenna_keepout": {"anchor": "module_antenna", "width_mm": 18, "depth_mm": 6,
                                   "all_copper_layers": True, "exclude_components_and_metal": True}}]}
    return spec, pcb


def review_esp32_optional_modes(project, design):
    save_design(project, design)
    status, lint = run_lint(project, EXTRACTED)
    assert status == 1
    spec, _ = design
    for item in lint["source_requirements"]:
        if item["kind"] == "i2c" or item["target"].startswith("GPIO3 JTAG selection"):
            reason = ("Module bring-up fixture has no I2C" if item["kind"] == "i2c"
                      else "Fixture uses the variant's default USB JTAG eFuse configuration")
            spec.setdefault("reviewed_not_applicable", []).append({"ref": "U4", "topic": item["topic"], "reason": reason,
                "source": item["source"], "requirement_id": item["id"]})
    save_design(project, design)


def test_esp32_module_phase1_handoff(tmp_path, esp32_design):
    review_esp32_optional_modes(tmp_path, esp32_design)
    status, lint = run_lint(tmp_path, EXTRACTED)
    assert status == 0, lint["diagnostics"]
    now = datetime.now(UTC)
    bom_data(tmp_path, now)
    spec, _ = esp32_design
    mcu = spec["components"][0]
    write_json(tmp_path / "stock_snapshot.json", {"schema_version": "1.0", "records": [{"channel": "jlc_cn", "lcsc_id": mcu["lcsc_id"],
               "mpn": mcu["mpn"], "available": 50, "package": mcu["package"], "library": "extended", "environment": "production",
               "captured_at": utc(now - timedelta(minutes=5)), "source": "https://example.test/fixture"}]})
    args = ["--extracted", str(EXTRACTED), "--project", str(tmp_path)]
    status, bom = run_bom(tmp_path, now, "--extracted", str(EXTRACTED))
    assert status == 0, bom["diagnostics"]
    assert lint["inputs_sha256"]["netlist_spec.json"] == bom["inputs_sha256"]["netlist_spec.json"]
    review_id = prepare_g1(tmp_path, "--extracted", str(EXTRACTED))
    assert not (tmp_path / gate.APPROVAL).exists()
    architecture = tmp_path / "arch_plan.md"
    original = architecture.read_bytes()
    architecture.write_text("# Different architecture\n", encoding="utf-8")
    record = ["gate", "record", *args, "--reviewer", "Fixture reviewer", "--review-id"]
    assert lint_main([*record, review_id]) == 1
    updated_id = prepare_g1(tmp_path, "--extracted", str(EXTRACTED))
    assert updated_id != review_id
    assert lint_main([*record, review_id]) == 1
    assert not (tmp_path / gate.APPROVAL).exists()
    architecture.write_bytes(original)
    assert prepare_g1(tmp_path, "--extracted", str(EXTRACTED)) == review_id
    assert lint_main([*record, review_id]) == 0
    assert lint_main(["gate", "verify", *args]) == 0


@pytest.mark.parametrize(("fault", "target", "expected"), [
    ("boot", "GPIO0 reset sampling (pin 27)", "missing"),
    ("wrong_pin", "GPIO0 reset sampling (pin 27)", "conflict"),
    ("decoupling", "3V3 pin 2 high-frequency decoupling", "missing"),
    ("cutout", "18 × 6 mm module antenna region", "missing"),
    ("narrow_keepout", "18 × 6 mm module antenna region", "conflict"),
])
def test_esp32_source_obligations_are_independent(tmp_path, esp32_design, fault, target, expected):
    review_esp32_optional_modes(tmp_path, esp32_design)
    status, baseline = run_lint(tmp_path, EXTRACTED)
    assert status == 0, baseline["diagnostics"]
    spec, pcb = esp32_design
    requirement = next(item for item in baseline["source_requirements"] if item["target"] == target)
    assert requirement["status"] == "passed"

    if fault in {"boot", "wrong_pin"}:
        spec["boot_straps"] = [item for item in spec["boot_straps"] if item["pin"] != pin("U4", 27)]
        if fault == "wrong_pin":
            spec["boot_straps"][0]["requirement_ids"] = [requirement["id"]]
    elif fault == "decoupling":
        spec["components"] = [item for item in spec["components"] if item["ref"] != "Cbypass"]
        spec["decoupling"] = [item for item in spec["decoupling"] if item["purpose"] != "high_frequency"]
        for node in spec["nets"]:
            node["pins"] = [item for item in node["pins"] if item["ref"] != "Cbypass"]
        pcb["constraints"][0]["refs"].remove("Cbypass")
    elif fault == "cutout":
        pcb["constraints"][1] = {"kind": "cutout", "refs": ["U4"], "details": "Mechanical opening", "source": SOURCE}
    elif fault == "narrow_keepout":
        pcb["constraints"][1]["antenna_keepout"]["depth_mm"] = 5

    save_design(tmp_path, esp32_design)
    status, report = run_lint(tmp_path, EXTRACTED)
    assert status == 1
    result = next(item for item in report["source_requirements"] if item["id"] == requirement["id"])
    assert result["status"] == expected
    assert {item["location"] for item in report["diagnostics"]} >= {requirement["id"]}
    assert sum(item["status"] == "passed" for item in report["source_requirements"]) >= 3


def charger_design(state):
    source = f"extracted/{CHARGER}/spec/pins.json#p6"
    components = [
        {"ref": "U2", "mpn": "TP4056-42-ESOP8", "lcsc_id": "C16581", "assembly": "self_supplied",
         "pinout": [{"pin": "2", "role": "other", "disposition": "signal", "source": source}]},
        component("JUSB", fact(1), fact(2)), component("JBAT", fact(1), fact(2)),
        component("RPROG", fact(1), fact(2), kind="resistor", resistance_ohm=1200),
    ]
    ground = net("GND", pin("JUSB", 2), pin("JBAT", 2), pin("U2", 1), pin("U2", 3),
                 pin("U2", "EP"), pin("RPROG", 2), kind="ground")
    vcc = net("VBUS", pin("JUSB", 1), pin("U2", 4), pin("U2", 8), kind="power")
    battery = net("VBAT", pin("U2", 5), pin("JBAT", 1), kind="power")
    spec = {"schema_version": "1.0", "components": components, "nc": [],
            "nets": [ground, vcc, battery, net("PROG", pin("U2", 2), pin("RPROG", 1))],
            "pin_usage": [{"pin": pin("U2", number), "state": "unused", "source": source} for number in (1, 8)],
            "rails": [{"net": node, "ground_net": "GND", "voltage": bounds, "provider": provider,
                       "capacity": current(1000, 1000), "source": source}
                      for node, bounds, provider in (("VBUS", voltage(4.75, 5.25), pin("JUSB", 1)),
                                                     ("VBAT", voltage(3.0, 4.2), pin("U2", 5)))],
            "loads": [{"pin": pin("U2", 4), "operating": voltage(4.0, 8.0),
                       "current_by_mode": {"normal": current(500, 600)}, "source": source}],
            "decoupling": []}
    pcb = {"schema_version": "1.0", "constraints": []}
    for node, number in ((vcc, 4), (battery, 5)):
        caps = []
        for value in (10_000, 100):
            ref = f"C{number}_{value}"
            caps.append(ref)
            components.append(component(ref, fact(1), fact(2), capacitance_nf=value, kind="capacitor"))
            node["pins"].append(pin(ref, 1))
            ground["pins"].append(pin(ref, 2))
        spec["decoupling"].append({"pins": [pin("U2", number)], "return_net": "GND", "min_count": 2,
                                   "min_nf": 100, "max_nf": 10_000, "capacitors": caps, "source": source})
        pcb["constraints"].append({"kind": "decoupling", "refs": caps, "pins": [pin("U2", number)],
                                   "max_distance_mm": 3, "source": source})
    for number in (6, 7):
        if state != "undeclared":
            usage = "unused" if state in {"unused", "floating"} else "enabled"
            spec["pin_usage"].append({"pin": pin("U2", number), "state": usage, "source": source})
        if state == "unused":
            ground["pins"].append(pin("U2", number))
        elif state == "floating":
            spec["nc"].append(pin("U2", number))
        else:
            led, resistor = f"D{number}", f"R{number}"
            components.extend([component(led, fact("A"), fact("K")),
                               component(resistor, fact(1), fact(2), kind="resistor", resistance_ohm=1000)])
            vcc["pins"].append(pin(resistor, 1))
            spec["nets"].extend([net(f"LED{number}_ANODE", pin(resistor, 2), pin(led, "A")),
                                 net(f"LED{number}_CATHODE", pin(led, "K"), pin("U2", number))])
    return spec, pcb


@pytest.mark.parametrize(("state", "expected"), [
    ("enabled", None), ("unused", None), ("floating", "NC_MUST_CONNECT"), ("undeclared", "PIN_USAGE_MISSING"),
])
def test_real_charger_status_pin_usage(tmp_path, state, expected):
    design = charger_design(state)
    save_design(tmp_path, design)
    status, report = run_lint(tmp_path, EXTRACTED)
    assert status == 1
    spec, _ = design
    requirements = {item["pins"][0]: item["id"] for item in report["source_requirements"]
                    if item["kind"] == "decoupling"}
    assert requirements.keys() == {"4", "5"}
    for rule in spec["decoupling"]:
        rule["requirement_ids"] = [requirements[rule["pins"][0]["pin"]]]
    save_design(tmp_path, design)
    status, report = run_lint(tmp_path, EXTRACTED)
    assert all(item["status"] == "passed" for item in report["source_requirements"])
    if expected is None:
        assert status == 0, report["diagnostics"]
    else:
        assert status == 1
        assert {(item["location"], item["code"]) for item in report["diagnostics"]} == {
            ("U2.6", expected), ("U2.7", expected)}


def test_real_mcu_bom_ignores_nonproduction_inventory(tmp_path, esp32_design):
    spec, _ = esp32_design
    mcu = spec["components"][0]
    mcu["assembly"] = "lcsc_purchase"
    save_design(tmp_path, esp32_design)
    now = datetime.now(UTC)
    bom_data(tmp_path, now)
    record = {"channel": "lcsc", "lcsc_id": mcu["lcsc_id"], "mpn": mcu["mpn"], "package": mcu["package"],
              "captured_at": utc(now)}
    sandbox = {**record, "available": 100, "environment": "sandbox", "source": "https://sandbox-api.lcsc.com/test"}
    production = {**record, "available": 0, "environment": "production", "source": "https://example.test/fixture"}
    legacy = {**record, "available": 100, "source": "https://example.test/legacy"}
    snapshot_path = tmp_path / "stock_snapshot.json"
    for records, code, availability in [
        ([sandbox, production], "BOM_STOCK_OUT_OF_STOCK", 0),
        ([sandbox], "BOM_STOCK_SANDBOX_ONLY", None),
        ([legacy], "BOM_STOCK_UNVERIFIED", None),
    ]:
        write_json(snapshot_path, {"schema_version": "1.0", "records": records})
        status, report = run_bom(tmp_path, now, "--extracted", str(EXTRACTED))
        assert status == 1 and code in codes(report)
        assert report["rows"][0]["channels"]["lcsc"]["available"] == availability
    write_json(snapshot_path, {"schema_version": "1.0", "records": [sandbox, {**production, "available": 20}]})
    status, report = run_bom(tmp_path, now, "--extracted", str(EXTRACTED))
    assert status == 0, report["diagnostics"]
    assert report["inventory_environment"] == "production"
    assert report["rows"][0]["channels"]["lcsc"]["available"] == 20
    write_json(snapshot_path, {"schema_version": "1.0", "records": [{**sandbox, "environment": "production"}]})
    assert bom_main(["audit", "--project", str(tmp_path), "--as-of", utc(now)]) == 2


def test_snapshot_csv_and_signed_api_refresh(tmp_path, monkeypatch):
    csv = tmp_path / "stock.csv"
    csv.write_text("channel,lcsc_id,mpn,available,captured_at,source,library,environment\n"
                   "jlc_cn,C100,CAP,5,2026-06-01T00:00:00Z,https://example.test/jlc,basic,production\n"
                   "lcsc,C100,CAP,7,2026-06-01T00:00:00Z,https://example.test/lcsc,,production\n"
                   "lcsc,C100,CAP,8,2026-06-01T00:00:00Z,https://example.test/historical,,\n", encoding="utf-8")
    out = tmp_path / "stock.json"
    assert bom_main(["import-stock", "--csv", str(csv), "--out", str(out)]) == 0
    monkeypatch.setenv("LCSC_API_KEY", "fixture-key")
    monkeypatch.setenv("LCSC_API_SECRET", "fixture-secret")

    class Response:
        def open(self, request, *, timeout):
            params = urlsplit(request.full_url)
            headers = dict(request.header_items())
            assert params.hostname == "sandbox-api.lcsc.com" and "keyword=C100" in params.query
            value = f"key=fixture-key&nonce={headers['Nonce']}&secret=fixture-secret&timestamp={headers['Timestamp']}&{params.query}"
            assert headers["Signature"] == hashlib.sha256(value.encode()).hexdigest()
            assert "fixture-secret" not in request.full_url and timeout == 15
            from io import StringIO
            return StringIO(json.dumps({"code": 200, "success": True, "result": {"productCount": 1, "products": [
                {"productCode": "C100", "productModel": "CAP", "stockNumber": 21, "encapStandard": "0603"}]}}))

    monkeypatch.setattr(snapshot, "build_opener", lambda *args: Response())
    args = ["refresh-lcsc", "--code", "C100", "--environment", "sandbox", "--out", str(out)]
    assert bom_main(args) == 0
    data, before = read_json(out)
    assert [(row["channel"], row["environment"], row["available"]) for row in data["records"]] == [
        ("jlc_cn", "production", 5), ("lcsc", "production", 7), ("lcsc", "unverified", 8), ("lcsc", "sandbox", 21)]
    monkeypatch.delenv("LCSC_API_KEY")
    assert bom_main(args) == 2
    assert read_json(out)[1] == before


def lcsc_public_payload(code, stock, mpn="CAP100N"):
    return {"code": 200, "result": {"productCode": code, "productModel": mpn,
                                    "brandNameEn": "Fixture", "encapStandard": "0603", "stockNumber": stock}}


def jlc_public_payload(code, stock, library="expand", preferred=False, mpn="CAP100N"):
    return {"code": 200, "data": {"componentPageInfo": {"list": [
        {"componentCode": code, "componentModelEn": mpn, "stockCount": stock,
         "componentLibraryType": library, "preferredComponentFlag": preferred}]}}}


def test_public_stock_refresh_both_channels(tmp_path, monkeypatch):
    stocks = {"lcsc": 500, "jlc": 100}

    def fake(url, payload=None):
        if "wmsc.lcsc.com" in url:
            return lcsc_public_payload(parse_qs(urlsplit(url).query)["productCode"][0], stocks["lcsc"])
        return jlc_public_payload(payload["keyword"], stocks["jlc"])

    monkeypatch.setattr(snapshot, "fetch_json", fake)
    out = tmp_path / "stock.json"
    assert bom_main(["refresh-lcsc-public", "--code", "C100", "--out", str(out)]) == 0
    assert bom_main(["refresh-jlc-public", "--code", "C100", "--out", str(out)]) == 0
    data, _ = read_json(out)
    records = {(row["channel"], row["environment"]): row for row in data["records"]}
    assert set(records) == {("lcsc", "production"), ("jlc_cn", "production")}
    assert records["lcsc", "production"]["available"] == 500
    assert records["lcsc", "production"]["mpn"] == "CAP100N"
    assert records["lcsc", "production"]["library"] is None
    assert records["jlc_cn", "production"]["available"] == 100
    assert records["jlc_cn", "production"]["library"] == "extended"
    assert records["jlc_cn", "production"]["source"].startswith("https://jlcpcb.com/")

    stocks.update(lcsc=600, jlc=200)
    assert bom_main(["refresh-lcsc-public", "--code", "C100", "--out", str(out)]) == 0
    assert bom_main(["refresh-jlc-public", "--code", "C100", "--out", str(out)]) == 0
    data, _ = read_json(out)
    assert len(data["records"]) == 2
    assert {row["available"] for row in data["records"]} == {600, 200}


@pytest.mark.parametrize(("library_type", "preferred", "expected"), [
    ("base", False, "basic"), ("expand", False, "extended"), ("expand", True, "preferred_extended"),
])
def test_jlc_library_mapping(monkeypatch, library_type, preferred, expected):
    monkeypatch.setattr(snapshot, "fetch_json",
                        lambda url, payload=None: jlc_public_payload("C100", 1, library_type, preferred))
    assert snapshot.jlc_smt_record("C100", datetime.now(UTC)).library == expected


def test_jlc_unknown_library_class(monkeypatch):
    monkeypatch.setattr(snapshot, "fetch_json", lambda url, payload=None: jlc_public_payload("C100", 1, "mystery"))
    with pytest.raises(ValueError, match="library class"):
        snapshot.jlc_smt_record("C100", datetime.now(UTC))


def test_public_refresh_requires_exact_code(tmp_path, monkeypatch):
    out = tmp_path / "stock.json"
    monkeypatch.setattr(snapshot, "fetch_json", lambda url, payload=None: {"code": 200, "result": None})
    assert bom_main(["refresh-lcsc-public", "--code", "C100", "--out", str(out)]) == 2
    assert not out.exists()
    monkeypatch.setattr(snapshot, "fetch_json", lambda url, payload=None: jlc_public_payload("C999", 1))
    assert bom_main(["refresh-jlc-public", "--code", "C100", "--out", str(out)]) == 2
    assert not out.exists()


def test_public_refresh_parallel_preserves_order(tmp_path, monkeypatch):
    def fake(url, payload=None):
        code = parse_qs(urlsplit(url).query)["productCode"][0]
        time.sleep(0.02 if code == "C100" else 0)
        return lcsc_public_payload(code, 10)

    monkeypatch.setattr(snapshot, "fetch_json", fake)
    out = tmp_path / "stock.json"
    args = ["refresh-lcsc-public", "--code", "C300", "--code", "C100", "--code", "C200", "--out", str(out)]
    assert bom_main(args) == 0
    data, _ = read_json(out)
    assert [row["lcsc_id"] for row in data["records"]] == ["C100", "C200", "C300"]


def test_public_refresh_failure_writes_nothing(tmp_path, monkeypatch):
    def fake(url, payload=None):
        code = parse_qs(urlsplit(url).query)["productCode"][0]
        if code == "C200":
            raise ValueError("boom")
        return lcsc_public_payload(code, 10)

    monkeypatch.setattr(snapshot, "fetch_json", fake)
    out = tmp_path / "stock.json"
    assert bom_main(["refresh-lcsc-public", "--code", "C100", "--code", "C200", "--out", str(out)]) == 2
    assert not out.exists()


def test_identity_accepts_variant():
    component = Component(ref="U9", mpn="ES7210", variant="ES7210 (QFN-32)", assembly="jlc_smt")
    catalog = StockRecord(channel="jlc_cn", lcsc_id="C365743", mpn="ES7210", captured_at=datetime.now(UTC),
                          source="https://example.test/C365743", environment="production")
    assert identity_issue(component, catalog) is None


def test_bom_ready_with_public_records(tmp_path, design, monkeypatch):
    initial = datetime.now(UTC)
    save_design(tmp_path, design)
    bom_data(tmp_path, initial)

    def fake(url, payload=None):
        if "wmsc.lcsc.com" in url:
            return lcsc_public_payload(parse_qs(urlsplit(url).query)["productCode"][0], 500)
        return jlc_public_payload(payload["keyword"], 100)

    monkeypatch.setattr(snapshot, "fetch_json", fake)
    out = tmp_path / "stock_snapshot.json"
    netlist = str(tmp_path / "netlist_spec.json")
    assert bom_main(["refresh-lcsc-public", "--netlist", netlist, "--out", str(out)]) == 0
    assert bom_main(["refresh-jlc-public", "--netlist", netlist, "--out", str(out)]) == 0
    status, report = run_bom(tmp_path, datetime.now(UTC) + timedelta(seconds=1))
    assert status == 0, report["diagnostics"]
    assert report["fees"]["complete"] is True
    assert report["fees"]["known_subtotal"] == "20"
    assert not {"BOM_PACKAGE_MISSING", "BOM_PACKAGE_DETAIL"} & codes(report)


def test_esp32_mcu_public_refresh(tmp_path, esp32_design, monkeypatch):
    initial = datetime.now(UTC)
    save_design(tmp_path, esp32_design)
    bom_data(tmp_path, initial)
    code = "C2913202"

    def fake(url, payload=None):
        if "wmsc.lcsc.com" in url:
            return lcsc_public_payload(code, 300, "ESP32-S3-WROOM-1-N16R8")
        return jlc_public_payload(payload["keyword"], 100, mpn="ESP32-S3-WROOM-1-N16R8")

    monkeypatch.setattr(snapshot, "fetch_json", fake)
    out = tmp_path / "stock_snapshot.json"
    netlist = str(tmp_path / "netlist_spec.json")
    assert bom_main(["refresh-lcsc-public", "--netlist", netlist, "--out", str(out)]) == 0
    assert bom_main(["refresh-jlc-public", "--netlist", netlist, "--out", str(out)]) == 0
    status, report = run_bom(tmp_path, datetime.now(UTC) + timedelta(seconds=1), "--extracted", str(EXTRACTED))
    assert status == 0, report["diagnostics"]
    row = next(row for row in report["rows"] if row["lcsc_id"] == code)
    assert row["channels"]["jlc_cn"]["status"] == "ok"
    assert row["channels"]["jlc_cn"]["available"] == 100
    assert row["channels"]["jlc_cn"]["library"] == "extended"
    assert report["fees"]["complete"] is True
    assert report["fees"]["known_subtotal"] == "20"


def test_schema_requires_string_pin_numbers(tmp_path, design):
    spec, _ = design
    spec["nets"][0]["pins"][0]["pin"] = 1
    save_design(tmp_path, design)
    assert lint_main(["check", "--project", str(tmp_path)]) == 2
    assert not (tmp_path / "spec_lint_report.json").exists()
    assert "schema_version" in NetlistSpec.model_json_schema()["required"]
    assert "constraints" in PcbConstraints.model_json_schema()["required"]
