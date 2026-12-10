# `hw-ds` — Next-Gen Visual-First Hardware Datasheet Extractor (EasyEDA Pro v3.0)

Zero-MCP, zero-JDK, zero-OCR-model Python CLI and Agent Skill built for **EasyEDA Pro (立创EDA 专业版) + LCSC (立创商城) + JLCPCB PCB/SMT** pre-design hardware workflows, featuring a **v3.0 Dual-Track Architecture (`spec/` vs `guides/`)** with SHA-256 anti-drift verification.

## v3.0 Dual-Track Part Layout

```text
extracted/<part_slug>/
├── manifest.json            # Slim index header (~35–45 lines) + dual-track SHA-256 hashes
├── spec/                    # Machine Source-of-Truth & Audit track
│   ├── pins.json
│   ├── schematic_spec.json
│   ├── pcb_spec.json
│   ├── figures.json         # Single source of truth for figure metadata
│   └── audit.json           # Full audit_trail, warnings, conflicts, jlc_dfm_alerts & sync_history
├── guides/                  # Deterministic LLM Consumption track (LF line endings)
│   ├── pins.csv             # Sole authoritative 13-column pinout table
│   ├── schematic_guide.md   # Schematic design guide (links to pins.csv & ../figures/*.png)
│   └── pcb_guide.md         # PCB & JLCPCB DFM guide (1-line banner summary, full DFM in §7)
└── figures/                 # High-resolution cropped source figures (*.png)
```

## Key Capabilities

- **4 Lightweight Dependencies Only**: `pymupdf`, `pydantic`, `pillow`, `openpyxl` — no JDK 17, no MCP daemon, no heavy OCR runtimes.
- **Resilient Unified Inspector (`hw-ds inspect`)**:
  - Auto-unlocks permission-encrypted PDFs (empty user password) and auto-repairs corrupted PDFs with trailing garbage bytes (`_work/repaired.pdf`).
  - Dual-class vector CAD detection (`is_zero_text_vector_page` + `has_non_table_vector_graphics`) so pure-vector mechanical/land-pattern pages are never missed.
  - Font-aware PUA & Symbol normalization (`Symbol` `\uf06c -> λ` vs `Wingdings` `\uf06c -> •` vs unknown font `[UNMAPPED:U+XXXX]` never guessed) and Type3 untrusted font detection.
  - Reading-block text extraction + span-level `page.find_tables()` Markdown export + Image/XLSX/CSV/JSON (`paramVOList`) support.
- **Coordinate-Exact Rendering & Cropping (`render-pages` / `crop-figure`)**:
  - Anchored strictly to PyMuPDF `page.rect` (natively immune to `/Rotate` and non-zero `CropBox`).
  - `0–1000` normalized coordinates with 28px ruler borders (`--grid`), automatic `1.5%` safety margin, `--max-dim` OOM clamping, upright rotation (`--rotate`), unified PDF/image cropping, and SHA-256 deduplication.
- **Schema v3 & Machine-Verifiable Two-Tier Gates (`hw-ds render` / `hw-ds sync`)**:
  - Captures EasyEDA Pro ERC (`unconnected_action`), Top/Bottom view orientation, Pin-1 polarity, `lceda_footprint_verify_points`, deterministic dated JLCPCB DFM engine (`PcbSpec.dfm_facts` → `jlc_dfm_alerts`), `source_conflicts`, and `missing_source_data`.
  - Enforces 12 hard Error gates (`E01–E12`, including `E11_VALUE_GROUNDING` numeric grounding and `E12_EXEMPTION_AUDIT`) and 11 Warning gates (`W01–W11`), splits slim `manifest.json` (~35–45 lines) from `spec/audit.json`, records dual-track `spec_hashes` / `guide_hashes`, and auto-cleans `_work/`.
  - `hw-ds sync` enables safe offline re-rendering after manual `spec/*.json` edits by rebuilding temporary `_work/` from the original PDF and re-running full E01–E12 (including `E11`) without LLM calls.
- **Project Batch Planning, Drift Hard-Blocking & Dual Inverted Index (`batch-plan` / `build-project-index`)**:
  - Strict relative `filename` resolution, explicit `missing_datasheets` retention, generic complexity grouping (`complex_ic` 1:1 vs `discrete_simple` 2–4:1), and hash-verified resume (`skip_verified` / `resync_required`).
  - `build-project-index` verifies dual-track hashes on every part, hard-intercepting any drifted part as `stale_guides` out of `by_designator` / `by_lcsc_id`, and generates `project_index.json` (with `guides_dir`) + `bom_hardware_summary.md` (4 board-level summary tables).

## Installation & Testing

Run these commands from the repository root.

```bash
uv sync --project packages/hw-ds --extra dev
uv run --project packages/hw-ds --extra dev pytest -v packages/hw-ds
uv run --project packages/hw-ds hw-ds --version
```

## Quick Usage

```bash
# 1. Plan batch extraction for a project datasheets directory
uv run --project packages/hw-ds hw-ds batch-plan <datasheet-input-dir> -o <extracted-output-dir>

# 2. Single-part inspection & rendering
uv run --project packages/hw-ds hw-ds inspect <datasheet-input-dir>/U3_TPS63020DSJR_C15483.pdf -o <extracted-output-dir>/U3_TPS63020DSJR --designator U3 --lcsc-id C15483
uv run --project packages/hw-ds hw-ds render-pages <datasheet-input-dir>/U3_TPS63020DSJR_C15483.pdf -o <extracted-output-dir>/U3_TPS63020DSJR --pages "1-5,19,26-28" --dpi 200 --grid
uv run --project packages/hw-ds hw-ds crop-figure <datasheet-input-dir>/U3_TPS63020DSJR_C15483.pdf -o <extracted-output-dir>/U3_TPS63020DSJR --id fig_01 --page 28 --mode full --type land_pattern --title "VSON-14 Land Pattern"

# 3. Print Schema v3 and validate/render part deliverables (after writing spec/*.json)
uv run --project packages/hw-ds hw-ds schemas all
uv run --project packages/hw-ds hw-ds render <extracted-output-dir>/U3_TPS63020DSJR

# 4. Strictly re-validate & re-render after manual edits to spec/*.json
uv run --project packages/hw-ds hw-ds sync <extracted-output-dir>/U3_TPS63020DSJR --source <datasheet-input-dir>/U3_TPS63020DSJR_C15483.pdf
uv run --project packages/hw-ds hw-ds sync <extracted-output-dir> --src-dir <datasheet-input-dir> --only-stale

# 5. One-time migration of legacy v2.0 extracted/ to v3.0
uv run --project packages/hw-ds hw-ds migrate-v3 <extracted-output-dir> --src-dir <datasheet-input-dir> [--dry-run]

# 6. Build board-level index & 4 summary tables (with drift hard-blocking)
uv run --project packages/hw-ds hw-ds build-project-index <extracted-output-dir>
```

## Agent Skill

See [`skills/hw-ds/SKILL.md`](../../skills/hw-ds/SKILL.md) for the full Main Agent + Parallel Subagent orchestration protocol and EasyEDA Pro downstream handoff specification.
