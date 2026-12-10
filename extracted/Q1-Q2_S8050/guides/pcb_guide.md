# S8050 — PCB & DFM Design Guide

> [!WARNING]
> - **Missing Source (`reflow_soldering_profile_and_msl`)**: Datasheet does not specify reflow soldering temperature profile, peak temperature, or Moisture Sensitivity Level (MSL).
> - **Missing Source (`stencil_aperture_recommendation`)**: Datasheet provides SOT-23 suggested copper pad layout on p.3 but does not specify stencil thickness or paste aperture reduction.

## 1. Package & View Orientation

- **Package / Connector**: `SOT-23`
- **Pinout View**: `top_view` | **Land Pattern View**: `top_view`
- **Pin 1 Location & Order**: Top view (two-lead side facing down, single-lead side facing up): Pin 1 (BASE) is bottom-left, Pin 2 (EMITTER) is bottom-right, Pin 3 (COLLECTOR) is top-center.
- **Pin 1 / Polarity Marking**: Top body marking 'J3Y' (p.1). SOT-23 asymmetric 2-lead/1-lead outline provides physical orientation keying; verify Pin 1 silkscreen indicator matches bottom-left pad (BASE).
- **Pitch**: `0.950 TYP (e); 1.800-2.000 (e1 between Pin 1 and Pin 2); 1.9 (suggested pad center-to-center) mm` | **Body**: `2.800-3.000 (D) x 1.200-1.400 (E); overall lead-to-lead span E1 = 2.250-2.550 mm` | **Max Height**: `1.150 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A (Overall Package Height) | 0.900 |  | 1.150 |  | mm | 0.035 - 0.045 in | p.3 SOT-23 Package Outline Dimensions Table |
| A1 (Standoff Height) | 0.000 |  | 0.100 |  | mm | 0.000 - 0.004 in | p.3 SOT-23 Package Outline Dimensions Table |
| A2 (Body Thickness) | 0.900 |  | 1.050 |  | mm | 0.035 - 0.041 in | p.3 SOT-23 Package Outline Dimensions Table |
| b (Lead Width) | 0.300 |  | 0.500 |  | mm | 0.012 - 0.020 in | p.3 SOT-23 Package Outline Dimensions Table |
| c (Lead Thickness) | 0.080 |  | 0.150 |  | mm | 0.003 - 0.006 in | p.3 SOT-23 Package Outline Dimensions Table |
| D (Body Length) | 2.800 |  | 3.000 |  | mm | 0.110 - 0.118 in | p.3 SOT-23 Package Outline Dimensions Table |
| E (Body Width) | 1.200 |  | 1.400 |  | mm | 0.047 - 0.055 in | p.3 SOT-23 Package Outline Dimensions Table |
| E1 (Overall Width Including Leads) | 2.250 |  | 2.550 |  | mm | 0.089 - 0.100 in | p.3 SOT-23 Package Outline Dimensions Table |
| e (Lead Pitch to Centerline) |  | 0.950 |  | TYP | mm | 0.037 in TYP | p.3 SOT-23 Package Outline Dimensions Table |
| e1 (Lead-to-Lead Span on 2-Pin Side) | 1.800 |  | 2.000 |  | mm | 0.071 - 0.079 in | p.3 SOT-23 Package Outline Dimensions Table |
| L (Lead Length) |  | 0.550 |  | REF | mm | 0.022 in REF | p.3 SOT-23 Package Outline Dimensions Table |
| L1 (Foot Contact Length) | 0.300 |  | 0.500 |  | mm | 0.012 - 0.020 in | p.3 SOT-23 Package Outline Dimensions Table |
| θ (Lead Foot Angle) | 0 |  | 8 |  | ° |  | p.3 SOT-23 Package Outline Dimensions Table |
| Suggested Pad Width (X) |  | 0.6 |  | ±0.05 | mm |  | p.3 SOT-23 Suggested Pad Layout (vector CAD drawing, visually verified at 300 DPI, fig_03) |
| Suggested Pad Length (Y) |  | 0.8 |  | ±0.05 | mm |  | p.3 SOT-23 Suggested Pad Layout (vector CAD drawing, visually verified at 300 DPI, fig_03) |
| Suggested Bottom Pad Center-to-Center Pitch (Pin 1 to Pin 2) |  | 1.9 |  | ±0.05 | mm |  | p.3 SOT-23 Suggested Pad Layout (vector CAD drawing, visually verified at 300 DPI, fig_03) |
| Suggested Row Center-to-Center Pitch (Pin 3 to Pin 1/2 Row) |  | 2.02 |  | ±0.05 | mm |  | p.3 SOT-23 Suggested Pad Layout (vector CAD drawing, visually verified at 300 DPI, fig_03) |

## 3. Land Pattern, Stencil & Solder Mask

- **Pad**: Recommended 3-pad SMD land pattern (top view): each pad is 0.6 mm (W) x 0.8 mm (L), bottom pad center-to-center pitch = 1.9 mm (Pin 1 to Pin 2), vertical row center-to-center pitch = 2.02 mm (Pin 3 to Pin 1/2 row). Controlling dimension in millimeters; general tolerance ±0.05 mm; pad layout is for reference purposes only. (p.3 SOT-23 Suggested Pad Layout (vector CAD drawing, visually verified at 300 DPI, fig_03))

## 4. Thermal Vias, Routing & Keepout

- **Thermal/Via**: No exposed thermal pad (SOT-23 3-lead package, RθJA = 417 °C/W, PC max = 300 mW at Ta = 25 °C). When operating near maximum collector power dissipation, provide generous copper area on the Collector (Pin 3) trace to aid heat spreading. (p.1 MAXIMUM RATINGS Table)

## 5. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro SOT-23-3 footprint pad numbering in Top View: Pad 1 = bottom-left (BASE), Pad 2 = bottom-right (EMITTER), Pad 3 = top-center (COLLECTOR). (p.1 SOT-23 Pinout Diagram & p.3 Suggested Pad Layout)
- [ ] Verify EasyEDA Pro SOT-23 pad geometry closely matches JSCJ suggested pad layout: pad size ~0.6 mm x 0.8 mm, bottom horizontal pitch 1.9 mm, vertical row pitch 2.02 mm, body courtyard covering 3.00 mm x 2.55 mm max lead span. (p.3 SOT-23 Suggested Pad Layout (fig_03))

## 6. PCB Layout Rules & Soldering / MSL

- **[MUST] Pad Pitch & Solder Bridge Prevention** (p.3 SOT-23 Suggested Pad Layout (fig_03)): Maintain 1.9 mm horizontal center-to-center pitch between Pad 1 and Pad 2 (edge-to-edge gap = 1.30 mm with 0.6 mm pad width), which is well above JLCPCB standard solder mask dam capability; ensure solder mask bridge is preserved between pads.
- **[RECOMMENDED] SMT Pick-and-Place Polarity Verification** (p.1 SOT-23 Pinout Diagram & p.4 Tape and Reel): Verify JLCPCB SMT CPL rotation against SOT-23 carrier tape orientation (p.4: 8.00 mm embossed tape, 4.00 mm pocket pitch, 3,000 pcs per 7-inch reel, Pin 3 single lead facing sprocket holes).
- **Soldering/MSL**: Standard reel packaging: 3,000 pcs per 7-inch (Ø178.00 mm) clear polystyrene anti-static reel in 8.00 mm dissipative polycarbonate carrier tape (P = 4.00 mm). Reflow soldering profile and MSL rating are not specified in this datasheet. (p.4 SOT-23 Tape and Reel (vector CAD drawing, visually verified))

## 7. Mechanical & PCB Figures

### fig_02: SOT-23 Package Outline Dimensions (`mechanical_outline`)
![SOT-23 Package Outline Dimensions](../figures/fig_02_p03.png)
- **Summary**: Orthographic mechanical drawings (top, side, and front views) and complete millimeter/inch dimension table for JSCJ SOT-23 package.
  - Body length D = 2.800-3.000 mm, body width E = 1.200-1.400 mm, overall lead span E1 = 2.250-2.550 mm
  - Overall height A = 0.900-1.150 mm (standoff A1 = 0.000-0.100 mm, body thickness A2 = 0.900-1.050 mm)
  - Lead pitch e = 0.950 mm TYP, outer lead span e1 = 1.800-2.000 mm, lead width b = 0.300-0.500 mm
  - Lead foot contact length L1 = 0.300-0.500 mm, foot angle theta = 0° to 8°, gauge plane = 0.25 mm

### fig_03: SOT-23 Suggested Pad Layout (`land_pattern`)
![SOT-23 Suggested Pad Layout](../figures/fig_03_p03.png)
- **Summary**: Manufacturer-recommended top-view SMD copper land pattern for SOT-23 with millimeter dimensions and general tolerance notes.
  - Individual pad dimensions: 0.6 mm width x 0.8 mm length
  - Bottom two-pad horizontal center-to-center pitch (Pin 1 to Pin 2): 1.9 mm
  - Top-to-bottom pad row vertical center-to-center pitch (Pin 3 to Pin 1/2 row): 2.02 mm
  - Notes: Controlling dimension in millimeters; general tolerance ±0.05 mm; for reference purposes only


