# NS4150B — PCB & DFM Design Guide

> [!WARNING]
> - **[datasheet_internal] Power supply pin naming (VCC vs VDD)**: p.2 §5 Pinout Diagram and Pin Table (Pin 6 named 'VCC') vs p.1 §4 Typical Application Circuit, p.2 §6 Abs Max, p.3 §7 Electrical Characteristics, p.6 §9.1 Block Diagram, and p.7 §9.8 Decoupling (supply pin/rail named 'VDD') → Retain canonical Pin 6 name 'VCC' from p.2 §5 Pinout Table and cross-reference 'VDD' as an alias; both refer to the single Pin 6 power supply.
> - **[datasheet_internal] Minimum recommended operating voltage (2.2 V vs 3.0 V)**: p.2 §6 极限工作参数 ('推荐工作电压' listed as 2.2 to 5.0) vs p.1 §1 特性 ('工作电压范围：3.0V～5.0V') and p.3 §7 电气特性 (VDD = 3.0 V min to 5.0 V max) → Follow the stricter, fully characterized 3.0 V to 5.0 V operating range from §1 and §7 for circuit design.
> - **[datasheet_internal] Quiescent supply current IDD at 3.6 V No Load (4 mA vs 3.0 mA)**: p.1 §1 特性 ('低静态电流：4mA（3.6V 电源、No load）') vs p.3 §7 电气特性 (IDD = 3.0 mA typ at VIN=0V, VDD=3.6V, No Load) → Use §7 Electrical Characteristics (3.0 mA typ) as primary spec and note 4 mA from §1 as a conservative budget value.
> - **[datasheet_internal] Maximum efficiency claim (88% vs 90%)**: p.1 §1 特性 and p.7 §9.6 效率 ('高达 88%' / '最高可达 88%') vs p.1 §3 说明, p.3 §7 电气特性 (90% typ at Po=0.6W, VDD=3.6V, RL=8Ω), and p.6 §9.1 ('高达 90%') → Typical efficiency reaches ~90% with an 8 Ω load (3.6 V, 0.6 W per §7) and ~88% with a 4 Ω load (consistent with p.4 characteristic curves).
> - **Missing Source (`pcb_land_pattern`)**: Datasheet provides only the MSOP-8 package mechanical outline and dimension table on p.9 (§10.1); no manufacturer-recommended PCB land pattern or solder paste stencil drawing is included.
> - **[W02_MISSING_LAND_PATTERN]** 源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核
> - **[W08_VIEW_ORIENTATION_MISSING]** pinout_view='top_view' / land_pattern_view='unspecified' unspecified; verify Top/Bottom view to prevent footprint mirroring

## 1. Package & View Orientation

