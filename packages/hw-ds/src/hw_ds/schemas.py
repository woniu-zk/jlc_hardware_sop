"""Pydantic v2 Schema v3 definitions for hw-ds (Dual-Track EasyEDA Pro & JLC DFM)."""

from __future__ import annotations

import re
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

DeviceClass = Literal[
    "ic",
    "module",
    "discrete",
    "passive_crystal",
    "electromechanical",
    "display",
    "connector",
]

CheckStatus = Literal["passed", "conflict_found", "not_applicable_no_source"]


class ProvenanceMixin(BaseModel):
    source_page: Optional[int] = None
    source_location: str = ""


class SourcedNote(ProvenanceMixin):
    text: str


NoteItem = str | SourcedNote


def format_provenance(source_page: Optional[int], source_location: str = "") -> str:
    """Format provenance without duplicating page prefix (e.g. avoid 'p.26 p.26 ...')."""
    loc = (source_location or "").strip()
    if source_page is not None:
        if loc:
            if re.match(rf"^(?:p\.?|page)\s*{source_page}\b", loc, re.IGNORECASE):
                return loc
            return f"p.{source_page} {loc}"
        return f"p.{source_page}"
    return loc


def note_to_text(item: NoteItem) -> str:
    """Render either a plain string note or a SourcedNote to readable text."""
    if isinstance(item, SourcedNote):
        prov = format_provenance(item.source_page, item.source_location)
        return f"{item.text} ({prov})" if prov else item.text
    return str(item)


class MissingSourceItem(BaseModel):
    field: str
    reason: str
    checked_pages: list[int] = Field(default_factory=list)


class SourceConflict(BaseModel):
    conflict_type: Literal[
        "datasheet_internal",
        "bom_vs_datasheet",
        "lceda_lib_vs_datasheet",
    ] = "datasheet_internal"
    topic: str
    location_a: str
    location_b: str
    resolution: str


class PinEntry(ProvenanceMixin):
    pin_number: str
    pin_name: str
    io_type: Literal[
        "Power",
        "Ground",
        "Input",
        "Output",
        "Bidirectional",
        "Analog",
        "RF",
        "NC",
        "ThermalPad",
        "Mechanical",
        "Passive",
    ]
    driver_type: str = ""
    internal_pull: str = ""
    max_voltage_or_5v_tolerant: str = ""
    unconnected_action: Literal[
        "",
        "mark_nc_x",
        "tie_to_gnd",
        "tie_to_vdd",
        "must_leave_floating",
        "see_note",
    ] = ""
    power_domain: str = ""
    default_state: str = ""
    function: str
    schematic_note: str = ""


class PinoutResult(BaseModel):
    schema_version: str = "3.0"
    part_number: str
    manufacturer: str = ""
    designator_hint: str = ""
    lcsc_id: str = ""
    selected_variant: str = ""
    available_variants_in_source: list[str] = Field(default_factory=list)
    device_class: DeviceClass
    class_override_reason: str = ""
    package_or_connector: str
    marking_code: str = ""
    summary: str
    pin_count: int
    has_exposed_pad: bool = False
    omitted_pins: list[str] = Field(default_factory=list)
    pins: list[PinEntry]
    missing_source_data: list[MissingSourceItem] = Field(default_factory=list)
    source_conflicts: list[SourceConflict] = Field(default_factory=list)
    notes: list[NoteItem] = Field(default_factory=list)


class ElectricalLimit(ProvenanceMixin):
    parameter: str
    symbol: str = ""
    min_val: str = ""
    max_val: str = ""
    unit: str
    condition: str = ""


class ElectricalCharacteristic(ProvenanceMixin):
    parameter: str
    symbol: str = ""
    condition: str = ""
    min_val: str = ""
    typ_val: str = ""
    max_val: str = ""
    unit: str
    notes: str = ""


class DesignFormula(ProvenanceMixin):
    name: str
    formula: str
    variables_and_constraints: str
    example: str = ""


