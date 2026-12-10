"""Offline checks for topology, power, physical intent, and source coverage."""

from collections import Counter, defaultdict

from .models import NetlistSpec, PcbConstraints, PinFact, PinRef, Pull
from .phase0 import Phase0
from .report import Report
from .requirements import check_source_coverage
from .signals import check_buses, check_signals, check_startup


def check_unique(values, report: Report, code: str, description: str):
    for value, count in Counter(values).items():
        if count > 1:
            report.add(code, "error", str(value), f"Duplicate {description}")


class Circuit:
    def __init__(self, spec: NetlistSpec, phase0: Phase0, report: Report):
        self.spec, self.report = spec, report
        self.components = {part.ref: part for part in spec.components}
        self.nets = {net.name: net for net in spec.nets}
        self.rails = {rail.net: rail for rail in spec.rails}
        self.signals = {signal.net: signal for signal in spec.signals}
        self.parts = {ref: phase0.resolve(component) for ref, component in self.components.items()}
        self.facts: dict[tuple[str, str], PinFact] = {}
        self.connections: dict[tuple[str, str], str] = {}
        self.endpoints: dict[str, set[tuple[str, str]]] = defaultdict(set)
        self.positions: dict[str, set[str]] = defaultdict(set)
        self.pulls: dict[str, list[tuple[str, str]]] = defaultdict(list)
        self.index_topology()

    def fitted(self, ref: str) -> bool:
        return ref in self.components and self.components[ref].assembly != "dnp"

    def kind(self, net: str | None) -> str | None:
        return self.nets[net].kind if net in self.nets else None

    def registered_pin(self, pin: PinRef, source: str = "netlist_spec.json") -> bool:
        if (pin.ref, pin.pin) in self.facts:
            return True
        severity = "incomplete" if pin.ref in self.components and not any(ref == pin.ref for ref, _ in self.facts) else "error"
        self.report.add("NET_PIN_UNKNOWN", severity, pin.label(), "Pin has no matching physical pinout entry", source)
        return False

    def net_of(self, pin: PinRef) -> str | None:
        return self.connections.get((pin.ref, pin.pin))

    def pin_on(self, pin: PinRef, net: str, code: str, source: str) -> bool:
        if not self.registered_pin(pin, source):
            return False
        if self.net_of(pin) != net:
            self.report.add(code, "error", pin.label(), f"Expected a connection to {net}", source)
            return False
        return True

    def index_topology(self):
        report = self.report
        check_unique((part.ref for part in self.spec.components), report, "NET_REF_DUPLICATE", "designator")
        check_unique((net.name for net in self.spec.nets), report, "NET_DUPLICATE", "net name")
        check_unique(self.spec.modes, report, "MODE_DUPLICATE", "board mode")
        if not self.spec.modes:
            report.add("MODE_MISSING", "incomplete", "modes", "Declare concurrent board modes")
        for ref, component in self.components.items():
            part = self.parts[ref]
            check_unique((fact.pin for fact in component.pinout), report, "NET_PINOUT_DUPLICATE", f"pinout entry on {ref}")
            inline = {fact.pin: fact for fact in component.pinout}
            source_pins = part.pins() if part else []
            if part and (part.pin_spec.get("omitted_pins") or len(source_pins) < part.manifest["pin_count"]):
                report.add("NET_PINOUT_PARTIAL", "incomplete", ref, "Phase 0 pinout omits physical pins",
                           part.source("spec/pins.json"))
            pins = source_pins or component.pinout
            if not pins:
                report.add("NET_PINOUT_MISSING", "incomplete", ref, "Provide the physical pinout and its source")
            elif not part and component.package and component.package.pin_count is not None:
                if len(pins) != component.package.pin_count:
                    report.add("NET_PINOUT_COUNT", "error", ref, "Physical pinout count differs from the planned package")
            check_unique((fact.pin for fact in pins), report, "NET_PINOUT_DUPLICATE", f"physical pin on {ref}")
            source_numbers = {fact.pin for fact in source_pins}
            for fact in pins:
                resolution = inline.get(fact.pin) if part else None
                if (fact.disposition in {"review", "either"} and resolution is not None
                        and "disposition" in resolution.model_fields_set):
                    fact = resolution.model_copy(update={"role": fact.role})
                self.facts[(ref, fact.pin)] = fact
            if part:
                for pin in inline.keys() - source_numbers:
                    report.add("NET_PIN_UNKNOWN", "error", f"{ref}.{pin}", "Pin is absent from Phase 0 pinout")

        for net in self.spec.nets:
            if not net.pins:
                report.add("NET_EMPTY", "error", net.name, "Net has no connected pins")
            for pin in net.pins:
                if not self.registered_pin(pin):
                    continue
                key = (pin.ref, pin.pin)
                if key in self.connections:
                    report.add("NET_PIN_MULTIPLE", "error", pin.label(), f"Assigned to both {self.connections[key]} and {net.name}")
                self.connections[key] = net.name
                self.endpoints[net.name].add(key)
                self.positions[pin.ref].add(net.name)

        nc_pins = {(pin.ref, pin.pin) for pin in self.spec.nc if self.registered_pin(pin)}
        check_unique((pin.label() for pin in self.spec.nc), report, "NC_DUPLICATE", "NC assignment")
        check_unique((item.pin.label() for item in self.spec.pin_usage), report, "PIN_USAGE_DUPLICATE", "pin usage")
        usage = {}
        for item in self.spec.pin_usage:
            if self.registered_pin(item.pin, item.source):
                key = (item.pin.ref, item.pin.pin)
                if self.facts[key].unused_disposition is None:
                    report.add("PIN_USAGE_NOT_CONDITIONAL", "error", item.pin.label(),
                               "Pin has no verified conditional disposition", item.source)
                usage[key] = item.state
        for key, fact in self.facts.items():
            label = ".".join(key)
            net = self.connections.get(key)
            if net is not None and key in nc_pins:
                report.add("NC_CONNECTED", "error", label, "Assigned to a net and marked NC", fact.source)
            if net is None and key not in nc_pins:
                report.add("NET_PIN_UNASSIGNED", "error", label, "Assign a net or explicitly mark NC", fact.source)
            disposition = fact.disposition
            if fact.unused_disposition is not None:
                state = usage.get(key)
                if state is None:
                    if self.fitted(key[0]):
                        report.add("PIN_USAGE_MISSING", "incomplete", label,
                                   "Declare whether this pin function is enabled or unused", fact.source)
                    continue
                if state == "unused":
                    disposition = fact.unused_disposition
            if disposition == "review":
                report.add("NC_NOTE_UNRESOLVED", "incomplete", label, "Translate the source note into a pin disposition", fact.source)
            if disposition == "nc" and net is not None:
                report.add("NC_MUST_FLOAT", "error", label, "Datasheet requires the pin to float", fact.source)
            if disposition in {"connect", "ground", "supply", "signal"} and net is None:
                report.add("NC_MUST_CONNECT", "error", label, "Datasheet requires a connection", fact.source)
            required_kind = {"ground": "ground", "supply": "power", "signal": "signal"}.get(disposition)
            if net is not None and required_kind and self.kind(net) != required_kind:
                report.add("NET_PIN_DOMAIN", "error", label, f"Expected a {required_kind} net", fact.source)

    def register_pull(self, pull: Pull, signal_net: str | None = None) -> bool:
        part = self.components.get(pull.ref)
        label = signal_net or pull.ref
        if part is None or part.kind != "resistor" or not self.fitted(pull.ref):
            self.report.add("PULL_PART", "error", label, f"{pull.ref} must be a fitted resistor", pull.source)
            return False
        if part.resistance_ohm is None:
            self.report.add("PULL_VALUE", "incomplete", pull.ref, "Declare the resistance in ohms", pull.source)
            return False
        nets = self.positions[pull.ref]
        other_nets = nets - {pull.to_net}
        if len(nets) != 2 or pull.to_net not in nets or (signal_net is not None and other_nets != {signal_net}):
            self.report.add("PULL_WIRING", "error", pull.ref, f"Expected resistor between signal and {pull.to_net}", pull.source)
            return False
        if self.kind(pull.to_net) not in {"ground", "power"}:
            self.report.add("PULL_RAIL", "error", pull.ref, "Pull rail must be a power or ground net", pull.source)
            return False
        if self.kind(pull.to_net) == "power" and pull.to_net not in self.rails:
            self.report.add("PULL_RAIL", "incomplete", pull.ref, "Pull-up supply needs a power rail declaration", pull.source)
            return False
        signal = next(iter(other_nets))
        if self.kind(signal) != "signal":
            self.report.add("PULL_TARGET", "error", pull.ref, "Bias resistor must terminate on a signal net", pull.source)
            return False
        pull_key = (pull.ref, pull.to_net)
        if pull_key not in self.pulls[signal]:
            self.pulls[signal].append(pull_key)
        return True

    def bias_levels(self, net: str | None) -> set[str]:
        if self.kind(net) == "ground":
            return {"low"}
        if self.kind(net) == "power":
            rail = self.rails.get(net)
            return {"high"} if rail and rail.voltage is not None and rail.voltage.min_v > 0 else set()
        return set().union(*(self.bias_levels(rail) for _, rail in self.pulls.get(net, [])))


