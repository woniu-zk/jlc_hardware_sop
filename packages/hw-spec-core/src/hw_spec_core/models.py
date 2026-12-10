"""Versioned, unit-bearing input contracts shared by both commands."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Nonnegative = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]
Positive = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
Voltage = Annotated[Decimal, Field(allow_inf_nan=False)]
Count = Annotated[int, Field(strict=True, ge=0)]
PositiveCount = Annotated[int, Field(strict=True, gt=0)]
Address = Annotated[int, Field(strict=True, ge=0, le=127)]
Code = Annotated[str, StringConstraints(pattern=r"^C[0-9]+$")]
Channel = Literal["lcsc", "jlc_cn"]
StockEnvironment = Literal["production", "sandbox", "unverified"]
LCSC_SANDBOX_HOST = "sandbox-api.lcsc.com"
Assembly = Literal["jlc_smt", "lcsc_purchase", "self_supplied", "dnp"]
Library = Literal["basic", "preferred_extended", "extended"]
Mode = Literal["economic", "standard"]
Level = Literal["low", "high"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Versioned(Contract):
    schema_version: Literal["1.0"]


class PinRef(Contract):
    ref: Name
    pin: Name

    def label(self) -> str:
        return f"{self.ref}.{self.pin}"


class PinFact(Contract):
    pin: Name
    role: Literal["passive", "power", "ground", "input", "output", "bidirectional", "nc", "thermal", "other"]
    disposition: Literal["either", "connect", "nc", "ground", "supply", "signal", "review"] = "either"
    unused_disposition: Literal["connect", "nc", "ground", "supply"] | None = None
    source: Name


class Package(Contract):
    name: Name
    pin_count: PositiveCount | None = None
    pitch_mm: Positive | None = None
    exposed_pad: bool | None = None


class Component(Contract):
    ref: Name
    mpn: Name
    variant: Name | None = None
    manufacturer: Name | None = None
    lcsc_id: Name | None = None
    package: Package | None = None
    assembly: Assembly
    part_slug: Name | None = None
    pinout: list[PinFact] = Field(default_factory=list)
    evidence: Name | None = None
    kind: Literal["other", "capacitor", "resistor"] = "other"
    capacitance_nf: Positive | None = None
    resistance_ohm: Positive | None = None


class Net(Contract):
    name: Name
    kind: Literal["signal", "power", "ground"] = "signal"
    pins: list[PinRef]


class VoltageRange(Contract):
    min_v: Voltage
    max_v: Voltage

    @model_validator(mode="after")
    def ordered(self):
        if self.min_v > self.max_v:
            raise ValueError("min_v must not exceed max_v")
        return self

    def contains(self, other: "VoltageRange") -> bool:
        return self.min_v <= other.min_v and other.max_v <= self.max_v


class Sourced(Contract):
    source: Name


class PinUsage(Sourced):
    pin: PinRef
    state: Literal["enabled", "unused"]


class RequirementRule(Sourced):
    requirement_ids: list[Name] = Field(default_factory=list)


class Current(Sourced):
    continuous_ma: Nonnegative
    peak_ma: Nonnegative

    @model_validator(mode="after")
    def ordered(self):
        if self.continuous_ma > self.peak_ma:
            raise ValueError("continuous_ma must not exceed peak_ma")
        return self


class Rail(Sourced):
    net: Name
    ground_net: Name
    voltage: VoltageRange | None = None
    provider: PinRef | None = None
    capacity: Current | None = None


class Load(Sourced):
    pin: PinRef
    operating: VoltageRange | None = None
    # One entry for every declared concurrent board mode. Use zero for an inactive load.
    current_by_mode: dict[Name, Current] = Field(default_factory=dict)


class Pull(Sourced):
    ref: Name
    to_net: Name


class Driver(Sourced):
    pin: PinRef
    vol_max_v: Voltage | None = None
    voh_min_v: Voltage | None = None
    output_range: VoltageRange | None = None


class Receiver(Sourced):
    pin: PinRef
    vil_max_v: Voltage | None = None
    vih_min_v: Voltage | None = None
    input_range: VoltageRange | None = None


class Signal(Sourced):
    net: Name
    kind: Literal["push_pull", "open_drain"]
    drivers: list[Driver] = Field(default_factory=list)
    receivers: list[Receiver] = Field(default_factory=list)
    pullups: list[Pull] = Field(default_factory=list)


class AddressStrap(Sourced):
    pin: Name
    level: Level


class AddressOption(Sourced):
    address: Address
    straps: list[AddressStrap]


class I2CDevice(RequirementRule):
    ref: Name
    sda_pin: Name
    scl_pin: Name
    address: Address | None = None
    address_options: list[AddressOption] = Field(default_factory=list)


class I2CSegment(Sourced):
    name: Name
    sda: Name
    scl: Name
    endpoints: list[PinRef] = Field(default_factory=list)
    devices: list[I2CDevice]


class I2CLink(Sourced):
    segments: Annotated[list[Name], Field(min_length=2)]
    modes: Annotated[list[Name], Field(min_length=1)]


class BootDrive(Sourced):
    pin: PinRef
    state: Literal["low", "high", "high_z"]


class BootStrap(RequirementRule):
    pin: PinRef
    expected: Level
    internal_pull: Level | None = None
    drivers: list[BootDrive] = Field(default_factory=list)


class Pinmux(Sourced):
    pin: PinRef
    mode: Name
    function: Name
    allowed_functions: list[Name] = Field(default_factory=list)


class Decoupling(RequirementRule):
    pins: Annotated[list[PinRef], Field(min_length=1)]
    return_net: Name
    min_count: PositiveCount
    min_nf: Positive
    max_nf: Positive | None = None
    capacitors: list[Name] = Field(default_factory=list)
    purpose: Literal["bulk", "high_frequency"] | None = None

    @model_validator(mode="after")
    def ordered(self):
        if self.max_nf is not None and self.min_nf > self.max_nf:
            raise ValueError("min_nf must not exceed max_nf")
        return self


class IntentReview(Contract):
    ref: Name
    topic: Literal["boot", "decoupling", "i2c", "power", "pinmux", "pcb"]
    reason: Name
    source: Name
    requirement_id: Name | None = None


class Gap(Sourced):
    location: Name
    description: Name


class NetlistSpec(Versioned):
    components: Annotated[list[Component], Field(min_length=1)]
    nets: list[Net]
    nc: list[PinRef]
    pin_usage: list[PinUsage] = Field(default_factory=list)
    modes: list[Name] = Field(default_factory=lambda: ["normal"])
    rails: list[Rail] = Field(default_factory=list)
    loads: list[Load] = Field(default_factory=list)
    signals: list[Signal] = Field(default_factory=list)
    pulls: list[Pull] = Field(default_factory=list)
    i2c_segments: list[I2CSegment] = Field(default_factory=list)
    i2c_links: list[I2CLink] = Field(default_factory=list)
    boot_straps: list[BootStrap] = Field(default_factory=list)
    pinmux: list[Pinmux] = Field(default_factory=list)
    decoupling: list[Decoupling] = Field(default_factory=list)
    reviewed_not_applicable: list[IntentReview] = Field(default_factory=list)
    gaps: list[Gap] = Field(default_factory=list)


class AntennaKeepout(Contract):
    anchor: Literal["module_antenna"]
    width_mm: Positive
    depth_mm: Positive
    all_copper_layers: bool
    exclude_components_and_metal: bool


class PcbConstraint(RequirementRule):
    kind: Literal["decoupling", "net_current", "impedance", "cutout", "keepout", "antenna_keepout", "note"]
    refs: list[Name] = Field(default_factory=list)
    nets: list[Name] = Field(default_factory=list)
    pins: list[PinRef] = Field(default_factory=list)
    max_distance_mm: Positive | None = None
    current_ma: Positive | None = None
    impedance_ohm: Positive | None = None
    details: Name | None = None
    antenna_keepout: AntennaKeepout | None = None


class PcbConstraints(Versioned):
    constraints: list[PcbConstraint]
    gaps: list[Gap] = Field(default_factory=list)


class StockRecord(Contract):
    channel: Channel
    lcsc_id: Code
    mpn: Name
    manufacturer: Name | None = None
    package: Package | None = None
    available: Count | None = None
    captured_at: AwareDatetime
    source: Name
    library: Library | None = None
    environment: StockEnvironment = "unverified"

    @model_validator(mode="after")
    def production_source(self):
        if self.environment == "production" and urlsplit(self.source).hostname == LCSC_SANDBOX_HOST:
            raise ValueError("sandbox inventory cannot be marked as production")
        return self


class StockSnapshot(Versioned):
    records: list[StockRecord]

    @model_validator(mode="after")
    def unique_records(self):
        keys = {(record.channel, record.lcsc_id, record.environment) for record in self.records}
        if len(keys) != len(self.records):
            raise ValueError("stock records must be unique by channel, lcsc_id and environment")
        return self


class FeePolicy(Versioned):
    currency: Literal["CNY"]
    source: Name
    effective_date: date
    economic: dict[Library, Nonnegative]
    standard: dict[Library, Nonnegative]

    @model_validator(mode="after")
    def all_classes(self):
        classes = {"basic", "preferred_extended", "extended"}
        if self.economic.keys() != classes or self.standard.keys() != classes:
            raise ValueError("both fee modes must cover all three library classes")
        return self


class PackageAlias(Sourced):
    canonical: Name
    aliases: Annotated[list[Name], Field(min_length=1)]


class Procurement(Versioned):
    boards: PositiveCount
    smt_mode: Mode = "economic"
    max_stock_age_hours: PositiveCount = 24
    reserve: dict[Channel, dict[Code, Count]] = Field(default_factory=dict)
    package_aliases: list[PackageAlias] = Field(default_factory=list)