class PowerRail(ProvenanceMixin):
    rail_name: str
    voltage_min: str = ""
    voltage_typ: str = ""
    voltage_max: str = ""
    abs_max: str = ""
    max_current: str = ""
    decoupling_requirement: str = ""


class ExternalComponent(ProvenanceMixin):
    ref_or_role: str
    value_spec: str
    package_and_rating_hint: str = ""
    connected_pins: list[str] = Field(default_factory=list)
    purpose: str = ""
    formula_or_selection_rule: str = ""


class InterfaceSpec(ProvenanceMixin):
    interface_name: str
    signals: list[str] = Field(default_factory=list)
    logic_voltage: str = ""
    max_frequency_or_rate: str = ""
    address_or_id_config: str = ""
    pull_up_down_or_termination: str = ""
    timing_constraints: list[str] = Field(default_factory=list)


class DesignRule(ProvenanceMixin):
    severity: Literal["MUST", "RECOMMENDED", "WARNING"] = "MUST"
    topic: str
    rule: str


class CrossCheckAudit(BaseModel):
    pinout_vs_schematic_status: CheckStatus
    dimensions_vs_drawing_status: CheckStatus
    units_and_magnitude_status: CheckStatus
    na_reasons: dict[str, str] = Field(default_factory=dict)
    pages_visually_inspected: list[int]
    notes: str = ""


class SchematicSpec(BaseModel):
    schema_version: str = "3.0"
    part_number: str
    absolute_maximum_ratings: list[ElectricalLimit] = Field(default_factory=list)
    power_rails: list[PowerRail] = Field(default_factory=list)
    key_electrical_characteristics: list[ElectricalCharacteristic] = Field(default_factory=list)
    thermal_parameters: list[ElectricalCharacteristic] = Field(default_factory=list)
    design_formulas: list[DesignFormula] = Field(default_factory=list)
    power_sequence: list[NoteItem] = Field(default_factory=list)
    external_components: list[ExternalComponent] = Field(default_factory=list)
    interfaces: list[InterfaceSpec] = Field(default_factory=list)
    strapping_and_boot_pins: list[NoteItem] = Field(default_factory=list)
    unused_pin_handling: list[NoteItem] = Field(default_factory=list)
    schematic_rules: list[DesignRule] = Field(default_factory=list)
    missing_source_data: list[MissingSourceItem] = Field(default_factory=list)
    source_conflicts: list[SourceConflict] = Field(default_factory=list)
    cross_check: CrossCheckAudit


class MechanicalDimension(ProvenanceMixin):
    feature: str
    min_val: str = ""
    nominal: str = ""
    max_val: str = ""
    tolerance: str = ""
    unit: str = "mm"
    alt_unit_note: str = ""


class PcbDfmFacts(ProvenanceMixin):
    """Physical manufacturing facts extracted strictly from the manufacturer datasheet."""

    min_via_drill_mm: Optional[float] = None
    has_via_in_pad: bool = False
    min_npth_drill_mm: Optional[float] = None
    recommended_stencil_um: Optional[float] = None
    no_wash_or_ultrasonic_ban: bool = False
    msl_level: str = ""
    board_edge_overhang: bool = False
    antenna_keepout_required: bool = False


