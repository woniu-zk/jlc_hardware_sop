# ES7210 — PCB & DFM Design Guide

> [!WARNING]
> - **[datasheet_internal] Pin 3 / Pin 4 assignment (CDATA vs CCLK)**: p.2 §1 Pin Description Table lists 'CCLK, CDATA' paired with '3, 4' (implying CCLK=3, CDATA=4) vs p.2 §1 Pinout Diagram AND p.3 §2 Typical Application Circuit both explicitly assign Pin 3 = CDATA and Pin 4 = CCLK → Follow p.2 Pinout Diagram and p.3 Typical Application Circuit (2-to-1 agreement): Pin 3 = CDATA, Pin 4 = CCLK. Double-check against EasyEDA Pro symbol before routing I2C.
> - **[datasheet_internal] Pin 33 Exposed Thermal Pad (PGND) omitted from §1 Pinout**: p.2 §1 Pinout Diagram and Pin Description Table list only pins 1-32 and omit the exposed pad vs p.3 §2 Typical Application Circuit explicitly shows Pin 33 (PGND) connected to AGND, and p.10 §7 Package Outline specifies a 2.8 × 2.8 mm Exposed Die Attach Pad → Include Pin 33 (PGND, io_type='ThermalPad') tied to AGND and verify the EasyEDA Pro QFN-32 footprint includes the 2.8 × 2.8 mm exposed pad.
> - **[JLC DFM]** [JLC-2026-Q4] 细间距引脚 pitch=0.40mm ≤ 0.40mm — see §6
> - **Missing Source (`pcb_land_pattern`)**: Datasheet Rev 9.1 p.10 provides only the QFN-32 package mechanical outline and dimensions; no recommended PCB land pattern, solder mask, or stencil aperture drawing is provided.
> - **Missing Source (`soldering_and_msl`)**: Datasheet Rev 9.1 does not specify reflow soldering profile or Moisture Sensitivity Level (MSL).
> - **[W02_MISSING_LAND_PATTERN]** 源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核
> - **[W08_VIEW_ORIENTATION_MISSING]** pinout_view='top_view' / land_pattern_view='unspecified' unspecified; verify Top/Bottom view to prevent footprint mirroring

## 1. Package & View Orientation