def check_power(circuit: Circuit):
    spec, report = circuit.spec, circuit.report
    check_unique((rail.net for rail in spec.rails), report, "PWR_RAIL_DUPLICATE", "power rail")
    check_unique((load.pin.label() for load in spec.loads), report, "PWR_LOAD_DUPLICATE", "power load")
    source_pins = {(rail.provider.ref, rail.provider.pin) for rail in spec.rails if rail.provider}
    load_pins = {(load.pin.ref, load.pin.pin) for load in spec.loads}
    for key, fact in circuit.facts.items():
        if circuit.fitted(key[0]) and fact.role == "power" and fact.disposition != "nc" and key not in source_pins | load_pins:
            report.add("PWR_PIN_INTENT", "incomplete", ".".join(key), "Declare this power pin as a rail provider or load", fact.source)
    for net in circuit.nets.values():
        if net.kind == "power" and net.name not in circuit.rails:
            report.add("PWR_RAIL_MISSING", "incomplete", net.name, "Declare voltage, provider and current capacity")

    loads_by_net = defaultdict(list)
    for load in spec.loads:
        if not circuit.registered_pin(load.pin, load.source) or not circuit.fitted(load.pin.ref):
            continue
        net = circuit.net_of(load.pin)
        if net not in circuit.rails:
            report.add("PWR_LOAD_WIRING", "error", load.pin.label(), "Load must connect to a declared power rail", load.source)
            continue
        if (load.pin.ref, load.pin.pin) in source_pins:
            report.add("PWR_LOAD_PROVIDER", "error", load.pin.label(), "A pin cannot supply and consume its own rail", load.source)
        loads_by_net[net].append(load)
        rail_voltage = circuit.rails[net].voltage
        if load.operating is None:
            report.add("PWR_LOAD_VOLTAGE", "incomplete", load.pin.label(), "Operating voltage range is missing", load.source)
        elif rail_voltage is not None and not load.operating.contains(rail_voltage):
            report.add("PWR_VOLTAGE_RANGE", "error", load.pin.label(), f"{net} voltage range is outside load operating limits", load.source)
        for mode in sorted(load.current_by_mode.keys() - set(spec.modes)):
            report.add("PWR_MODE_UNKNOWN", "error", load.pin.label(), f"Unknown board mode {mode}", load.source)
        for mode in spec.modes:
            if mode not in load.current_by_mode:
                report.add("PWR_CURRENT_MISSING", "incomplete", load.pin.label(), f"Missing current for board mode {mode}", load.source)

    for rail in spec.rails:
        if circuit.kind(rail.net) != "power" or circuit.kind(rail.ground_net) != "ground":
            report.add("PWR_NET_TYPE", "error", rail.net, "Rail must reference power and ground nets", rail.source)
        if rail.voltage is None or rail.capacity is None or rail.provider is None:
            report.add("PWR_RAIL_EVIDENCE", "incomplete", rail.net, "Provide voltage range, source pin, and current capacity", rail.source)
        if rail.provider is not None:
            circuit.pin_on(rail.provider, rail.net, "PWR_PROVIDER_WIRING", rail.source)
            if not circuit.fitted(rail.provider.ref):
                report.add("PWR_PROVIDER_DNP", "error", rail.net, "Rail provider must be fitted", rail.source)
        if rail.capacity is None:
            continue
        for mode in spec.modes:
            currents = [load.current_by_mode[mode] for load in loads_by_net[rail.net] if mode in load.current_by_mode]
            for field, code in (("continuous_ma", "PWR_CONTINUOUS"), ("peak_ma", "PWR_PEAK")):
                demand = sum(getattr(current, field) for current in currents)
                capacity = getattr(rail.capacity, field)
                if demand > capacity:
                    report.add(code, "error", rail.net, f"{mode}: {demand} mA exceeds {capacity} mA", rail.capacity.source)


