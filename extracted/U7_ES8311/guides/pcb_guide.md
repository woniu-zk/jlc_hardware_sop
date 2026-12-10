# ES8311 — PCB & DFM Design Guide

> [!WARNING]
> - **[datasheet_internal] Exposed Thermal Pad (Pin 21 PGND) omitted in Section 2 Pinout**: p.3 §2 Pin Out and Description (lists only Pins 1–20 with no exposed pad) vs p.4 §3 Typical Application Circuit (explicitly shows Pin 21 PGND tied to AGND) & p.11 §8 Package Bottom View (shows 1.7 x 1.7 mm EXPOSED DIE ATTACH PAD) → Include Pin 21 (PGND, io_type='ThermalPad', has_exposed_pad=true) and connect directly to AGND per p.4 schematic and p.11 mechanical drawing.
> - **[datasheet_internal] I2C signal direction arrows on Block Diagram vs Pinout Table**: p.2 §1 Block Diagram (CCLK drawn bidirectional, CDATA drawn input-only) vs p.3 §2 Pin Out Table & p.5 §5 I2C Description (CCLK is Input 'I', CDATA is Bidirectional 'I/O') → Follow p.3 Pin Out Table and p.5 I2C specification: CCLK (Pin 1) is Input and CDATA (Pin 19) is Bidirectional.
> - **[bom_vs_datasheet] Package naming WQFN-20 vs datasheet QFN-20 (0.55 mm nominal thickness)**: BOM role_hint: 'WQFN-20' (LCSC C962342) vs p.1 Ordering Information ('QFN-20') & p.11 §8 Package Table (A = 0.50–0.60 mm, 0.55 mm nom) → Use datasheet QFN-20 mechanical outline (3.0 x 3.0 x 0.60 mm max, 0.4 mm pitch, 1.7 x 1.7 mm EP) for PCB footprint and 3D clearance checks.
> - **[JLC DFM]** [JLC-2026-Q4] 细间距引脚 pitch=0.40mm ≤ 0.40mm — see §6
> - **Missing Source (`pcb_land_pattern`)**: Datasheet Section 8 (p.11) provides only the QFN-20 package mechanical outline and dimensions (Top/Bottom/Side View); no recommended PCB land pattern or stencil drawing is included. Verify EasyEDA Pro library footprint against IPC-7351 QFN 3x3mm 0.4mm pitch guidelines.
> - **Missing Source (`soldering_and_msl`)**: Datasheet does not specify Moisture Sensitivity Level (MSL) or reflow soldering temperature profile.
> - **Missing Source (`thermal_via_and_stencil_spec`)**: Datasheet does not specify exposed pad thermal via drill/pitch or solder paste stencil thickness/aperture ratio.
> - **[W02_MISSING_LAND_PATTERN]** 源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核
> - **[W08_VIEW_ORIENTATION_MISSING]** pinout_view='top_view' / land_pattern_view='unspecified' unspecified; verify Top/Bottom view to prevent footprint mirroring

## 1. Package & View Orientation

