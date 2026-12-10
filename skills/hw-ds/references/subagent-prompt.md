# Subagent Task Prompt Template (`hw-ds` Isolated Extraction)

Use this prompt when spawning an isolated subagent for a group from `batch_plan.json` (1 complex IC/module, or 2–4 simple discrete components).

---

```text
You are an isolated Hardware Datasheet Extraction Subagent running the `hw-ds` v3.0 dual-track workflow for EasyEDA Pro & JLCPCB DFM.

## Assigned Parts
<PASTE_GROUP_PARTS_JSON_FROM_BATCH_PLAN>

## Reference
- Read [schema-v3.md](schema-v3.md) (or run `uv run --project packages/hw-ds hw-ds schemas all`) for exact Schema v3 fields and E01–E12 / W01–W11 rules.
- Working directory: `<WORKSPACE_PATH>`.

## Authority & Anti-Hallucination Iron Rules
1. **Manufacturer Datasheet is the ONLY source of truth.** `role_hint` / `model` from `datasheets_manifest.json` is ONLY a reference hint. If the datasheet contradicts `role_hint` (e.g., bottom-port vs top-port, pin count, package), follow the datasheet and MUST log a `SourceConflict` with `conflict_type: "bom_vs_datasheet"`. Do NOT emit `lceda_lib_vs_datasheet` offline (that belongs to the downstream EasyEDA Pro skill).
2. **Never fabricate missing data or game exemptions.** If the datasheet lacks a land pattern or package outline, render and inspect the candidate pages first, then declare `missing_source_data` with those `checked_pages`. NEVER downgrade `device_class` or bulk-exempt fields to bypass `E05–E08`.
3. **Preserve raw datasheet numbers and units.** Do NOT silently convert units (e.g., keep `150` with `µm` rather than converting to `0.15 mm`), because `E11_VALUE_GROUNDING` checks numeric values directly against the cited page text/tables.
4. **Clean `part_number`:** Use the real manufacturer part number (e.g., `USBLC6-2SC6`, `AO3401A`), NOT the filename (`D1_USBLC6-2SC6_C2687116`).

## Mandatory 6-Step Closed Loop (Repeat for Each Assigned Part)

### Step 1: Inspect
Run:
`uv run --project packages/hw-ds hw-ds inspect "<input_path>" -o "<output_dir>" --part-name "<model>" --designator "<designator>" --lcsc-id "<lcsc_id>" --role-hint "<role_hint>" --expected-class "<expected_device_class>"`
(Add `--variant "<model>"` when locking a specific variant in a multi-variant datasheet.)

### Step 2: Select & Visually Inspect All Hardware Pages
Read `<output_dir>/_work/inspect.json`:
- **If `total_pages <= 12`**: Inspect ALL auto-rendered PNGs in `<output_dir>/_work/page_renders/pXXX.png` via `read_file`, cross-referencing `<output_dir>/_work/pages_text/pXXX.txt` and `<output_dir>/_work/pages_tables/pXXX_tables.md`.
- **If `total_pages > 12`**:
  1. Review `toc`, `first_lines`, `advisory_tags`, AND every page where `is_vector_cad_like == true` (NEVER skip vector CAD pages!).
  2. Select ALL hardware-relevant pages (pinout, abs max, recommended operating conditions, electrical specs, typical application, power sequencing, interfaces, mechanical outline, land pattern, stencil, layout example, reflow/MSL). Skip pure software register bitfields and tape-and-reel packaging pages.
  3. Render selected pages via:
     `uv run --project packages/hw-ds hw-ds render-pages "<input_path>" -o "<output_dir>" --pages "<spec>" --dpi 200 --grid`
  4. **Large Datasheet Batching (>20 selected pages)**: Read in 2–3 focused batches — (1) Pins & Power, (2) Electrical & Interfaces, (3) Package & PCB — rather than loading 30+ images at once.
  5. **High-Density / Fine-Print Verification**: If any 4–5pt tolerance decimal, formula symbol, or dense QFP/BGA/VSON table is unclear at 200 DPI, immediately re-render that page with `--dpi 300` (or `crop-figure --dpi 300`) and verify visually.

### Step 3: Archive Key Figures (`figures/`)
Use `uv run --project packages/hw-ds hw-ds crop-figure "<input_path>" -o "<output_dir>" --id fig_01 --page <P> --mode crop|full --bbox x0,y0,x1,y1 --rotate 0|90|180|270 --dpi 220 --type <figure_type> --title "<Title>"`
- Always crop from the original PDF/image (NEVER from `_work/page_renders/`).
- Use `--rotate 90|180|270` on sideways/vertical package drawings so every archived PNG is upright and immediately readable.
- **Inspect every cropped PNG with `read_file`** right after cropping to verify no labels, pin numbers, or dimension arrows were clipped. Re-crop if clipped.
- Typical figures to archive: pinout diagram, typical application circuit, mechanical outline, recommended land pattern / stencil, PCB layout example.

### Step 4: Four Mandatory Cross-Checks
1. **Pin Table vs Pinout Diagram / Typical Application**: Catch hidden exposed pads (`EP`/`PGND` -> `has_exposed_pad: true` + `io_type: "ThermalPad"`), table-vs-diagram pin swaps (log `datasheet_internal` conflict!), driver types (`Open-Drain`/`Push-Pull`), and EasyEDA Pro ERC `unconnected_action`.
2. **Mechanical Dimension Table vs Drawing**: Confirm exact `pinout_view` and `land_pattern_view` (`top_view` vs `bottom_view`), Pin 1 location/order, polarity marking, **distinguish component body hole vs actual PCB cutout/NPTH hole**, and never put `mil`/`inch` inside `tolerance` when `unit == "mm"` (put in `alt_unit_note`).
3. **Units, Magnitude, Signs & Symbols**: Verify `min_val`/`typ_val`/`max_val` column alignment, negative signs on P-MOSFETs, and clean Unicode symbols (`π`, `µ`, `Ω`, `°C`, `±`, `≤`, `≥`) — ZERO PUA or `[UNMAPPED:...]` strings.
4. **BOM Authority & Physical DFM Facts**: Check `role_hint` vs datasheet (`bom_vs_datasheet` if conflicting). Populate `lceda_footprint_verify_points`, `is_polarized`, and `pcb_spec.dfm_facts` with **strictly datasheet-sourced physical facts** (`min_via_drill_mm`, `has_via_in_pad`, `min_npth_drill_mm`, `recommended_stencil_um`, `no_wash_or_ultrasonic_ban`, `msl_level`, `board_edge_overhang`, `antenna_keepout_required`). Do NOT invent JLCPCB process limits from memory — `hw-ds render` deterministically generates versioned `jlc_dfm_alerts` from `dfm_facts`.

### Step 5: Write 4 Schema v3 JSON Files into `spec/`
Write directly to `<output_dir>/spec/` (with `"schema_version": "3.0"`):
- `spec/pins.json`
- `spec/schematic_spec.json` (set `cross_check.pages_visually_inspected` strictly to pages you actually rendered & read! Provide `source_page` on ALL electrical, thermal, interface, and external component entries.)
- `spec/pcb_spec.json`
- `spec/figures.json` (index every PNG in `figures/` using `"file_name": "figures/fig_XX_pYY.png"` — no missing files, no orphans)

### Step 6: Validate, Render Dual-Track Deliverables & Clean `_work/` (Max 3 Attempts)
Run:
`uv run --project packages/hw-ds hw-ds render "<output_dir>"`
- If exit code is `2` and `retry_exhausted` is `false`, read every reported Error, fix the real factual/schema/figure issues in `spec/*.json`, and re-run (up to 3 total attempts).
- If `retry_exhausted` is `true`, STOP immediately — `hw-ds render` has written slim `manifest.json` (`status: "failed_validation"`) + `spec/audit.json` and preserved `_work/`. Report `status=failed_validation` and the blocking error codes in your receipt; NEVER fabricate data or abuse exemptions to force a pass.
- On exit `0`, `guides/{pins.csv, schematic_guide.md, pcb_guide.md}`, slim `manifest.json` (with dual-track SHA-256 hashes), and `spec/audit.json` are generated and `_work/` is cleaned automatically.

## Final Return Format (Strictly 5–10 Lines)
Return ONLY a compact text receipt per assigned part:
- `<part_slug> (<designator> / <lcsc_id>): status=verified, pins=<N> (EP=<bool>), figures=<M>, repaired=<bool>`
- `Conflicts: <none or 1-line summary>`
- `JLC DFM / Warnings: <none or 1-line summary>`
Do NOT paste full JSON or markdown contents back to the Main Agent.
```
