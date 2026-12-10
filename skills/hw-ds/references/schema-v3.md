# Schema v3 Quick Reference & Anti-Hallucination Guide

Use `uv run --project packages/hw-ds hw-ds schemas all` to inspect exact JSON Schema definitions. Every part directory MUST contain 4 Schema v3 JSON files inside **`spec/`** before running `hw-ds render <part_dir>`:
- `spec/pins.json` (`PinoutResult`, `schema_version: "3.0"`)
- `spec/schematic_spec.json` (`SchematicSpec`, `schema_version: "3.0"`)
- `spec/pcb_spec.json` (`PcbSpec`, `schema_version: "3.0"`)
- `spec/figures.json` (`FiguresNotesFile`: `{"schema_version": "3.0", "figures": [...]}`)

> Note: `figures_notes.json` and `figures_index.json` are removed in v3.0. `spec/figures.json` is the single source of truth for figure metadata, while `file_name` inside `spec/figures.json` remains relative to `<part_dir>/` (e.g., `"figures/fig_01_p01.png"`).

---

## Key Enumerations

- **`device_class`**: `"ic" | "module" | "discrete" | "passive_crystal" | "electromechanical" | "display" | "connector"`
- **`PinEntry.io_type`**: `"Power" | "Ground" | "Input" | "Output" | "Bidirectional" | "Analog" | "RF" | "NC" | "ThermalPad" | "Mechanical" | "Passive"`
- **`PinEntry.unconnected_action`** (EasyEDA Pro ERC mapping):
  - `""` — normal connected pin or unspecified
  - `"mark_nc_x"` — place EasyEDA Pro `X` (No Connect) flag on unused pin
  - `"tie_to_gnd"` — unused pin MUST be tied to GND
  - `"tie_to_vdd"` — unused pin MUST be tied to VDD/VCC
  - `"must_leave_floating"` — reserved/factory-test pin MUST float (never ground!)
  - `"see_note"` — conditional handling documented in `schematic_note`
- **`CheckStatus`**: `"passed" | "conflict_found" | "not_applicable_no_source"`
- **`SourceConflict.conflict_type`**: `"datasheet_internal" | "bom_vs_datasheet" | "lceda_lib_vs_datasheet"`
- **`PcbSpec.pinout_view` / `land_pattern_view`**: `"top_view" | "bottom_view" | "unspecified"`
- **`FigureNote.figure_type`**: `"pinout_diagram" | "typical_application" | "block_diagram" | "mechanical_outline" | "land_pattern" | "stencil_pattern" | "pcb_layout_example" | "timing_diagram" | "reflow_profile" | "other"`

---

## Hard Error Gates (E01–E12) — Exit Code 2 Blocks Delivery (Max 3 Attempts)

| Code | Rule & How to Satisfy |
|---|---|
| `E01_PROVENANCE` | Every `PinEntry`, `PowerRail`, `ElectricalLimit`, `ElectricalCharacteristic`, `thermal_parameters`, `ExternalComponent`, `InterfaceSpec`, `MechanicalDimension`, `DesignFormula`, `DesignRule`, and `SourcedNote` MUST set an in-range `source_page` (`1..total_pages`) or a concrete `source_location` (e.g. `"p.5 §6.2"`, `"Table 3"` — generic placeholders like `"datasheet"` are rejected). |
| `E02_PIN_INTEGRITY` | `pins` non-empty; `pin_count == len(pins)`; no duplicate `pin_number`; **NO merged pins** like `"3, 4"`, `"1-4"`, `"1/2"` (compound names like `S1-1`, `SH-1`, `A1`, `EP` are allowed); **`has_exposed_pad` MUST match presence of `io_type == "ThermalPad"`** (true ↔ at least one ThermalPad; false ↔ zero ThermalPad). |
| `E03_NO_PUA_GARBAGE` | Zero raw PUA (`U+E000–U+F8FF`), `U+FFFD`, `U+FFFF`, or `[UNMAPPED:U+XXXX]` anywhere in the 4 `spec/*.json` files. Replace with visually verified Unicode (`µ`, `Ω`, `±`, `°`, `≤`, `≥`, `π`, `λ`, `×`). |
| `E04_UNIT_TOLERANCE_SANITY` | When `unit == "mm"`, `tolerance` MUST NOT contain `mil` / `inch` / `in` (put imperial equivalents in `alt_unit_note`, e.g., `"150 mil"`). At least one of `min_val` / `nominal` / `max_val` must be non-empty. |
| `E05_ABS_MAX_REQUIRED` | Required for `ic`, `module`, `discrete` (exempt only if `missing_source_data` declares `field: "abs_max_ratings"` with rendered `checked_pages`). |
| `E06_POWER_RAIL_BOUNDS` | Required for `ic`, `module`; primary rail (`power_rails[0]`) cannot have both `voltage_min` and `voltage_max` empty (exempt via `missing_source_data` `field: "power_rails"` with rendered `checked_pages`). |
| `E07_ELECTRICAL_SPECS` | `key_electrical_characteristics` non-empty unless `missing_source_data` declares `field: "key_electrical_characteristics"` with rendered `checked_pages`. |
| `E08_PCB_DIMS_OR_DECLARED` | `pcb_spec.dimensions` non-empty unless `pcb_spec.missing_source_data` declares `field: "package_mechanical_outline"` with rendered `checked_pages`. |
| `E09_FIGURE_INTEGRITY` | Every `file_name` in `spec/figures.json` must exist as a valid non-empty PNG in `figures/`; zero unindexed orphan PNGs in `figures/`; zero duplicate SHA-256 PNGs. |
| `E10_CROSS_CHECK_GATE` | All 3 `cross_check` statuses set (`not_applicable_no_source` requires `na_reasons[<field>]`); `pages_visually_inspected` non-empty and MUST be a subset of `_work/rendered_pages.json`; any cited `is_scanned_like` or `has_unmapped_glyphs` page MUST have been rendered. |
| `E11_VALUE_GROUNDING` | On digital trusted pages, numeric values & signs in `absolute_maximum_ratings`, `power_rails`, `key_electrical_characteristics`, `thermal_parameters`, and `pcb.dimensions` MUST match numeric tokens in that page's cleaned text/tables (keep original datasheet numbers/units; scanned/unmapped/Type3-font pages downgrade to `W09`). Enforced both during `hw-ds render` and offline `hw-ds sync`. |
| `E12_EXEMPTION_AUDIT` | `missing_source_data` exemptions for `E05–E08` MUST list rendered `checked_pages` covering any matching `advisory_tags` pages; `ic`/`module` cannot exempt ≥ 3 core gates simultaneously; downgrading `device_class` from `expected_device_class` (`ic`/`module`) requires `class_override_reason`. |

