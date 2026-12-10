# TPS63020DSJR — PCB & DFM Design Guide

> [!WARNING]
> - **[datasheet_internal] Maximum recommended output voltage (VOUT) text error on p.18 vs p.2-p.3 tables**: p.18 Setting the Output Voltage: text states 'The maximum recommended value for the output voltage is 8V.' vs p.2 Absolute Maximum Ratings (VOUT max = 7 V) and p.3 Electrical Characteristics (TPS63020 VOUT range = 1.2 V to 5.5 V; Output OVP = 5.5 V to 7 V) → Follow p.2-p.3 authoritative tables: maximum recommended operating VOUT is 5.5 V (OVP triggers between 5.5 V and 7 V; absolute maximum rating is 7 V). Treat '8V' on p.18 as a datasheet typographical error.
> - **[JLC DFM]** [JLC-2026-Q4] 热焊盘/盘中孔钻径 Ø0.20mm ≤ 0.20mm — see §6

## 1. Package & View Orientation

- **Package / Connector**: `VSON-14 (TI DSJ / R-PVSON-N14, 14-Pin QFN PowerPAD, 3.0 x 4.0 mm, 0.50 mm pitch)`
- **Pinout View**: `top_view` | **Land Pattern View**: `top_view`
- **Pin 1 Location & Order**: In p.4 Top View (3 mm wide x 4 mm tall), Pin 1 (VINA) is top-left, counting counterclockwise: Pins 1-7 down the left edge, Pins 8-14 up the right edge, with 4 PGND PowerPAD tie-bars on top edge and 4 on bottom edge. In p.26 Top View & p.28 Land Pattern Top View (rotated 90° CCW so 4 mm side is horizontal), Pin 1 is bottom-left, Pins 1-7 run left-to-right along bottom edge, Pins 8-14 run right-to-left along top edge.
- **Pin 1 / Polarity Marking**: Pin 1 index area marked on both top and bottom of package at the Pin 1 corner (hatched quadrant on p.26 mechanical outline; circular dot on p.4 top view); top-side laser marking is 'PS63020' (p.2, p.22).
- **Pitch**: `0.50 mm` | **Body**: `4.00 x 3.00 mm` | **Max Height**: `1.00 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Package Body Length (Datum A) | 3.85 |  | 4.15 |  | mm | Nominal 4 mm per p.1 | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Package Body Width (Datum B) | 2.85 |  | 3.15 |  | mm | Nominal 3 mm per p.1 | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Overall Package Height | 0.80 |  | 1.00 |  | mm |  | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Standoff Height (Seating Plane) | 0.00 |  | 0.05 |  | mm |  | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Terminal Lead Thickness (REF) |  | 0.20 |  | REF | mm |  | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Lead Coplanarity |  |  | 0.08 |  | mm |  | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Lead Pitch (e) |  | 0.50 |  | BSC | mm |  | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Lead Span (Pin 1 to Pin 7 / Pin 14 to Pin 8) |  | 3.00 |  | BSC | mm |  | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Lead Length (14X) | 0.30 |  | 0.50 |  | mm |  | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Lead Width (14X) | 0.18 |  | 0.30 |  | mm | Position tolerance 0.10(M) C A B | p.26 DSJ (R-PVSON-N14) Mechanical Data (4208212-3/C, zero-text vector CAD) |
| Exposed Thermal Pad Center Length |  | 2.85 |  | ±0.10 | mm |  | p.27 Thermal Pad Mechanical Data (4208549-3/E, Bottom View, zero-text vector CAD) |
| Exposed Thermal Pad Center Width |  | 1.58 |  | ±0.10 | mm |  | p.27 Thermal Pad Mechanical Data (4208549-3/E, Bottom View, zero-text vector CAD) |
| Thermal Pad Tie-Bar Tab Width (4X per side, 8X total) |  | 0.20 |  |  | mm |  | p.27 Thermal Pad Mechanical Data (4208549-3/E, Bottom View, zero-text vector CAD) |
| Thermal Pad Tie-Bar Pitch |  | 0.46 |  |  | mm |  | p.27 Thermal Pad Mechanical Data (4208549-3/E, Bottom View, zero-text vector CAD) |
| Land Pattern Row-to-Row Pad Center Spacing |  | 2.8 |  |  | mm |  | p.28 Land Pattern Data (4210895/B, Top View, zero-text vector CAD) |
| Land Pattern Signal Pad Size (14X, NSMD, R0.12 corners) |  | 0.24 x 0.6 |  | TYP | mm |  | p.28 Land Pattern Data (4210895/B, Top View, zero-text vector CAD) |
| Land Pattern Thermal Pad Total Length (including tie-bar pads) |  | 4.4 |  |  | mm |  | p.28 Land Pattern Data (4210895/B, Top View, zero-text vector CAD) |
| Thermal Via Array Drill Diameter (15X in PowerPAD, 0.5 mm grid) |  | 0.2 |  |  | mm |  | p.28 Land Pattern Data (4210895/B, Top View, zero-text vector CAD) |

## 3. Land Pattern, Stencil & Solder Mask

- **Pad**: Non Solder Mask Defined (NSMD) signal pads: 14x (0.24 mm x 0.60 mm) with R0.12 mm rounded ends, 0.50 mm pitch, 2.80 mm row-to-row center spacing. (p.28 Land Pattern Data (4210895/B))
- **Pad**: Center thermal pad copper is 2.85 mm x 1.58 mm with 8x (0.20 mm wide) tie-bar finger extensions on 0.46 mm pitch extending to a total length of 4.40 mm (electrically PGND). (p.28 Land Pattern Data (4210895/B))
- **Stencil/Mask**: Recommended stencil thickness is 0.125 mm (125 µm) with laser-cut trapezoidal walls and rounded corners per IPC-7525 (Note D). (p.28 Example Stencil Design (4210895/B))
- **Stencil/Mask**: Center thermal pad paste mask uses 4x (1.25 mm x 0.66 mm) quadrant apertures separated by 0.20 mm web (81% solder paste coverage on center thermal pad), plus 8x (0.85 mm x 0.20 mm) paste strips on tie-bars. Signal pad apertures are 14x (0.24 mm x 0.60 mm, R0.12). (p.28 Example Stencil Design (4210895/B))
- **Stencil/Mask**: NSMD solder mask opening is 0.07 mm expansion all around signal pads, leaving a 0.12 mm solder mask web between adjacent 0.50 mm-pitch signal pads. Verify minimum solder mask bridge capability with PCB fab (JLCPCB green mask min 0.10 mm; non-green mask may require 0.05 mm expansion or gang relief). (p.28 Example Solder Mask Opening (Note E))

## 4. Thermal Vias, Routing & Keepout

- **Thermal/Via**: TI example via array places 15x Ø0.20 mm thermal vias in a 3 x 5 matrix on a 0.50 mm x 0.50 mm pitch directly inside the PowerPAD (via-in-pad). Note for JLCPCB DFM: Ø0.20 mm drill + via-in-pad triggers resin-plugged/capped via-in-pad (POFV) or requires adjusting to Ø0.30 mm tented/capped vias on 4+ layer boards if standard cost tier is desired (verify solder wicking risk). (p.28 Example Via Layout Design (4210895/B))
- **Thermal/Via**: PowerPAD MUST be soldered to PCB copper pour for electrical PGND return and low θJC(BOTTOM) = 3.6 °C/W. Figure 23 also shows additional perimeter PGND stitching vias immediately outside the top and bottom PowerPAD tie-bar pours. (p.19 Figure 23 PCB Layout Suggestion & Thermal Information)
- **High-Speed/Impedance**: Switching frequency is 2.4 MHz with up to 4 A peak switch currents: minimize area of high-di/dt loops (VIN-C1-PGND, VOUT-C2-PGND, and L1-inductor-L2) using short, wide copper pours to suppress EMI and switching ringing. (p.19 Layout Considerations)
- **Keepout/Clearance**: Keep sensitive FB trace and R1/R2 divider away from switching nodes L1/L2 and inductor L1; route control GND (Pin 2) and C3/R2 return separately from high-current PGND pours and tie at one star point near Pin 2. (p.19 Layout Considerations & Figure 23)

## 5. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro footprint for C15483 (VSON-14_L4.0-W3.0-P0.50-EP) has 14 signal pads + 1 exposed thermal pad (EP/15) with 8 perimeter PGND tie-bar extensions (total EP length 4.40 mm, center 2.85 x 1.58 mm). (p.4 DSJ Package (Top View); p.26-p.28)
- [ ] Confirm Top-View Pin 1 orientation matches p.4/p.28 (counterclockwise 1-7 on one long edge, 8-14 on opposite edge) and silkscreen Pin 1 dot aligns with Pin 1 (VINA). (p.26 p.4 Top View; p.26 Mechanical Data; p.28 Land Pattern)
- [ ] Confirm signal pads are 0.24 x 0.60 mm on 0.50 mm pitch (2.80 mm row spacing), center thermal paste mask is segmented (4 quadrants, ~81% coverage) to prevent IC floating, and thermal via drill/plugging matches JLCPCB process rules. (p.28 Land Pattern Data)

## 6. JLCPCB (嘉立创) DFM Alerts (Baseline 2026-Q4)

- [JLC-2026-Q4] 热焊盘/盘中孔钻径 Ø0.20mm ≤ 0.20mm：嘉立创 2/4 层标准免费工艺最小过孔为 Ø0.30mm 且不含免费树脂塞孔，盘中孔需确认加价盘中孔工艺（或改用 6 层免费盘中孔 / 适当放宽至 Ø0.30mm 并做背面阻焊盖油防漏锡）。

## 7. PCB Layout Rules & Soldering / MSL

- **[MUST] Tight Placement of Power Loop Components (C1, C2, L1)** (p.19 Layout Considerations & Figure 23): Place input capacitors (C1), output capacitors (C2), and power inductor (L1) immediately adjacent to VIN (Pins 10-11), VOUT (Pins 4-5), L1 (Pins 8-9), L2 (Pins 6-7), and PGND (EP) using wide, short copper pours.
- **[MUST] Star Grounding Between PGND and Control GND** (p.19 Layout Considerations & Figure 23): Route control ground (Pin 2, C3, R2) on a dedicated quiet island/trace separated from high-current PGND pours (C1, C2, PowerPAD), joining them at a single point directly adjacent to Pin 2 to prevent ground shift.
- **[MUST] Feedback Divider & VINA Bypass Placement** (p.19 Layout Considerations & Figure 23): Place R1, R2, and C3 (0.1 µF) immediately next to Pins 1-3 (VINA, GND, FB) with minimal FB trace length; tap VOUT sense for R1 at the output capacitor bank rather than directly at the noisy switch-side pour.
- **[WARNING] 0.12 mm Solder Mask Web Between 0.50 mm Pitch Pads** (p.28 Land Pattern Data (Note E)): TI's 0.07 mm NSMD expansion leaves only a 0.12 mm solder mask bridge between 0.24 mm-wide pads on 0.50 mm pitch. Use green solder mask (JLCPCB min 0.10 mm dam) or reduce mask expansion to 0.05 mm if using colored solder masks.
- **[RECOMMENDED] PowerPAD Thermal Via Strategy for JLCPCB SMT** (p.28 Example Via Layout Design): TI shows 15x Ø0.20 mm via-in-pad inside the PowerPAD. On JLCPCB, either select free/paid Epoxy Filled & Capped Via-in-Pad (POFV, standard on 6+ layers) or place Ø0.30 mm vias on the exterior tie-bar PGND pours (as also shown in Fig. 23) plus capped vias under EP to avoid solder wicking voids.
- **Soldering/MSL**: MSL Level 1, 260°C Peak Reflow Temperature, Unlimited floor life (Level-1-260C-UNLIM); Lead finish: CU NIPDAU; Eco Plan: Green (RoHS & no Sb/Br). (p.22 Package Option Addendum)
- **Soldering/MSL**: ESD handling warning: limited built-in ESD protection (HBM 3 kV, MM 200 V, CDM 1.5 kV); follow standard ESD-safe assembly practices. (p.2 ESD Caution)

## 8. Mechanical & PCB Figures

### fig_04: Figure 23 PCB Layout Suggestion (`pcb_layout_example`)
![Figure 23 PCB Layout Suggestion](../figures/fig_04_p19.png)
- **Summary**: Recommended top-layer PCB copper pour and component placement around U1 (TPS63020), illustrating wide VIN/VOUT/L1/L2/PGND pours, thermal via array under PowerPAD plus exterior PGND vias, and isolated control GND routing for C3 and R2.
  - L1 inductor sits directly above L1/L2 pins with short wide switch pours; C1 and C2 flank VIN and VOUT symmetrically.
  - Control GND connects to Pin 2 and serves C3 and R2 separately before meeting PGND at a single star node.
  - EN, PS/SYNC, and PG exit cleanly away from the high-current switching loop.

### fig_05: DSJ (R-PVSON-N14) Package Mechanical Outline (`mechanical_outline`)
![DSJ (R-PVSON-N14) Package Mechanical Outline](../figures/fig_05_p26.png)
- **Summary**: TI mechanical drawing 4208212-3/C for the DSJ (R-PVSON-N14) package showing 4.00 ± 0.15 mm x 3.00 ± 0.15 mm body, 0.80–1.00 mm height, 0.50 mm pitch, 0.18–0.30 mm lead width, 0.30–0.50 mm lead length, and Pin 1 index area.
  - Body dimensions: 3.85–4.15 mm (Datum A) x 2.85–3.15 mm (Datum B), max height 1.00 mm, standoff 0.00–0.05 mm.
  - Pin 1 Index Area marked on both Top and Bottom (bottom-left quadrant in Top View; top-left in Bottom View).
  - Note D: Package thermal pad must be soldered to the board for thermal and mechanical performance.

### fig_06: DSJ (R-PVSON-N14) Exposed Thermal Pad Mechanical Data (Bottom View) (`mechanical_outline`)
![DSJ (R-PVSON-N14) Exposed Thermal Pad Mechanical Data (Bottom View)](../figures/fig_06_p27.png)
- **Summary**: TI thermal pad drawing 4208549-3/E (Bottom View) detailing the 2.85 ± 0.10 mm x 1.58 ± 0.10 mm exposed center thermal pad and its 8 perimeter tie-bar extensions (4 per side, 0.20 mm wide on 0.46 mm pitch).
  - Explicitly labeled Bottom View with Pin 1 at upper-left.
  - Center exposed thermal pad: 2.85 ± 0.10 mm x 1.58 ± 0.10 mm.
  - 4 tie-bar extensions on each end (8 total), each 0.20 mm wide on 0.46 mm pitch.

### fig_07: DSJ (R-PVSON-N14) Land Pattern, 0.125mm Stencil & Thermal Via Layout (`land_pattern`)
![DSJ (R-PVSON-N14) Land Pattern, 0.125mm Stencil & Thermal Via Layout](../figures/fig_07_p28.png)
- **Summary**: TI land pattern drawing 4210895/B (Top View) providing NSMD signal pad geometry (0.24 x 0.60 mm, 0.50 mm pitch, 2.80 mm row spacing, 0.07 mm mask expansion / 0.12 mm mask web), 0.125 mm stencil apertures (81% center thermal pad coverage), and 15x Ø0.20 mm thermal via array.
  - Top View orientation: Pin 1 circled at bottom-left, 14 NSMD signal pads with R0.12 mm corners and 0.12 mm solder mask web.
  - Example Stencil Design: 0.125 mm thickness, 4x (1.25 x 0.66 mm) center apertures (81% coverage) + 8x (0.85 x 0.20 mm) tie-bar paste strips.
  - Example Via Layout Design: 15x Ø0.20 mm via-in-pad on 0.50 mm grid inside the 2.85 x 1.58 mm (4.40 mm total with tie-bars) thermal pad.