class PcbSpec(BaseModel):
    schema_version: str = "3.0"
    part_number: str
    package_or_connector_type: str
    is_polarized: bool = False
    pinout_view: Literal["top_view", "bottom_view", "unspecified"] = "unspecified"
    land_pattern_view: Literal["top_view", "bottom_view", "unspecified"] = "unspecified"
    pin1_location_and_order: str = ""
    pin1_and_polarity_marking: str = ""
    pitch_mm: str = ""
    body_size_mm: str = ""
    max_height_mm: str = ""
    mating_connector_recommendation: str = ""
    dimensions: list[MechanicalDimension] = Field(default_factory=list)
    pcb_cutouts_and_holes: list[NoteItem] = Field(default_factory=list)
    land_pattern_and_pad_notes: list[NoteItem] = Field(default_factory=list)
    stencil_and_solder_mask_notes: list[NoteItem] = Field(default_factory=list)
    thermal_and_via_requirements: list[NoteItem] = Field(default_factory=list)
    high_speed_or_impedance_rules: list[NoteItem] = Field(default_factory=list)
    keepout_and_mechanical_clearance: list[NoteItem] = Field(default_factory=list)
    lceda_footprint_verify_points: list[NoteItem] = Field(default_factory=list)
    dfm_facts: Optional[PcbDfmFacts] = None
    jlc_dfm_alerts: list[str] = Field(default_factory=list)
    pcb_layout_rules: list[DesignRule] = Field(default_factory=list)
    soldering_and_msl_notes: list[NoteItem] = Field(default_factory=list)
    missing_source_data: list[MissingSourceItem] = Field(default_factory=list)
    source_conflicts: list[SourceConflict] = Field(default_factory=list)


class FigureNote(BaseModel):
    figure_id: str
    file_name: str
    source_page: Optional[int] = None
    figure_type: Literal[
        "pinout_diagram",
        "typical_application",
        "block_diagram",
        "mechanical_outline",
        "land_pattern",
        "stencil_pattern",
        "pcb_layout_example",
        "timing_diagram",
        "reflow_profile",
        "other",
    ]
    title: str
    summary: str
    key_observations: list[str] = Field(default_factory=list)


class FiguresNotesFile(BaseModel):
    schema_version: str = "3.0"
    figures: list[FigureNote] = Field(default_factory=list)


class ManifestCounts(BaseModel):
    warnings: int = 0
    conflicts: int = 0
    jlc_dfm_alerts: int = 0
    figures: int = 0


class ManifestV3(BaseModel):
    schema_version: str = "3.0"
    status: Literal["verified", "failed_validation"]
    part_number: str
    manufacturer: str = ""
    designator_hint: str = ""
    designators: list[str] = Field(default_factory=list)
    lcsc_id: str = ""
    selected_variant: str = ""
    device_class: str = ""
    package_or_connector: str = ""
    marking_code: str = ""
    pin_count: int = 0
    has_exposed_pad: bool = False
    omitted_pins: list[str] = Field(default_factory=list)
    source_filename: str = ""
    source_sha256: str = ""
    jlc_capability_version: str = ""
    counts: Optional[ManifestCounts] = None
    has_critical_dfm: bool = False
    spec_hashes: dict[str, str] = Field(default_factory=dict)
    guide_hashes: dict[str, str] = Field(default_factory=dict)
    attempts: Optional[int] = None
    max_attempts: Optional[int] = None
    error_codes: list[str] = Field(default_factory=list)


class AuditFileV3(BaseModel):
    schema_version: str = "3.0"
    part_number: str
    source_filename: str = ""
    source_sha256: str = ""
    expected_device_class: str = ""
    jlc_capability_version: str = ""
    audit_trail: dict[str, Any] = Field(default_factory=dict)
    critical_warnings: list[dict[str, Any]] = Field(default_factory=list)
    source_conflicts: list[dict[str, Any]] = Field(default_factory=list)
    jlc_dfm_alerts: list[str] = Field(default_factory=list)
    validation_history: list[dict[str, Any]] = Field(default_factory=list)
    last_errors: list[dict[str, Any]] = Field(default_factory=list)
    sync_history: list[dict[str, Any]] = Field(default_factory=list)


def export_schemas(target: str = "all") -> dict[str, Any]:
    """Return JSON Schemas for pins, schematic, pcb, figures, or all."""
    mapping: dict[str, type[BaseModel]] = {
        "pins": PinoutResult,
        "schematic": SchematicSpec,
        "pcb": PcbSpec,
        "figures": FiguresNotesFile,
    }
    if target == "all":
        return {k: v.model_json_schema() for k, v in mapping.items()}
    if target not in mapping:
        raise ValueError(f"Unknown schema target '{target}'; expected one of {list(mapping) + ['all']}")
    return {target: mapping[target].model_json_schema()}
