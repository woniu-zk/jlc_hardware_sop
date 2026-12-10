# AZ27170001 — PCB & DFM Design Guide

> [!WARNING]
> - **Missing Source (`stencil_aperture_and_thickness`)**: Datasheet provides PCB copper land pattern (p.5) but does not specify solder paste stencil thickness or aperture reduction.

## 1. Package & View Orientation

- **Package / Connector**: `SMD-2520-4P (2.5 × 2.0 mm Seam-Sealed Ceramic Crystal)`
- **Pinout View**: `top_view` | **Land Pattern View**: `top_view`
- **Pin 1 Location & Order**: Top View (p.5 DIMENSIONS upper view & Connection): Pin 1 (XTAL1) bottom-left, Pin 2 (GND) bottom-right, Pin 3 (XTAL2) top-right, Pin 4 (GND) top-left (counter-clockwise). Bottom View (p.5 DIMENSIONS lower view, flipped vertically): Pin 1 top-left, Pin 2 top-right, Pin 3 bottom-right (chamfered inner corner), Pin 4 bottom-left.
- **Pin 1 / Polarity Marking**: Top Kovar lid laser-marked with a solid square Pin 1 Index dot (■) at the bottom-left corner aligned with Pin 1 (p.5 MARKING). Bottom pad 3 features a 45° chamfered inner corner (p.5 Bottom View). Carrier tape pocket INDEX MARK dot indicates Pin 1 (p.7 PACKING). Electrically symmetric under 180° rotation (1↔3 crystal, 2↔4 GND), but keep Pin 1 silkscreen dot at bottom-left per Top View.
- **Pitch**: `1.625 (package pad X center-to-center; suggested land pattern center pitch: 1.85 X × 1.55 Y) mm` | **Body**: `2.50 ± 0.10 × 2.00 ± 0.10 mm` | **Max Height**: `0.55 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Package Body Length (X) |  | 2.50 |  | ±0.10 | mm |  | p.5 (Doc PAGE 3) DIMENSIONS (Top View) |
| Package Body Width (Y) |  | 2.00 |  | ±0.10 | mm |  | p.5 (Doc PAGE 3) DIMENSIONS (Top View) |
| Package Height (Z) |  |  | 0.55 |  | mm |  | p.5 (Doc PAGE 3) DIMENSIONS (Side View) |
| Package Terminal Pad Length (X) |  | 0.725 |  | ±0.10 | mm |  | p.5 (Doc PAGE 3) DIMENSIONS (Bottom View) |
| Package Terminal Pad Width (Y) |  | 0.675 |  | ±0.10 | mm |  | p.5 (Doc PAGE 3) DIMENSIONS (Bottom View) |
| Package Terminal Pad Y Gap (Pin 2 to Pin 3) |  | 0.70 |  | ±0.10 | mm |  | p.5 (Doc PAGE 3) DIMENSIONS (Bottom View) |
| Package Terminal Pad X Center-to-Center Pitch |  | 1.625 |  | ±0.10 | mm |  | p.5 (Doc PAGE 3) DIMENSIONS (Bottom View) |
| Suggested PCB Land Pad Length (X) |  | 1.00 |  |  | mm |  | p.5 (Doc PAGE 3) Suggest Layout (Top View) |
| Suggested PCB Land Pad Width (Y) |  | 0.90 |  |  | mm |  | p.5 (Doc PAGE 3) Suggest Layout (Top View) |
| Suggested PCB Land X Inner Gap |  | 0.85 |  |  | mm |  | p.5 (Doc PAGE 3) Suggest Layout (Top View) |
| Suggested PCB Land Y Inner Gap |  | 0.65 |  |  | mm |  | p.5 (Doc PAGE 3) Suggest Layout (Top View) |

## 3. Land Pattern, Stencil & Solder Mask

- **Pad**: 4 rectangular SMD pads (Top View): pad size 1.00 mm (X) × 0.90 mm (Y), X inner gap 0.85 mm (center pitch 1.85 mm, outer X span 2.85 mm), Y inner gap 0.65 mm (center pitch 1.55 mm, outer Y span 2.45 mm). (p.5 (Doc PAGE 3) Suggest Layout)
- **Stencil/Mask**: Datasheet does not specify custom stencil aperture reduction or solder mask expansion; use standard NSMD pads with 1:1 paste aperture on standard 0.12 mm JLCPCB SMT stencil. (p.5 (Doc PAGE 3) Suggest Layout)

## 4. Thermal Vias, Routing & Keepout

- **Thermal/Via**: Connect Pins 2 and 4 (GND) directly to the PCB ground plane using short traces and adjacent ground vias (do not place open vias inside the 1.00 × 0.90 mm solder pads). (p.5 (Doc PAGE 3) Connection & Suggest Layout)
- **High-Speed/Impedance**: Keep XTAL1/XTAL2 traces to the NFC transceiver IC as short and symmetric as possible to minimize stray capacitance so total load capacitance stays accurately tuned to CL = 10 pF. (p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 3)
- **Keepout/Clearance**: Board Flex qualification is 3 mm deviation for 60 sec (AEC-Q200-005); keep the ceramic package away from PCB V-score/breakaway edges and high-flexure mounting zones. (p.8 (Doc PAGE 6) RELIABILITY SPECIFICATIONS Item 1.6)
- **Keepout/Clearance**: Do not route unrelated digital or switching traces on the top layer beneath the 2.50 × 2.00 mm crystal body. (p.5 (Doc PAGE 3) DIMENSIONS & Suggest Layout)

## 5. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro footprint (C409397) Top View pin numbering is counter-clockwise starting bottom-left: Pin 1 (XTAL1), Pin 2 (GND), Pin 3 (XTAL2), Pin 4 (GND). (p.5 (Doc PAGE 3) DIMENSIONS & Connection)
- [ ] Verify SMD pad geometry: 4 pads of 1.00 × 0.90 mm, X inner gap 0.85 mm (1.85 mm center-to-center), Y inner gap 0.65 mm (1.55 mm center-to-center). (p.5 (Doc PAGE 3) Suggest Layout)
- [ ] Verify silkscreen Pin 1 dot is at bottom-left (Top View) outside the 2.85 × 2.45 mm pad span so assembly inspection aligns with the lid Pin 1 Index square (■). (p.5 (Doc PAGE 3) MARKING)

## 6. PCB Layout Rules & Soldering / MSL

- **[MUST] Land Pattern Accuracy** (p.5 (Doc PAGE 3) Suggest Layout): Use TXC suggested 2520 land pattern: 4 pads of 1.00 mm (X) × 0.90 mm (Y) with 0.85 mm X inner gap and 0.65 mm Y inner gap (Top View).
- **[MUST] Shield Grounding** (p.5 (Doc PAGE 3) Connection): Connect Pins 2 and 4 (GND) directly to the local ground plane with short traces and ground vias to ground the Kovar metal lid.
- **[RECOMMENDED] Stray Capacitance Control** (p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 3): Place Y1 and its C0G/NP0 load capacitors immediately adjacent to the NFC IC XTAL pins with minimal trace length and symmetric routing to maintain CL = 10 pF.
- **Soldering/MSL**: MSL: Level 1; RoHS Compliant. (p.1 & p.2 Cover Sheet)
- **Soldering/MSL**: Suggested reflow profile: Preheat 150 °C to 180 °C for 120 sec; above solder melting point 220 ± 10 °C for 60 sec. Min.; Peak temperature 260 ± 5 °C for 10 sec. Max. (p.5 (Doc PAGE 3) SUGGESTED REFLOW PROFILE)
- **Soldering/MSL**: Manual soldering: 350 ± 10 °C for 3 sec., max re-solder twice. NOTE: After welding manually, the product should be placed at least 2 hours before measurement/use. (p.5 (Doc PAGE 3) SUGGESTED MANUAL SOLDER CONDITION)
- **Soldering/MSL**: Solderability: 245 ± 5 °C, 5 ± 1 s (J-STD-002). Resistance to soldering heat: pre-heat 125 °C (60–120 s), test 260 ± 5 °C for 10 ± 1 s (MIL-STD-202 Method 210). (p.8 (Doc PAGE 6) RELIABILITY SPECIFICATIONS Items 1.4, 2.1)
- **Soldering/MSL**: Standard Reel Quantity: 3,000 pcs/reel on 8.00 mm tape (E = 8.00 mm, pitch D = 4.00 mm, reel diameter L = 178.0 mm); Pin 1 indicated by INDEX MARK. (p.7 (Doc PAGE 5) PACKING)

## 7. Mechanical & PCB Figures

### fig_02: Package Mechanical Dimensions (Top, Side, Bottom View) (`mechanical_outline`)
![Package Mechanical Dimensions (Top, Side, Bottom View)](../figures/fig_02_p05.png)
- **Summary**: Complete 2520 4-pad SMD ceramic package dimensions in mm including Top View, Side View, and Bottom View pad geometry.
  - Body outline: 2.50 ± 0.10 mm (L) × 2.00 ± 0.10 mm (W) × 0.55 mm Max (H).
  - Bottom View terminal pads: 0.725 ± 0.10 mm (X) × 0.675 ± 0.10 mm (Y), X center-to-center pitch 1.625 ± 0.10 mm, Y gap 0.70 ± 0.10 mm.
  - Bottom View explicitly shows Pin 3 with a 45° inner chamfer (bottom-right in Bottom View).

### fig_03: Suggested PCB Land Pattern (Top View) (`land_pattern`)
![Suggested PCB Land Pattern (Top View)](../figures/fig_03_p05.png)
- **Summary**: Manufacturer-recommended 4-pad copper land pattern for the 2.5 × 2.0 mm SMD crystal package.
  - Pad dimensions: 1.00 mm (X) × 0.90 mm (Y).
  - Inner pad spacing: 0.85 mm (X gap, 1.85 mm center pitch) × 0.65 mm (Y gap, 1.55 mm center pitch).

### fig_05: Suggested Reflow Profile and Manual Soldering Conditions (`reflow_profile`)
![Suggested Reflow Profile and Manual Soldering Conditions](../figures/fig_05_p05.png)
- **Summary**: Lead-free reflow temperature-time profile and manual soldering thermal limits.
  - Reflow: preheat 150–180 °C for 120 sec, ≥ 220 ± 10 °C for 60 sec Min., peak 260 ± 5 °C for 10 sec Max.
  - Manual solder: 350 ± 10 °C for 3 sec, max 2 re-solders, rest at least 2 hours afterward.


