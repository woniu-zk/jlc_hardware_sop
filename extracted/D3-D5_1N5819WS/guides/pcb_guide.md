# 1N5819WS — PCB & DFM Design Guide

> [!WARNING]
> - **[datasheet_internal] RθJA (80 °C/W) vs Power Derating Curve (PD = 250 mW at 25°C to 0 mW at 125°C)**: p.1 MAXIMUM RATINGS table: Typical Thermal Resistance (Note 2: Junction to Ambient) = 80 °C/W vs p.2 Power Derating Curve: PD = 250 mW at Ta=25°C derating linearly to 0 mW at Ta=125°C (implies RθJA = (125-25)/0.25 = 400 °C/W) → Adopt the conservative p.2 Power Derating Curve (PD <= 250 mW at 25°C, ~400 °C/W effective RθJA, consistent with standard SOD-323 thermal capability) for thermal sign-off.

## 1. Package & View Orientation

- **Package / Connector**: `SOD-323`
- **Pinout View**: `top_view` | **Land Pattern View**: `top_view`
- **Pin 1 Location & Order**: 2-terminal polarized SOD-323 diode: Cathode (K) is marked '-' with a cathode band on the molded body (left on p.1, right on p.3); Anode (A) is marked '+' on the unmarked end. Datasheet does not assign numeric pin 1/2.
- **Pin 1 / Polarity Marking**: Dark cathode band at one end of the SOD-323 body indicates Cathode ('-' / K); no alphanumeric marking code is published in this datasheet (p.1, p.3).
- **Pitch**: `2.15 (suggested pad center-to-center) mm` | **Body**: `1.600-1.800 x 1.200-1.400 (overall length E1: 2.250-2.750) mm` | **Max Height**: `1.000 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A (Total Package Height) |  |  | 1.000 |  | mm | max 0.039 inch | p.3 SOD-323 Package Outline Dimensions |
| A1 (Seating Plane Standoff) | 0.000 |  | 0.100 |  | mm | 0.000-0.004 inch | p.3 SOD-323 Package Outline Dimensions |
| A2 (Molded Body Thickness) | 0.800 |  | 0.900 |  | mm | 0.031-0.035 inch | p.3 SOD-323 Package Outline Dimensions |
| b (Lead Width) | 0.250 |  | 0.350 |  | mm | 0.010-0.014 inch | p.3 SOD-323 Package Outline Dimensions |
| c (Lead Thickness) | 0.080 |  | 0.150 |  | mm | 0.003-0.006 inch | p.3 SOD-323 Package Outline Dimensions |
| D (Body Width) | 1.200 |  | 1.400 |  | mm | 0.047-0.055 inch | p.3 SOD-323 Package Outline Dimensions |
| E (Body Length) | 1.600 |  | 1.800 |  | mm | 0.063-0.071 inch | p.3 SOD-323 Package Outline Dimensions |
| E1 (Overall Lead Tip-to-Tip Length) | 2.250 |  | 2.750 |  | mm | table prints 0.100-0.108 inch (note 1: mm is controlling dimension) | p.3 SOD-323 Package Outline Dimensions |
| L (Lead Length) |  | 0.475 |  | REF | mm | 0.019 REF inch | p.3 SOD-323 Package Outline Dimensions |
| L1 (Lead Foot Length) | 0.250 |  | 0.400 |  | mm | 0.010-0.016 inch | p.3 SOD-323 Package Outline Dimensions |
| θ (Lead Foot Angle) | 0 |  | 8 |  | ° |  | p.3 SOD-323 Package Outline Dimensions |
| Suggested Pad Center-to-Center Pitch |  | 2.15 |  | ±0.05 | mm |  | p.3 SOD-323 Suggested Pad Layout (visually verified via 300 DPI fig_03_p03.png) |
| Suggested Pad Width |  | 0.7 |  | ±0.05 | mm |  | p.3 SOD-323 Suggested Pad Layout (visually verified via 300 DPI fig_03_p03.png) |
| Suggested Pad Length |  | 0.7 |  | ±0.05 | mm |  | p.3 SOD-323 Suggested Pad Layout (visually verified via 300 DPI fig_03_p03.png) |

## 3. Land Pattern, Stencil & Solder Mask

- **Pad**: Suggested SOD-323 pad layout: two 0.7 mm × 0.7 mm square pads at 2.15 mm center-to-center pitch (general tolerance ±0.05 mm; controlling dimension in mm; for reference purposes only). (p.3 SOD-323 Suggested Pad Layout (visually verified via 300 DPI fig_03_p03.png))

## 4. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro SOD-323 footprint matches 0.7×0.7 mm pads at 2.15 mm pitch (overall outer pad span 2.85 mm covering E1 max = 2.750 mm) and displays an unambiguous cathode polarity bar. (p.3 SOD-323 Package Outline & Suggested Pad Layout)
- [ ] Because the datasheet uses '-' (Cathode) and '+' (Anode) rather than numeric pins 1/2, verify schematic symbol Cathode/Anode pin numbers match the EasyEDA Pro SOD-323 footprint polarity bar across D3, D4, and D5. (p.1 SOD-323 Polarity Diagram)

## 5. PCB Layout Rules & Soldering / MSL

- **[RECOMMENDED] Compact Charge-Pump Switching Loop** (p.1 FEATURES & p.3 SOD-323 Outline): Place D3, D4, D5 and their associated charge-pump flying/reservoir capacitors tightly around the e-paper driver boost pins to minimize high-frequency switching loop area and voltage overshoot.
- **Soldering/MSL**: Molded plastic SOD-323 case, UL 94V-0 flammability rating; supplied on 8 mm embossed carrier tape (7-inch reel, p.4). (p.1 MECHANICAL DATA)

## 6. Mechanical & PCB Figures

### fig_02: SOD-323 Package Outline Dimensions (`mechanical_outline`)
![SOD-323 Package Outline Dimensions](../figures/fig_02_p03.png)
- **Summary**: Top, side, and end mechanical outline views of SOD-323 plus millimeter and inch dimension table (A, A1, A2, b, c, D, E, E1, L, L1, θ).
  - Body E = 1.600–1.800 mm, D = 1.200–1.400 mm, overall lead span E1 = 2.250–2.750 mm, max height A = 1.000 mm, lead width b = 0.250–0.350 mm.
  - Dark band and '-' label mark Cathode on right; '+' label marks Anode on left.

### fig_03: SOD-323 Suggested PCB Pad Layout (`land_pattern`)
![SOD-323 Suggested PCB Pad Layout](../figures/fig_03_p03.png)
- **Summary**: Recommended SOD-323 two-pad layout showing 0.7 mm × 0.7 mm pads spaced 2.15 mm center-to-center (±0.05 mm general tolerance, controlling dimension in mm).
  - Pad dimensions 0.7 × 0.7 mm and pitch 2.15 mm are rendered inside an embedded raster image on p.3 and visually verified at 300 DPI.
  - Outer pad-to-pad span is 2.85 mm (2.15 + 0.70 mm), providing fillet allowance beyond E1 max = 2.750 mm.