def check_pcb(circuit: Circuit, pcb: PcbConstraints) -> set[int]:
    report = circuit.report
    valid = set()
    for i, rule in enumerate(pcb.constraints):
        before = len(report.items)
        location = f"pcb_constraints.json#/constraints/{i}"
        for ref in rule.refs:
            if ref not in circuit.components:
                report.add("PCB_REF_UNKNOWN", "error", location, f"Unknown designator {ref}", rule.source)
        for net in rule.nets:
            if net not in circuit.nets:
                report.add("PCB_NET_UNKNOWN", "error", location, f"Unknown net {net}", rule.source)
        for pin in rule.pins:
            circuit.registered_pin(pin, rule.source)
        required = {
            "decoupling": rule.refs and rule.pins and rule.max_distance_mm,
            "net_current": rule.nets and rule.current_ma,
            "impedance": rule.nets and rule.impedance_ohm,
            "cutout": rule.refs and rule.details,
            "keepout": rule.refs and rule.details,
            "antenna_keepout": len(rule.refs) == 1 and rule.antenna_keepout,
            "note": rule.details,
        }
        if not required[rule.kind]:
            report.add("PCB_CONSTRAINT_INCOMPLETE", "incomplete", location, f"Missing target or requirement for {rule.kind}", rule.source)
        if rule.antenna_keepout is not None:
            region = rule.antenna_keepout
            if rule.kind != "antenna_keepout" or not region.all_copper_layers or not region.exclude_components_and_metal:
                report.add("PCB_ANTENNA_KEEPOUT", "error", location,
                           "An antenna keepout must exclude copper on all layers, components and metal", rule.source)
        if before == len(report.items):
            valid.add(id(rule))
    return valid


