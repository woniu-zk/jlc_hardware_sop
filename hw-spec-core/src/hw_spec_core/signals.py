"""Logic-level, I²C, and boot-state checks over the indexed netlist."""

from collections import defaultdict
from typing import TYPE_CHECKING

from .models import I2CDevice, PinRef

if TYPE_CHECKING:
    from .lint import Circuit


def check_signals(circuit: "Circuit"):
    report = circuit.report
    for net, endpoints in circuit.endpoints.items():
        if net in circuit.signals or circuit.kind(net) != "signal":
            continue
        digital = [circuit.facts[key].role for key in endpoints if circuit.fitted(key[0])
                   and circuit.facts[key].role in {"input", "output", "bidirectional"}]
        if len(digital) > 1 and any(role != "input" for role in digital):
            report.add("LOGIC_INTENT_MISSING", "incomplete", net, "Declare logic levels for the connected digital interfaces")
    seen = set()
    for signal in circuit.spec.signals:
        net = signal.net
        if net in seen:
            report.add("LOGIC_DUPLICATE", "error", net, "Duplicate logic declaration", signal.source)
        seen.add(net)
        if circuit.kind(net) != "signal":
            report.add("LOGIC_NET_TYPE", "error", net, "Logic must reference a signal net", signal.source)
            continue
        for pull in signal.pullups:
            if circuit.kind(pull.to_net) != "power":
                report.add("LOGIC_PULL_NOT_UP", "error", net, f"{pull.ref} must pull up to a power rail", pull.source)
            else:
                circuit.register_pull(pull, net)
        drivers = [driver for driver in signal.drivers if circuit.fitted(driver.pin.ref)]
        receivers = [receiver for receiver in signal.receivers if circuit.fitted(receiver.pin.ref)]
        for item in [*signal.drivers, *signal.receivers]:
            circuit.pin_on(item.pin, net, "LOGIC_PIN_WIRING", item.source)
        stated = {(item.pin.ref, item.pin.pin) for item in [*drivers, *receivers]}
        for key in sorted(circuit.endpoints[net] - stated):
            fact = circuit.facts[key]
            if circuit.fitted(key[0]) and fact.role in {"input", "output", "bidirectional"}:
                report.add("LOGIC_ENDPOINT_MISSING", "incomplete", ".".join(key), f"Declare its logic role on {net}", fact.source)
        if not drivers or not receivers:
            report.add("LOGIC_ENDPOINTS", "incomplete", net, "Provide at least one fitted driver and receiver", signal.source)
        pull_rails = {rail for _, rail in circuit.pulls.get(net, []) if circuit.kind(rail) == "power"}
        pull_voltage = None
        if signal.kind == "open_drain":
            if not pull_rails:
                report.add("LOGIC_PULLUP_MISSING", "error", net, "Open-drain net requires a valid fitted pull-up", signal.source)
            elif len(pull_rails) > 1 or circuit.bias_levels(net) == {"low", "high"}:
                report.add("LOGIC_PULL_CONFLICT", "error", net, "Open-drain bias must use a single pull-up rail", signal.source)
            else:
                pull_voltage = circuit.rails[next(iter(pull_rails))].voltage
        for driver in drivers:
            role = circuit.facts.get((driver.pin.ref, driver.pin.pin))
            if role is not None and role.role in {"input", "nc", "ground", "thermal"}:
                report.add("LOGIC_DRIVER_ROLE", "error", driver.pin.label(), f"A {role.role} pin cannot drive this line", driver.source)
            if driver.vol_max_v is None or (signal.kind == "push_pull" and (driver.voh_min_v is None or driver.output_range is None)):
                report.add("LOGIC_DRIVER_LIMITS", "incomplete", driver.pin.label(), "Driver output guarantees are incomplete", driver.source)
            if driver.vol_max_v is not None and driver.voh_min_v is not None and driver.vol_max_v >= driver.voh_min_v:
                report.add("LOGIC_DRIVER_LIMITS", "error", driver.pin.label(), "VOL must be below VOH", driver.source)
        for receiver in receivers:
            role = circuit.facts.get((receiver.pin.ref, receiver.pin.pin))
            if role is not None and role.role in {"output", "nc", "ground", "thermal"}:
                report.add("LOGIC_RECEIVER_ROLE", "error", receiver.pin.label(), f"A {role.role} pin cannot receive this line", receiver.source)
            if receiver.vil_max_v is None or receiver.vih_min_v is None or receiver.input_range is None:
                report.add("LOGIC_RECEIVER_LIMITS", "incomplete", receiver.pin.label(), "Provide VIL, VIH and the tolerated input range", receiver.source)
                continue
            if receiver.vil_max_v >= receiver.vih_min_v:
                report.add("LOGIC_RECEIVER_LIMITS", "error", receiver.pin.label(), "VIL must be below VIH", receiver.source)
            if pull_voltage is not None and (pull_voltage.min_v < receiver.vih_min_v or not receiver.input_range.contains(pull_voltage)):
                report.add("LOGIC_PULL_VOLTAGE", "error", receiver.pin.label(), f"{net} pull-up voltage is incompatible with the receiver", receiver.source)
            for driver in drivers:
                if driver.vol_max_v is not None and driver.vol_max_v > receiver.vil_max_v:
                    report.add("LOGIC_LOW", "error", receiver.pin.label(), f"{driver.pin.label()} VOL exceeds receiver VIL", receiver.source)
                if signal.kind == "push_pull":
                    if driver.voh_min_v is not None and driver.voh_min_v < receiver.vih_min_v:
                        report.add("LOGIC_HIGH", "error", receiver.pin.label(), f"{driver.pin.label()} VOH is below receiver VIH", receiver.source)
                    if driver.output_range is not None and not receiver.input_range.contains(driver.output_range):
                        report.add("LOGIC_OVERVOLTAGE", "error", receiver.pin.label(), f"{driver.pin.label()} output range exceeds input tolerance", receiver.source)