- **Package / Connector**: `QFN-32 (4.0 × 4.0 × 0.75 mm, 0.4 mm pitch, 2.8 × 2.8 mm Exposed Pad)`
- **Pinout View**: `top_view` | **Land Pattern View**: `unspecified`
- **Pin 1 Location & Order**: Top View (p.2 & p.10): Pin 1 is at top-left edge, numbered counter-clockwise (1-8 left, 9-16 bottom, 17-24 right, 25-32 top; Pin 33 is center Exposed Die Attach Pad). Bottom View (p.10): Pin 1 at bottom-left corner (chamfered EP corner), numbered clockwise.
- **Pin 1 / Polarity Marking**: Top surface Pin 1 dot in top-left corner (Top View); 45° chamfer on Pin 1 corner of bottom Exposed Die Attach Pad (Bottom View, p.10).
- **Pitch**: `0.4 mm` | **Body**: `4.0 × 4.0 mm` | **Max Height**: `0.8 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Total Thickness (A) | 0.7 | 0.75 | 0.8 |  | mm | Visually verified on 300 DPI 270°-rotated crop fig_04_p10.png | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Stand Off (A1) | 0 | 0.02 | 0.05 |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Mold Thickness (A2) |  | 0.55 |  |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Lead Frame Thickness (A3) |  | 0.203 |  | REF | mm | 0.203 REF | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Lead Width (b, 32X) | 0.15 | 0.2 | 0.25 |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Body Size X (D) |  | 4 |  | BSC | mm | 4 BSC; package edge tolerance aaa = 0.1 mm | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Body Size Y (E) |  | 4 |  | BSC | mm | 4 BSC; package edge tolerance aaa = 0.1 mm | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Lead Pitch (e) |  | 0.4 |  | BSC | mm | 0.4 BSC | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Exposed Pad Size X (D2) | 2.7 | 2.8 | 2.9 |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Exposed Pad Size Y (E2) | 2.7 | 2.8 | 2.9 |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Lead Length (L, 32X) | 0.2 | 0.3 | 0.4 |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Lead Tip to Exposed Pad Edge (K, 32X) |  | 0.3 |  | REF | mm | 0.3 REF; checks (4.0 - 2.8)/2 - 0.3 = 0.30 mm | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Package Edge Tolerance (aaa) |  | 0.1 |  |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Mold Flatness (ccc) |  | 0.1 |  |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Coplanarity (eee) |  | 0.08 |  |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Lead Offset (bbb) |  | 0.1 |  |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |
| Exposed Pad Offset (fff) |  | 0.1 |  |  | mm |  | p.10 §7 Package Dimension Table (embedded raster image, visually verified via fig_04_p10.png) |

## 3. Land Pattern, Stencil & Solder Mask

- **Stencil/Mask**: Fine 0.4 mm lead pitch (lead width b = 0.20 mm nom, 0.25 mm max) leaves narrow inter-pad clearance (~0.20 mm nominal between pads). Verify solder mask bridge / expansion on the EasyEDA Pro QFN-32 footprint against JLCPCB solder mask dam capability (0.10 mm min for green, 0.12 mm for other colors), and segment exposed-pad paste mask (~50-65% window-pane coverage) to prevent solder voiding and package floating. (p.10 §7 Package Dimension Table)

## 4. Thermal Vias, Routing & Keepout

- **Thermal/Via**: Solder the 2.8 × 2.8 mm Exposed Die Attach Pad (Pin 33 PGND) solidly to the local AGND plane. Datasheet does not specify thermal via array geometry; use IPC-7351 / JLCPCB-compliant via grid (e.g. 3×3 or 2×2 tented/plugged vias) with segmented paste aperture to prevent solder wicking. (p.3 §2 Typical Application Circuit & p.10 §7 Package)
- **High-Speed/Impedance**: Keep MCLK (up to 51.2 MHz), SCLK (up to 26 MHz), LRCK, and SDOUT1/SDOUT2 traces short, cleanly referenced to ground, and well separated from sensitive differential analog microphone inputs (MIC1P/N-MIC4P/N) and REF/MICBIAS filtering nodes. (p.8 §6 Serial Audio Port Switching Specifications)
- **Keepout/Clearance**: Lead tip to exposed pad edge clearance K is 0.3 mm REF (can drop to 0.15 mm at worst-case tolerances L=0.4 mm, D2=2.9 mm). Verify EasyEDA Pro footprint maintains >= 0.15 mm copper clearance between perimeter pad inner toes and the 2.8 × 2.8 mm exposed pad. (p.10 §7 Package Dimension Table)

## 5. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro C365743 QFN-32 footprint matches 4.0 × 4.0 mm body, 0.4 mm lead pitch, 32 perimeter pads (0.20 mm nom lead width, 0.30 mm nom lead length), and center Exposed Pad Pin 33 sized ~2.8 × 2.8 mm (with >= 0.15 mm clearance to perimeter pad toes). (p.10 §7 Package)
- [ ] Verify EasyEDA Pro symbol maps Pin 3 = CDATA, Pin 4 = CCLK, and exposes Pin 33 (PGND) for AGND connection. (p.2 §1 Pinout Diagram & p.3 §2)
- [ ] Confirm silkscreen Pin 1 dot aligns with Top View top-left corner (Pin 1 = AD0, counter-clockwise 1-32) and check JLCPCB solder mask bridge capability for 0.4 mm fine pitch pads. (p.10 §7 Package)

## 6. JLCPCB (嘉立创) DFM Alerts (Baseline 2026-Q4)

- [JLC-2026-Q4] 细间距引脚 pitch=0.40mm ≤ 0.40mm：嘉立创阻焊桥最小能力受限（绿油约 0.08–0.10mm，黑/白油更宽），请检查相邻焊盘间是否掉桥并控制钢网内缩防连锡。

## 7. PCB Layout Rules & Soldering / MSL

- **[MUST] Treat ES7210 as an analog device with single-point AGND tie** (p.3 §2 Typical Application Circuit): Treat the entire ES7210 IC as an analog device in PCB layout: tie GNDA (Pin 21), GNDD (Pin 8), and Exposed Pad PGND (Pin 33) to a quiet local AGND plane, and connect AGND to system ground GND(SYS) via a single-point 0 Ω resistor or star ground tie.
- **[MUST] Close placement of decoupling and reference filtering capacitors** (p.3 §2 Typical Application Circuit): Locate all power decoupling capacitors (VDDA, VDDM, VDDP, VDDD) and reference/bias filtering capacitors (REFP12, REFQ12, REFP34, REFQ34, REFQM, MICBIAS12, MICBIAS34) as close to the ES7210 QFN-32 pins as physically possible with short return paths to AGND.
- **[RECOMMENDED] Differential analog microphone routing isolation** (p.2 §1 Pinout Diagram & p.3 §2): Route MIC1P/N, MIC2P/N, MIC3P/N, and MIC4P/N as tightly coupled differential pairs over the AGND reference plane, isolated from digital I2C (CCLK/CDATA) and I2S/TDM (MCLK/SCLK/LRCK/SDOUT) traces on the opposite edges of the QFN-32 package.
- **[WARNING] 0.4 mm fine-pitch QFN assembly & solder bridge prevention** (p.10 §7 Package Dimension Table): QFN-32 0.4 mm pitch requires accurate NSMD pad width (~0.20-0.22 mm) and segmented EP stencil paste apertures (~50-65% coverage) to prevent inter-pin solder bridges and exposed-pad floating during reflow.

## 8. Mechanical & PCB Figures

### fig_04: ES7210 QFN-32 Package Mechanical Outline and Dimensions (`mechanical_outline`)
![ES7210 QFN-32 Package Mechanical Outline and Dimensions](../figures/fig_04_p10.png)
- **Summary**: Upright (270° rotated) QFN-32 package mechanical drawing (Top View, Bottom View, Side View) and full dimension table in mm.
  - Body size D × E = 4 × 4 mm BSC, total thickness A = 0.75 mm nom (0.80 mm max), lead pitch e = 0.4 mm BSC.
  - Lead width b = 0.15-0.25 mm (0.20 mm nom), lead length L = 0.20-0.40 mm (0.30 mm nom).
  - Exposed Die Attach Pad D2 × E2 = 2.7-2.9 mm (2.8 mm nom) with 45° chamfer marking Pin 1 I.D. on Bottom View; lead-to-EP clearance K = 0.3 mm REF.