def check_decoupling(circuit: Circuit, pcb: PcbConstraints) -> set[int]:
    report = circuit.report
    valid = set()
    placements = {(ref, pin.ref, pin.pin) for rule in pcb.constraints if rule.kind == "decoupling" and rule.max_distance_mm
                  for ref in rule.refs for pin in rule.pins}
    assigned = set()
    for rule in circuit.spec.decoupling:
        before = len(report.items)
        label = ", ".join(pin.label() for pin in rule.pins)
        for pin in rule.pins:
            circuit.registered_pin(pin, rule.source)
        if any(not circuit.fitted(pin.ref) for pin in rule.pins):
            report.add("DEC_TARGET_DNP", "error", label, "Decoupling target must be fitted", rule.source)
        target_nets = {circuit.net_of(pin) for pin in rule.pins}
        if len(target_nets) != 1 or any(circuit.kind(net) != "power" for net in target_nets):
            report.add("DEC_POWER_NET", "error", label, "All target pins must connect to the same power net", rule.source)
            continue
        if circuit.kind(rule.return_net) != "ground":
            report.add("DEC_RETURN_NET", "error", label, "Decoupling return must be a ground net", rule.source)
            continue
        compliant = set()
        check_unique(rule.capacitors, report, "DEC_CAP_DUPLICATE", f"capacitor for {label}")
        for ref in sorted(set(rule.capacitors)):
            part = circuit.components.get(ref)
            if part is None or not circuit.fitted(ref) or part.kind != "capacitor":
                report.add("DEC_CAP_NOT_FITTED", "error", ref, f"Expected a fitted capacitor for {label}", rule.source)
                continue
            if circuit.positions[ref] != target_nets | {rule.return_net}:
                report.add("DEC_CAP_WIRING", "error", ref, f"Capacitor is not across the supply and return of {label}", rule.source)
                continue
            value = part.capacitance_nf
            if value is None:
                report.add("DEC_CAP_VALUE", "incomplete", ref, "Declare capacitance in nF", rule.source)
                continue
            if value < rule.min_nf or (rule.max_nf is not None and value > rule.max_nf):
                report.add("DEC_CAP_VALUE", "error", ref, f"{value} nF is outside the required range", rule.source)
                continue
            if ref in assigned:
                report.add("DEC_CAP_REUSED", "error", ref, "Capacitor is assigned to multiple groups. Group pins that may share it.", rule.source)
            compliant.add(ref)
            if not any((ref, pin.ref, pin.pin) in placements for pin in rule.pins):
                report.add("DEC_PCB_PLACEMENT", "incomplete", ref, f"Declare a placement constraint adjacent to {label}", rule.source)
        assigned.update(compliant)
        if len(compliant) < rule.min_count:
            report.add("DEC_COUNT", "error", label, f"Expected {rule.min_count} compliant capacitors, found {len(compliant)}", rule.source)
        if before == len(report.items):
            valid.add(id(rule))
    return valid


def run_lint(spec: NetlistSpec, pcb: PcbConstraints, phase0: Phase0, report: Report):
    circuit = Circuit(spec, phase0, report)
    for gap in [*spec.gaps, *pcb.gaps]:
        report.add("INTENT_GAP", "incomplete", gap.location, gap.description, gap.source)
    check_power(circuit)
    for pull in spec.pulls:
        circuit.register_pull(pull)
    check_signals(circuit)
    valid_rules = check_buses(circuit) | check_startup(circuit) | check_pcb(circuit, pcb) | check_decoupling(circuit, pcb)
    coverage = check_source_coverage(circuit, pcb, valid_rules)
    return report.result(source_requirements=coverage)