def device_address(circuit: "Circuit", device: I2CDevice) -> int | None:
    report = circuit.report
    if not device.address_options:
        if device.address is None:
            report.add("I2C_ADDRESS_MISSING", "incomplete", device.ref, "Provide a fixed address or sourced address options", device.source)
        return device.address

    option_pins = [{strap.pin for strap in option.straps} for option in device.address_options]
    if not option_pins[0] or any(pins != option_pins[0] for pins in option_pins):
        report.add("I2C_ADDRESS_OPTIONS", "error", device.ref, "Address options must cover the same nonempty set of address pins", device.source)
        return None
    states = {}
    for pin_number in sorted(option_pins[0]):
        pin = PinRef(ref=device.ref, pin=pin_number)
        if not circuit.registered_pin(pin, device.source):
            return None
        net = circuit.net_of(pin)
        if circuit.kind(net) == "signal" and any(circuit.fitted(ref) and (ref, number) != (pin.ref, pin.pin)
                                               and circuit.facts[(ref, number)].role in {"bidirectional", "output"}
                                               for ref, number in circuit.endpoints[net]):
            report.add("I2C_ADDRESS_DRIVEN", "incomplete", pin.label(), "Establish the address level independently of runtime signal drivers", device.source)
            return None
        levels = circuit.bias_levels(net)
        if len(levels) != 1:
            severity = "error" if levels else "incomplete"
            report.add("I2C_ADDRESS_STRAP", severity, pin.label(), "Wiring does not establish one address-pin level", device.source)
            return None
        states[pin_number] = next(iter(levels))
    matches = set()
    for option in device.address_options:
        if len(option.straps) != len(option_pins[0]):
            report.add("I2C_ADDRESS_OPTIONS", "error", device.ref, "A pin occurs more than once in an address option", option.source)
        elif all(states[strap.pin] == strap.level for strap in option.straps):
            matches.add(option.address)
    if len(matches) != 1:
        report.add("I2C_ADDRESS_OPTIONS", "error", device.ref, "Wiring must select exactly one 7-bit address", device.source)
        return None
    selected = matches.pop()
    if device.address is not None and device.address != selected:
        report.add("I2C_ADDRESS_MISMATCH", "error", device.ref, f"Address straps select 0x{selected:02X}", device.source)
    return selected


