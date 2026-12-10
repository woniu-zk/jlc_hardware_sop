---
name: hw-ds
description: Extract hardware chip, module, discrete, crystal, or electromechanical datasheets (PDF, images, XLSX/CSV/JSON) into verified, EasyEDA Pro & JLCPCB DFM-ready schematic/PCB design specs using the zero-MCP, visual-first `hw-ds` CLI (v3.0 dual-track architecture) and parallel isolated subagents.
---

# `hw-ds` — Visual-First Hardware Datasheet Extractor (EasyEDA Pro v3.0)

`hw-ds` converts raw hardware datasheets (digital/scanned/repaired/encrypted PDFs, images, XLSX/CSV/JSON) into compact, machine-verified, dual-track engineering deliverables with SHA-256 anti-drift verification:

```text
<out_dir>/<part_slug>/
├── manifest.json            # Lightweight index header (~35–45 lines) + dual-track SHA-256 hashes
├── spec/                    # Machine Source-of-Truth & Audit track (validator/renderer/indexer only)
│   ├── pins.json
│   ├── schematic_spec.json
│   ├── pcb_spec.json
│   ├── figures.json         # Single source of truth for figure metadata (no redundant figures_index.json)
│   └── audit.json           # Full audit_trail, warnings, conflicts, jlc_dfm_alerts & sync_history
├── guides/                  # LLM Consumption track (100% deterministically rendered from spec/)
│   ├── pins.csv             # Sole authoritative 13-column pinout table
│   ├── schematic_guide.md   # Schematic design guide (links to pins.csv & ../figures/*.png)
│   └── pcb_guide.md         # PCB & JLCPCB DFM guide (1-line banner summary, full DFM in §7)
└── figures/                 # High-res cropped upright source figures (*.png)
```

Plus board-level `<out_dir>/project_index.json` and `<out_dir>/bom_hardware_summary.md`.

All CLI commands output clean JSON on stdout; errors print to stderr (exit `1` = runtime/IO/hash error, exit `2` = validation gate Error block). From the repository root, run `uv run --project packages/hw-ds hw-ds ...`. An installed `hw-ds` also works from a design workspace.

---

## Core Iron Rules (Mandatory)

### 1. Manufacturer Datasheet Single Source of Truth (防权威倒挂)
- `datasheets_manifest.json` or BOM metadata (`role`, `model`, `package`) is strictly a **locator and reference hint** — NEVER blindly trust it over the manufacturer datasheet.
- Whenever BOM/manifest metadata materially contradicts the original manufacturer datasheet (e.g., BOM says "顶进音 / Top-Port" while the datasheet specifies `Bottom-Port` acoustic hole), **always follow the manufacturer datasheet** and record the discrepancy in `source_conflicts` with `conflict_type: "bom_vs_datasheet"`.

### 2. Zero Main-Context Pollution (主上下文零污染)
- When processing **≥ 2 components** OR a single PDF with **> 12 pages** on a host that supports subagents:
  - The **Main Agent MUST NOT read any PDF text, `_work/pages_text/*`, or page PNG images** into the main conversation context.
  - The Main Agent ONLY:
    1. Runs `hw-ds batch-plan <src_dir> -o <out_dir>` (for directory/project mode) and inspects lightweight `<out_dir>/batch_plan.json` (confirming `missing_datasheets`, `resync_required`, and parallel dispatch groups).
    2. Dispatches parallel isolated subagents — one per group (`complex_ic` = 1:1; `discrete_simple` = 2–4 parts, ≤ 20 combined pages).
    3. Collects compact 5–10 line text receipts from each subagent.
    4. Runs `hw-ds build-project-index <out_dir>` to generate `project_index.json` and `bom_hardware_summary.md`.

### 3. Subagent Capability & Isolation Constraints
- Every dispatched subagent MUST have: **multimodal visual image reading (`read_file` on PNGs) + file read/write + shell command execution**.
- Each subagent operates exclusively on its assigned `<out_dir>/<part_slug>/` directory(ies), writes the 4 Schema v3 JSON files into `<out_dir>/<part_slug>/spec/`, and MUST return ONLY a **5–10 line concise receipt** (part status, pin count, figures count, conflicts/DFM alerts, warnings) to the Main Agent.

---

## Workflow Orchestration

### Before a board-wide extraction