- **Package / Connector**: `QFN-20 (3.0 x 3.0 x 0.55 mm, 0.4 mm pitch, 1.7 x 1.7 mm EP)`
- **Pinout View**: `top_view` | **Land Pattern View**: `unspecified`
- **Pin 1 Location & Order**: Top View (p.3 Pinout Diagram & p.11 Top View): Pin 1 is at the top-left corner along the left edge; numbering runs counter-clockwise — Pins 1–5 down left edge, Pins 6–10 left-to-right across bottom edge, Pins 11–15 bottom-to-top up right edge, Pins 16–20 right-to-left across top edge. Bottom View (p.11): Pin 1 is at the bottom-left corner with pins running clockwise (1–5 up left edge, 6–10 across top edge, 11–15 down right edge, 16–20 across bottom edge) surrounding the central Exposed Die Attach Pad (Pin 21 PGND).
- **Pin 1 / Polarity Marking**: Top View (p.11): Pin 1 corner index mark/region at top-left corner (between Pin 1 and Pin 20). Bottom View (p.11): 45° chamfered corner on the central Exposed Die Attach Pad pointing directly to Pin 1 ('PIN 1 I.D.').
- **Pitch**: `0.4 mm` | **Body**: `3.0 x 3.0 mm` | **Max Height**: `0.6 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Total Thickness (A) | 0.5 | 0.55 | 0.6 |  | mm | Visually verified on 300 DPI rotated crop fig_04_p11.png | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Stand Off (A1) | 0 | 0.02 | 0.05 |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Mold Thickness (A2) |  | 0.4 |  |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Leadframe Thickness (A3) |  | 0.152 |  | REF | mm | 0.152 REF | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Lead Width (b, 20X) | 0.15 | 0.2 | 0.25 |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Body Size X (D) |  | 3 |  | BSC | mm | 3 BSC; package edge tolerance aaa = 0.1 mm | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Body Size Y (E) |  | 3 |  | BSC | mm | 3 BSC; package edge tolerance aaa = 0.1 mm | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Lead Pitch (e) |  | 0.4 |  | BSC | mm | 0.4 BSC | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Exposed Pad Size X (D2) | 1.6 | 1.7 | 1.8 |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Exposed Pad Size Y (E2) | 1.6 | 1.7 | 1.8 |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Lead Length (L, 20X) | 0.2 | 0.3 | 0.4 |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Lead Tip to Exposed Pad Edge (K, 20X) |  | 0.35 |  | REF | mm | 0.35 REF; checks (3.0 - 1.7)/2 - 0.3 = 0.35 mm | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Package Edge Tolerance (aaa) |  | 0.1 |  |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Mold Flatness (ccc) |  | 0.1 |  |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Coplanarity (eee) |  | 0.08 |  |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Lead Offset (bbb) |  | 0.1 |  |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |
| Exposed Pad Offset (fff) |  | 0.1 |  |  | mm |  | p.11 §8 Package Outline Table (embedded raster image, visually verified via fig_04_p11.png) |

## 3. Land Pattern, Stencil & Solder Mask

- **Stencil/Mask**: Fine 0.4 mm lead pitch (lead width b = 0.20 mm nom, 0.25 mm max) leaves narrow inter-pad clearance (~0.20 mm nominal between pads). Verify solder mask bridge / expansion on the EasyEDA Pro QFN-20 footprint against JLCPCB solder mask dam capability (0.10 mm min for green, 0.12 mm for other colors), and segment exposed-pad paste mask (window-pane ~50–65% coverage) to prevent solder voiding and chip floating. (p.11 §8 Package Outline Table)

## 4. Thermal Vias, Routing & Keepout

- **Thermal/Via**: Exposed Die Attach Pad (Pin 21 PGND, 1.7 x 1.7 mm nom) MUST be soldered to a matching PCB pad connected directly to AGND. Datasheet does not mandate specific thermal via dimensions; if placing ground vias in the 1.7 x 1.7 mm thermal pad (e.g. 2x2 array of 0.3 mm drill / 0.5 mm pad), tent/plug or use JLC via-in-pad resin plugging only if needed, or avoid open vias inside paste windows to prevent solder wicking. (p.4 §3 Typical Application Circuit & p.11 §8 Package Bottom View)
- **Keepout/Clearance**: Lead tip to exposed pad edge clearance K is 0.35 mm REF (min body-to-EP gap can drop to ~0.20 mm at worst-case tolerances L=0.4, D2=1.8). Ensure EasyEDA Pro footprint maintains ≥ 0.15–0.20 mm copper clearance between perimeter pad inner toes and the exposed thermal pad. (p.11 §8 Package Outline Table)

## 5. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro footprint (Top View looking down onto PCB) has Pin 1 at top-left, Pins 1–5 down left edge, 6–10 across bottom edge, 11–15 up right edge, 16–20 across top edge (counter-clockwise), and Pin 21 centered as the exposed thermal pad. (p.3 §2 Pinout Diagram & p.11 §8 Package Views)
- [ ] Verify footprint body outline is 3.0 x 3.0 mm, lead pitch e = 0.40 mm (1.60 mm center-to-center 5-pin span), perimeter pads designed per IPC-7351 for b = 0.20 mm (0.15–0.25 mm) and L = 0.30 mm (0.20–0.40 mm), and center exposed pad sized ~1.70 x 1.70 mm (matching D2/E2 = 1.6–1.8 mm) with ≥ 0.15 mm clearance to perimeter pads. (p.11 §8 Package Outline Table)
- [ ] Verify Pin 1 silkscreen dot/triangle outside the courtyard aligns with Top View Pin 1 corner and does not overlap perimeter pads. (p.11 §8 Package Outline Table)

## 6. JLCPCB (嘉立创) DFM Alerts (Baseline 2026-Q4)

- [JLC-2026-Q4] 细间距引脚 pitch=0.40mm ≤ 0.40mm：嘉立创阻焊桥最小能力受限（绿油约 0.08–0.10mm，黑/白油更宽），请检查相邻焊盘间是否掉桥并控制钢网内缩防连锡。

## 7. PCB Layout Rules & Soldering / MSL

- **[MUST] Treat ES8311 as an Analog Device & Star-Ground AGND** (p.4 §3 Typical Application Circuit): Per p.4 explicit note ('In the layout, chip is treated as a analog device'): connect DGND (Pin 5), AGND (Pin 10), PGND (Pin 21), and all codec decoupling/reference capacitors to a dedicated quiet AGND plane/island, and tie AGND to system GND(SYS) at a single point through a 0 Ω resistor placed near the codec.
- **[MUST] Tight Decoupling & Reference Capacitor Placement** (p.4 §3 Typical Application Circuit): Place DACVREF (1 µF, Pin 14), ADCVREF (1 µF, Pin 15), VMID (1 µF, Pin 16), AVDD (1 µF, Pin 11), DVDD (0.1 µF, Pin 4), and PVDD (0.1 µF, Pin 3) capacitors immediately adjacent to their respective QFN-20 pins with short, direct ground returns to AGND.
- **[RECOMMENDED] Analog vs Digital Routing Isolation** (p.3 §2 Pinout Diagram & p.4 §3 Typical Application Circuit): Keep high-speed digital clocks and data lines (MCLK Pin 2, SCLK Pin 6, ASDOUT Pin 7, LRCK Pin 8, DSDIN Pin 9, CCLK Pin 1, CDATA Pin 19) on the left/bottom sides away from sensitive analog pins (OUTP/OUTN Pins 12–13, DACVREF/ADCVREF/VMID Pins 14–16, MIC1N/MIC1P Pins 17–18) on the right/top sides. Route MIC1P/MIC1N and OUTP/OUTN as tight differential pairs shielded by AGND.
- **[WARNING] 0.4 mm Fine-Pitch QFN Assembly & Solder Bridge Prevention** (p.11 §8 Package Outline Table): QFN-20 0.4 mm pitch requires accurate NSMD pad width (~0.20–0.22 mm) and controlled solder paste volume (stencil aperture reduction on EP to 50–65% segmented grid) to avoid inter-pin solder bridges and exposed-pad floating during reflow.

## 8. Mechanical & PCB Figures

### fig_04: ES8311 QFN-20 Package Mechanical Outline and Dimensions (`mechanical_outline`)
![ES8311 QFN-20 Package Mechanical Outline and Dimensions](../figures/fig_04_p11.png)
- **Summary**: Rotated upright 300 DPI crop of Section 8 QFN-20 mechanical drawing (Top View, Side View, Bottom View) and complete 17-parameter dimension table (3.0 x 3.0 mm BSC body, 0.4 mm BSC pitch, 0.55 mm nom / 0.60 mm max height, 1.7 x 1.7 mm exposed die attach pad).
  - Top View confirms Pin 1 corner at top-left (Pin 1 on left edge, Pin 20 on top edge); Bottom View confirms chamfered Pin 1 I.D. on the Exposed Die Attach Pad.
  - Geometric consistency verified: Body 3.0 mm, EP 1.7 mm nom (1.6–1.8 mm), Lead Length L 0.3 mm nom (0.2–0.4 mm) -> Lead tip to EP edge K = 0.35 mm REF.
  - No recommended PCB land pattern or stencil opening drawing is provided in the datasheet; verify EasyEDA Pro QFN-20 footprint against IPC-7351.