def check_buses(circuit: "Circuit") -> set[int]:
    report = circuit.report
    segments = {}
    addresses = defaultdict(dict)
    endpoint_segments = defaultdict(set)
    valid = set()
    for segment in circuit.spec.i2c_segments:
        before_segment = len(report.items)
        if segment.name in segments:
            report.add("I2C_SEGMENT_DUPLICATE", "error", segment.name, "Duplicate I²C segment", segment.source)
        segments[segment.name] = segment
        if segment.sda == segment.scl:
            report.add("I2C_SHORT", "error", segment.name, "SDA and SCL must be distinct", segment.source)
        line_nets = {segment.sda, segment.scl}
        for net in sorted(line_nets):
            endpoint_segments[net].add(segment.name)
            signal = circuit.signals.get(net)
            if signal is None or signal.kind != "open_drain":
                report.add("I2C_LINE_INTENT", "incomplete", net, "Declare the I²C line as open-drain with sourced logic limits", segment.source)
        for endpoint in segment.endpoints:
            if circuit.registered_pin(endpoint, segment.source) and circuit.net_of(endpoint) not in line_nets:
                report.add("I2C_ENDPOINT_WIRING", "error", endpoint.label(), f"Endpoint is not on {segment.name}", segment.source)
        seen = set()
        segment_valid = before_segment == len(report.items)
        for device in segment.devices:
            before_device = len(report.items)
            if device.ref in seen:
                report.add("I2C_DEVICE_DUPLICATE", "error", device.ref, f"Device is repeated on {segment.name}", device.source)
            seen.add(device.ref)
            for pin_number, net in ((device.sda_pin, segment.sda), (device.scl_pin, segment.scl)):
                circuit.pin_on(PinRef(ref=device.ref, pin=pin_number), net, "I2C_DEVICE_WIRING", device.source)
            if circuit.fitted(device.ref):
                address = device_address(circuit, device)
                if address is not None:
                    # A bridge may expose the same physical device through several paths.
                    addresses[segment.name][(device.ref, device.sda_pin, device.scl_pin)] = address, id(device)
                    if segment_valid and before_device == len(report.items):
                        valid.add(id(device))

    for net, names in endpoint_segments.items():
        pairs = {(segments[name].sda, segments[name].scl) for name in names}
        if len(pairs) > 1:
            report.add("I2C_SEGMENT_WIRING", "error", net, "I²C segments share a line but use different SDA/SCL pairs")
            for name in names:
                valid.difference_update(id(device) for device in segments[name].devices)
    mode_names = set(circuit.spec.modes)
    for link in circuit.spec.i2c_links:
        if set(link.segments) - segments.keys() or len(set(link.segments)) < 2 or set(link.modes) - mode_names:
            report.add("I2C_LINK_UNKNOWN", "error", ", ".join(link.segments), "Link requires distinct known segments and known modes", link.source)

    for mode in circuit.spec.modes:
        groups = [{name} for name in sorted(segments)]
        joins = [names for names in endpoint_segments.values() if len(names) > 1]
        joins.extend(set(link.segments) & segments.keys() for link in circuit.spec.i2c_links if mode in link.modes)
        for joining in joins:
            overlapping = [group for group in groups if group & joining]
            if overlapping:
                groups = [group for group in groups if not group & joining] + [set.union(*overlapping)]
        for group in groups:
            devices = defaultdict(lambda: defaultdict(set))
            for name in sorted(group):
                for pins, (address, rule_id) in addresses[name].items():
                    devices[address][pins].add(rule_id)
            for address, uses in devices.items():
                if len(uses) > 1:
                    labels = ", ".join(f"{ref}.{sda}/{scl}" for ref, sda, scl in sorted(uses))
                    report.add("I2C_ADDRESS_CONFLICT", "error", f"{mode}/{'+'.join(sorted(group))}",
                               f"7-bit address 0x{address:02X} is shared by {labels}")
                    valid.difference_update(*uses.values())
    return valid