- Missing sources are acquired with the separate Phase 0 CLI `hw-intake` (`doctor` / `fetch` / `add` / `adopt`; contract in [`docs/design-intake/datasheet-acquisition.md`](../../docs/design-intake/datasheet-acquisition.md)). `hw-ds` itself never downloads anything: its subcommands stay offline and deterministic, and only consume `<src_dir>/<filename>`.
- If the input is only board requirements and key part numbers are still missing, use [`hw-design-intake`](../hw-design-intake/SKILL.md) to derive an architecture draft and preliminary BOM. Start with the current BOM when exact part numbers are already available.
- For each selected part, obtain the applicable manufacturer source and check the full ordering code, suffix, and package. Map it to an entry in `datasheets_manifest.json` with `designator`, `model`, `manufacturer`, known `lcsc_id`, `package`, and `filename` relative to `<src_dir>`. Retain selected parts with missing files using `ok: false` and an `error` describing the gap. Keep parts with unselected ordering codes in the intake open items.
- For standalone extraction, start directly with the supplied source in Mode B.

### Mode A: Batch Project Directory (Recommended for PCB/BOM Projects)
1. **Plan**:
   ```bash
   uv run --project packages/hw-ds hw-ds batch-plan <src_dir> -o <out_dir>
   ```
   - Automatically locates `<src_dir>/datasheets_manifest.json` (or pass `--manifest <file>`). Accepts the v2 form written by `hw-intake` (its `source` / `identity` / `attempts` fields are ignored here) and the legacy bare-array form.
   - Resolves files strictly relative to `<src_dir>/<filename>` (ignoring stale historical absolute `path` fields).
   - Preserves all failed/missing entries in `missing_datasheets` (never silently dropped).
   - Supports versioned checkpoint resume (`skip_verified` when `status == "verified"`, `source_sha256`, `schema_version == "3.0"`, AND dual-track `spec_hashes`/`guide_hashes` all match; returns `resync_required` when source PDF is unchanged but `spec/` or `guides/` drifted; pass `--force` to re-run).
2. **Dispatch Parallel Subagents**:
   - Read `<out_dir>/batch_plan.json`.
   - For parts marked `resync_required`, run `uv run --project packages/hw-ds hw-ds sync <out_dir> --src-dir <src_dir> --only-stale` instead of re-running LLM extraction.
   - For each group with remaining `extract` / `resume_or_retry` parts, spawn an isolated subagent using [`references/subagent-prompt.md`](references/subagent-prompt.md) and [`references/schema-v3.md`](references/schema-v3.md).
3. **Aggregate Board-Level Index & Summary**:
   ```bash
   uv run --project packages/hw-ds hw-ds build-project-index <out_dir>
   ```
   - Verifies dual-track SHA-256 hashes on every part; any drifted part is hard-intercepted as `status: "stale_guides"` in `failed_or_unverified` and excluded from `by_designator` / `by_lcsc_id`.
   - Produces `<out_dir>/project_index.json` (with `guides_dir` pointers) and `<out_dir>/bom_hardware_summary.md` (4 board-level design tables).

### Mode B: Single Component
- If PDF `≤ 12` pages, either dispatch 1 subagent or run the 6-step loop directly.
- If PDF `> 12` pages and subagents are supported, dispatch 1 isolated subagent with [`references/subagent-prompt.md`](references/subagent-prompt.md).

### Mode C: Safe Manual Edits to `spec/*.json` (Strict Offline Sync)
- If a human or engineer manually corrects a field in `<part_dir>/spec/*.json` after `_work/` has been cleaned:
  ```bash
  uv run --project packages/hw-ds hw-ds sync <part_dir> --source <datasheets/part.pdf>
  # Or batch sync all drifted parts:
  uv run --project packages/hw-ds hw-ds sync <out_dir> --src-dir <datasheets> --only-stale
  ```
- `hw-ds sync` verifies `source_sha256`, rebuilds temporary `_work/` text/table indices without re-rendering page PNGs, re-runs full **E01–E12 (including `E11_VALUE_GROUNDING`)**, and refreshes `guides/*`, `manifest.json` hashes, and `spec/audit.json.sync_history` only on 0 Error.

### Mode D: Fallback for Hosts Without Subagents
- Process at most **1–2 components per session**.
- Immediately run `hw-ds render <part_dir>` after finishing each component so verified output is persisted and `_work/` is cleaned.
- Prompt the user to run `/compact` or start a fresh session before continuing; `hw-ds batch-plan` will automatically skip already verified parts.

---

## CLI Quick Reference (9 Subcommands)

All nine subcommands are local and offline. Datasheet acquisition is deliberately **not** one of them: run the Phase 0 `hw-intake` CLI first (`doctor` / `fetch` / `add` / `adopt`), then feed its `datasheets_manifest.json` to `batch-plan` below.