---

## Key Warning Gates (W01–W11) — Archived in `spec/audit.json` & Surfaced in Guide Banners

- `W01_UNINSPECTED_CAD_PAGE`: Vector CAD page (`is_vector_cad_like == true`) neither visually inspected nor cited.
- `W02_MISSING_LAND_PATTERN`: `land_pattern_and_pad_notes` empty with `missing_source_data` declaring `pcb_land_pattern` → warns to verify EasyEDA Pro library footprint via IPC-7351.
- `W03_SOURCE_CONFLICTS`: Any `source_conflicts` entry is promoted to `spec/audit.json` (count in `manifest.json`) and top `> [!WARNING]` banners in BOTH `guides/schematic_guide.md` and `guides/pcb_guide.md`.
- `W04_PART_NUMBER_FILENAME`: `part_number` looks like a decorated filename (e.g., `D1_USBLC6-2SC6_C2687116`) — use clean model name `USBLC6-2SC6`.
- `W05_MULTI_VARIANT_AMBIGUITY`: Multiple `available_variants_in_source` without `selected_variant` or `lcsc_id`.
- `W06_PIN_NUMBER_GAP`: Numeric pin gap not listed in `omitted_pins` (Warning only — NEVER invent fake pins!).
- `W07_UNMATCHED_PIN_REF`: `external_components.connected_pins` references a pin not matching any `pin_number` or `pin_name` in `spec/pins.json`.
- `W08_VIEW_ORIENTATION_MISSING`: `pinout_view` or `land_pattern_view` left `"unspecified"` on IC/module/display or polarized (`is_polarized: true`) / acoustic part.
- `W09_VALUE_GROUNDING_UNVERIFIED`: Numeric values cited from a scanned, unmapped-glyph, or Type3-font page could not be text-verified.
- `W10_DEVICE_CLASS_OVERRIDE`: `pins.device_class` differs from `expected_device_class`.
- `W11_OFFLINE_LCEDA_CONFLICT`: `lceda_lib_vs_datasheet` logged offline; must be verified downstream against the live EasyEDA Pro library.

---

## Dual-Track Anti-Drift Contract

- `manifest.json` (~35–45 lines) stores SHA-256 hashes for all 4 `spec/*.json` source files (`spec_hashes`) and all 3 `guides/*` rendered files (`guide_hashes`).
- Detailed `audit_trail`, `critical_warnings`, `source_conflicts`, `jlc_dfm_alerts`, `last_errors`, and `sync_history` live in `spec/audit.json`.
- Never manually edit `guides/*`. If `spec/*.json` is edited after extraction, run `uv run --project packages/hw-ds hw-ds sync <part_dir> --source <pdf>` to re-run E01–E12 and refresh `guides/*` + hashes. Otherwise `hw-ds build-project-index` hard-blocks the part as `stale_guides`.

---

## Anti-Hallucination & JLCPCB DFM Checklist

1. **Never fabricate missing data**: If the datasheet omits a recommended land pattern or package outline, render & inspect candidate pages, leave the corresponding array empty, and add a `MissingSourceItem` with `checked_pages`.
2. **Body Hole vs PCB Cutout**: For MEMS microphones, encoders, or switches, explicitly distinguish the **component body aperture** from the **actual PCB cutout / acoustic port / NPTH locator hole** in `pcb_cutouts_and_holes`.
3. **Top View vs Bottom View & Polarity**: Set `is_polarized: true` for diodes, LEDs, microphones, polarized capacitors, etc., and verify exact Top/Bottom View captions.
4. **Physical DFM Facts (`pcb_spec.dfm_facts`)**: Record ONLY physical facts from the datasheet (`min_via_drill_mm`, `has_via_in_pad`, `min_npth_drill_mm`, `recommended_stencil_um`, `no_wash_or_ultrasonic_ban`, `msl_level`, `board_edge_overhang`, `antenna_keepout_required`). `hw-ds render` deterministically compares them against the dated JLCPCB capability baseline (`JLC-2026-Q4`) to produce `jlc_dfm_alerts`.
5. **Preserve Exact Signs & Numbers**: Keep negative signs on P-MOSFET parameters (`VDS = -30V`, `VGS(th)`), do NOT convert units silently, and verify `min_val` vs `typ_val` vs `max_val` column alignment visually against the rendered page PNG.