def check_startup(circuit: "Circuit") -> set[int]:
    report = circuit.report
    assignments = {}
    for assignment in circuit.spec.pinmux:
        label = assignment.pin.label()
        if not circuit.registered_pin(assignment.pin, assignment.source):
            continue
        if assignment.mode not in circuit.spec.modes:
            report.add("MUX_MODE_UNKNOWN", "error", label, f"Unknown mode {assignment.mode}", assignment.source)
        if not assignment.allowed_functions:
            report.add("MUX_CAPABILITIES_MISSING", "incomplete", label, "List the selected variant's supported functions", assignment.source)
        elif assignment.function not in assignment.allowed_functions:
            report.add("MUX_UNSUPPORTED", "error", label, f"Unsupported function {assignment.function}", assignment.source)
        if circuit.net_of(assignment.pin) is None:
            report.add("MUX_UNCONNECTED", "error", label, "Assigned external pin function has no net", assignment.source)
        key = (assignment.pin.ref, assignment.pin.pin, assignment.mode)
        previous = assignments.setdefault(key, assignment.function)
        if previous != assignment.function:
            report.add("MUX_CONFLICT", "error", label, f"{previous} and {assignment.function} share the pin in {assignment.mode}", assignment.source)

    seen = set()
    valid = set()
    for strap in circuit.spec.boot_straps:
        before = len(report.items)
        label = strap.pin.label()
        if label in seen:
            report.add("BOOT_DUPLICATE", "error", label, "Duplicate boot strap declaration", strap.source)
        seen.add(label)
        if not circuit.registered_pin(strap.pin, strap.source) or not circuit.fitted(strap.pin.ref):
            continue
        net = circuit.net_of(strap.pin)
        own_pin = (strap.pin.ref, strap.pin.pin)
        states = {}
        active = set()
        for driver in strap.drivers:
            driver_key = (driver.pin.ref, driver.pin.pin)
            if net is None or not circuit.pin_on(driver.pin, net, "BOOT_DRIVER_WIRING", driver.source):
                if net is None:
                    report.add("BOOT_DRIVER_WIRING", "error", driver.pin.label(), "A floating strap cannot have an external driver", driver.source)
                continue
            if driver_key == own_pin or not circuit.fitted(driver.pin.ref):
                report.add("BOOT_DRIVER_INVALID", "error", driver.pin.label(), "Boot driver must be another fitted pin", driver.source)
                continue
            if driver.state != "high_z" and circuit.facts[driver_key].role in {"input", "nc", "ground", "thermal"}:
                report.add("BOOT_DRIVER_INVALID", "error", driver.pin.label(), "Pin role cannot drive the declared boot level", driver.source)
            previous = states.setdefault(driver_key, driver.state)
            if previous != driver.state:
                report.add("BOOT_DRIVER_CONFLICT", "error", driver.pin.label(), "Conflicting reset states for the same pin", driver.source)
            if driver.state != "high_z":
                active.add(driver.state)
        for key in sorted(circuit.endpoints.get(net, set()) - states.keys() - {own_pin}):
            fact = circuit.facts[key]
            if circuit.fitted(key[0]) and fact.role in {"output", "bidirectional"}:
                report.add("BOOT_DRIVER_UNKNOWN", "incomplete", ".".join(key), f"Declare reset drive state on strap {label}", fact.source)
        bias = circuit.bias_levels(net)
        if circuit.kind(net) in {"ground", "power"}:
            active.update(bias)
        levels = active or bias or ({strap.internal_pull} if strap.internal_pull else set())
        if len(levels) > 1 or (levels and strap.expected not in levels):
            report.add("BOOT_LEVEL_CONFLICT", "error", label, f"Reset sampling requires {strap.expected}; observed {', '.join(sorted(levels))}", strap.source)
        elif not levels:
            report.add("BOOT_LEVEL_UNKNOWN", "incomplete", label, "Provide a sourced bias or driver level at reset", strap.source)
        if before == len(report.items):
            valid.add(id(strap))
    return valid