| Command | Purpose |
|---|---|
| `hw-ds inspect <input...> -o <part_dir> [--designator ...] [--lcsc-id ...] [--variant ...] [--role-hint ...] [--expected-class ...]` | Decrypt/repair PDF, extract block text & span-level tables (Symbol ASCII + PUA cleaned), detect Type3 fonts & dual-class vector CAD pages, auto-render `≤ 12` page PDFs to `_work/page_renders/` |
| `hw-ds render-pages <pdf> -o <part_dir> --pages "1-5,26-28" [--dpi 200\|300] [--max-dim 3600] [--grid]` | Render selected pages with 0–1000 ruler border (`--grid`) and log to `_work/rendered_pages.json` |
| `hw-ds crop-figure <source> -o <part_dir> --id fig_01 [--page N] --mode full\|crop [--bbox x0,y0,x1,y1] [--rotate 0\|90\|180\|270] [--dpi 220\|300] [--trim] --type <type> --title "..."` | Crop/rotate from original PDF or image into `figures/` with 1.5% safety margin and SHA-256 deduplication |
| `hw-ds schemas [pins\|schematic\|pcb\|figures\|all]` | Print exact Schema v3 Pydantic v2 JSON Schema |
| `hw-ds render <part_dir> [--keep-work] [--max-attempts 3]` | Run E01–E12 / W01–W11 gates on `spec/*.json` + deterministic JLCPCB DFM rules; exit `2` on Error (writes slim `failed_validation` manifest + `spec/audit.json` on attempt 3 and keeps `_work/`); exit `0` renders `guides/*`, slim `manifest.json` (with dual-track SHA-256 hashes), `spec/audit.json`, and deletes `_work/` |
| `hw-ds sync <target> (--source <file> \| --src-dir <dir>) [--only-stale] [--keep-work]` | Strictly revalidate E01–E12 (including `E11_VALUE_GROUNDING`) against the original datasheet PDF without LLM calls, then refresh `guides/*` and hashes |
| `hw-ds migrate-v3 <target> --src-dir <datasheets> [--dry-run] [--keep-work]` | One-time migration of legacy v2.0 `extracted/` directories into v3.0 dual-track layout with full E01–E12 re-verification |
| `hw-ds batch-plan <src_dir> -o <out_dir> [--manifest ...] [--force] [--max-group-size 4]` | Build parallel dispatch plan + `expected_device_class` + `missing_datasheets` + hash-verified resume (`skip_verified` / `resync_required`) |
| `hw-ds build-project-index <out_dir>` | Verify dual-track hashes (hard-intercepting drifted parts as `stale_guides`), build `project_index.json` (with `guides_dir`) and 4-table `bom_hardware_summary.md` |

---

## Downstream EasyEDA Pro (立创EDA 专业版) Consumption Protocol

Use progressive disclosure strictly on the **Consumption Track (`guides/` + `figures/`)** — never load `spec/*.json` during normal design work:

1. **Step 1 — Board Kickoff**: Read `<out_dir>/bom_hardware_summary.md` and `<out_dir>/project_index.json`. Immediately address any `stale_guides` (run `hw-ds sync`), `missing_datasheets`, power/current budgets, I2C address collisions, and `bom_vs_datasheet` / `datasheet_internal` conflicts.
2. **Step 2 — Component Lookup**: Resolve any single designator (`by_designator["Q4"]`) or LCSC part number (`by_lcsc_id["C5122001"]`) directly to its `guides_dir` (`<part_slug>/guides`).
3. **Step 3 — EasyEDA Pro Library Differential Audit**: After placing a system library component by `Cxxxxxx`, verify:
   - Pin numbering, voltage ratings, power domains, exposed thermal pads, wiring notes, and ERC `unconnected_action` (`X` markers) against **`guides/pins.csv`** (the sole authoritative 13-column pin table);
   - Pad count, **Top View vs Bottom View** orientation, Pin 1 location, and polarity marking against **`guides/pcb_guide.md`** (`lceda_footprint_verify_points`) and `figures/*.png`;
   - Manually add features commonly missing from library footprints: acoustic ports, NPTH locator holes, thermal via arrays, board-edge overhang, and antenna all-layer keepouts.
4. **Step 4 — Schematic & PCB Execution**:
   - **Schematic capture / ERC**: load **`guides/pins.csv` + `guides/schematic_guide.md`** + schematic `figures/*.png`.
   - **PCB layout / DRC / JLCPCB DFM sign-off**: load **`guides/pcb_guide.md`** (1-line DFM banner + full DFM section) + PCB `figures/*.png`.