- **Package / Connector**: `MSOP-8`
- **Pinout View**: `top_view` | **Land Pattern View**: `unspecified`
- **Pin 1 Location & Order**: Top view (p.2 §5): Pin 1 is at top-left adjacent to the circular index mark and top-center notch; pins 1–4 run top-to-bottom on the left side, pins 5–8 run bottom-to-top on the right side (counter-clockwise). In p.9 §10.1 top-view outline, the package is rotated 90° CCW with the Pin 1 circular indent at bottom-left.
- **Pin 1 / Polarity Marking**: Circular Pin 1 index dot/indent at Pin 1 corner (shown in both p.2 §5 pinout diagram and p.9 §10.1 mechanical outline) plus top-edge orientation notch (p.2 §5).
- **Pitch**: `0.65 mm` | **Body**: `3.00 × 3.00 (body D × E1; overall lead span E = 4.90) mm` | **Max Height**: `1.10 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Overall package height (A) |  |  | 1.10 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Standoff height (A1) | 0.05 |  | 0.15 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Body thickness (A2) | 0.75 | 0.85 | 0.95 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Upper body height to parting line (A3) | 0.30 | 0.35 | 0.40 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Lead width with plating (b) | 0.29 |  | 0.38 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Lead width base metal (b1) | 0.28 | 0.30 | 0.33 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Lead thickness with plating (c) | 0.15 |  | 0.20 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Lead thickness base metal (c1) | 0.14 | 0.152 | 0.16 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Package body length (D) | 2.90 | 3.00 | 3.10 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Overall span lead tip to lead tip (E) | 4.70 | 4.90 | 5.10 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Package body width (E1) | 2.90 | 3.00 | 3.10 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Lead pitch (e) |  | 0.65 |  | BSC | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Lead foot length (L) | 0.40 |  | 0.70 |  | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Lead horizontal extension from body edge (L1) |  | 0.95 |  | BSC | mm |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |
| Lead foot angle (θ) | 0 |  | 8 |  | ° |  | p.9 §10.1 MSOP-8 mechanical dimension table (embedded raster image, visually verified via 300 DPI fig_06_p09.png) |

## 3. Thermal Vias, Routing & Keepout

- **Thermal/Via**: MSOP-8 package has NO exposed bottom thermal pad (the 71×96 mil L/F carrier size on p.9 is the internal leadframe die paddle only). Thermal resistance θJC(MSOP-8) = 190 °C/W max (TJ max = 150 °C); use solid copper pours on GND (Pin 7) and wide traces on VCC (Pin 6), VoP (Pin 8), and VoN (Pin 5) to aid heat spreading at 2–2.8 W output. (p.2 §6 极限工作参数 & p.9 §10.1)
- **High-Speed/Impedance**: Class-D PWM modulation runs at 400 kHz typ with spread-spectrum EMI reduction (passes FCC Part 15 Class B up to 60 cm speaker cable without output filter). Route VoP and VoN as a tightly coupled, short, symmetric differential pair; if speaker leads exceed 60 cm or pass near EMI-sensitive RF/analog circuits, place optional ferrite beads and 1 nF shunt capacitors as close as possible to Pins 5 and 8. (p.8 p.3 §7, p.7 §9.4 & p.8 §9.11)

## 4. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro MSOP-8 footprint (LCSC C189961) matches IPC-7351 nominal dimensions: 8 gull-wing pads, pitch e = 0.65 mm BSC, body 3.00 × 3.00 mm (D × E1), overall lead span E = 4.90 mm (4.70–5.10 mm), lead width b = 0.29–0.38 mm, foot length L = 0.40–0.70 mm. (p.9 §10.1 MSOP-8 封装尺寸图)
- [ ] Confirm NO exposed thermal pad exists in the footprint and verify Pin 1 silkscreen dot/chamfer corresponds to CTRL (Pin 1) in top-view counter-clockwise numbering (1–4 left, 5–8 right). (p.2 §5 管脚配置 & p.9 §10.1)

## 5. PCB Layout Rules & Soldering / MSL

- **[MUST] Power Supply Decoupling Placement** (p.7 §9.8 电源去耦电容): Place the 1 µF low-ESR ceramic decoupling capacitor (and 1 nF high-frequency bypass cap from p.1 §4) as close as physically possible to Pin 6 (VCC/VDD) and Pin 7 (GND) to minimize switching loop area and preserve THD+N and efficiency.
- **[RECOMMENDED] Output EMI Filter Proximity** (p.8 §9.11 磁珠与电容): When optional output ferrite beads and 1 nF capacitors are populated on VoP (Pin 8) and VoN (Pin 5), place them immediately adjacent to the IC output pins before long speaker traces or connector routing.
- **[RECOMMENDED] Bypass & Analog Input Layout** (p.8 p.1 §4, p.2 §5 & p.8 §9.10): Place the 1 µF Bypass capacitor close to Pin 2 (Bypass) and Pin 7 (GND), and route INP/INN input RC networks (Cin + Rin) symmetrically and away from high-dV/dt VoP/VoN Class-D switching traces.
- **Soldering/MSL**: Maximum soldering temperature rating: 220 °C within 15 s (15 秒内). Moisture Sensitivity Level (MSL) and reflow profile are not specified in this datasheet. (p.2 §6 极限工作参数)

## 6. Mechanical & PCB Figures

### fig_06: MSOP-8 Package Mechanical Outline and Dimensions (`mechanical_outline`)
![MSOP-8 Package Mechanical Outline and Dimensions](../figures/fig_06_p09.png)
- **Summary**: Mechanical outline drawing (top, side, end, and lead cross-section B-B views) and millimeter dimension table for the MSOP-8 package.
  - Body size D = 3.00 mm nom (2.90–3.10), E1 = 3.00 mm nom (2.90–3.10); overall lead span E = 4.90 mm nom (4.70–5.10).
  - Lead pitch e = 0.65 mm BSC; max height A = 1.10 mm; lead width b = 0.29–0.38 mm; foot length L = 0.40–0.70 mm.
  - Circular Pin 1 mark on top view; no bottom exposed thermal pad (71×96 mil L/F size is internal leadframe carrier).
  - No PCB recommended land pattern is provided on this page or elsewhere in the datasheet.


