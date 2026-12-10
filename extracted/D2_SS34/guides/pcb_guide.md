# SS34 — PCB & DFM Design Guide

## 1. Package & View Orientation

- **Package / Connector**: `DO-214AC / SMA`
- **Pinout View**: `top_view` | **Land Pattern View**: `top_view`
- **Pin 1 Location & Order**: 2-terminal polarized SMD diode: Cathode (K) is the color-band end (left in p.1 top view); Anode (A) is the unmarked end (right in p.1 top view). Datasheet does not assign numeric pin 1/2.
- **Pin 1 / Polarity Marking**: Color band on molded plastic body denotes cathode (K) end; top marking reads 'MDD / SS34' (p.1).
- **Pitch**: `3.93 (suggested pad center-to-center C) mm` | **Body**: `3.80-4.50 x 2.30-2.80 (overall lead length 4.70-5.30) mm` | **Max Height**: `2.45 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Body Length | 3.80 |  | 4.50 |  | mm | 0.150-0.177 inch | p.1 DO-214AC/SMA Package Outline |
| Body Width | 2.30 |  | 2.80 |  | mm | 0.090-0.110 inch | p.1 DO-214AC/SMA Package Outline |
| Overall Length (Lead-to-Lead) | 4.70 |  | 5.30 |  | mm | 0.184-0.209 inch | p.1 DO-214AC/SMA Package Outline |
| Total Package Height | 1.85 |  | 2.45 |  | mm | 0.073-0.097 inch | p.1 DO-214AC/SMA Package Outline |
| Lead Width | 1.30 |  | 1.70 |  | mm | 0.051-0.067 inch | p.1 DO-214AC/SMA Package Outline |
| Lead Foot Length | 0.75 |  | 1.55 |  | mm | 0.029-0.061 inch | p.1 DO-214AC/SMA Package Outline |
| Lead Thickness | 0.152 |  | 0.305 |  | mm | 0.006-0.012 inch | p.1 DO-214AC/SMA Package Outline |
| Seating Plane Standoff | 0.05 |  | 0.20 |  | mm | 0.002-0.008 inch | p.1 DO-214AC/SMA Package Outline |
| Pad Layout A (Pad Width) |  | 1.68 |  |  | mm | 0.066 inch | p.3 Suggested Pad Layout |
| Pad Layout B (Pad Length) |  | 1.52 |  |  | mm | 0.060 inch | p.3 Suggested Pad Layout |
| Pad Layout C (Pad Center-to-Center Pitch) |  | 3.93 |  |  | mm | 0.154 inch | p.3 Suggested Pad Layout |
| Pad Layout D (Inner Pad-to-Pad Gap) |  | 2.41 |  |  | mm | 0.095 inch | p.3 Suggested Pad Layout |
| Pad Layout E (Overall Outer Pad Span) |  | 5.45 |  |  | mm | 0.215 inch | p.3 Suggested Pad Layout |

## 3. Land Pattern, Stencil & Solder Mask

- **Pad**: Suggested SMA pad layout: two rectangular pads 1.68 mm (A) × 1.52 mm (B), center-to-center pitch 3.93 mm (C), inner gap 2.41 mm (D), outer span 5.45 mm (E). (p.3 Suggested Pad Layout)

## 4. Thermal Vias, Routing & Keepout

- **Thermal/Via**: RθJA = 70 °C/W is measured on PCB mounted with 5.0 × 5.0 mm (0.2 × 0.2 inch) copper pad areas; provide generous copper pours on both Cathode and Anode pads when carrying >1 A continuous current to keep lead temperature TL <= 100 °C. (p.1 Note 2 & p.2 Fig.1)

## 5. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro SMA (DO-214AC) footprint has clear cathode silkscreen bar matching the package color band (Cathode = K) and pad geometry consistent with A=1.68 mm, B=1.52 mm, C=3.93 mm, E=5.45 mm. (p.1 Mechanical Data & p.3 Suggested Pad Layout)
- [ ] Because the datasheet does not label numeric pins 1/2, verify schematic symbol Cathode/Anode pin numbers match the EasyEDA Pro SMA footprint polarity bar. (p.1 Mechanical Data)

## 6. PCB Layout Rules & Soldering / MSL

- **[RECOMMENDED] Thermal Copper Area on Power Path** (p.1 Note 2): Use wide copper pours (target >=5.0 × 5.0 mm copper area where space permits) on cathode and anode pads to match the 70 °C/W thermal characterization and minimize voltage drop/heating.
- **Soldering/MSL**: High temperature soldering guaranteed: 250 °C / 10 seconds at terminals; terminals solderable per MIL-STD-750, Method 2026; UL 94V-0 molded plastic body; RoHS compliant. (p.1 Features & Mechanical Data)

## 7. Mechanical & PCB Figures

### fig_01: DO-214AC/SMA Package Outline & Cathode Polarity Diagram (`mechanical_outline`)
![DO-214AC/SMA Package Outline & Cathode Polarity Diagram](../figures/fig_01_p01.png)
- **Summary**: Top and side mechanical outline of JEDEC DO-214AC/SMA package with dual inch/(mm) dimensions and cathode band polarity symbol.
  - Color band on left end marks the Cathode (K), aligned with the diode symbol pointing left below the outline.
  - Overall length 4.70–5.30 mm, body 3.80–4.50 × 2.30–2.80 mm, height 1.85–2.45 mm, lead width 1.30–1.70 mm.

### fig_02: DO-214AC/SMA Suggested PCB Pad Layout (`land_pattern`)
![DO-214AC/SMA Suggested PCB Pad Layout](../figures/fig_02_p03.png)
- **Summary**: Recommended SMA two-pad land pattern drawing and dimension table in mm and inches (A=1.68, B=1.52, C=3.93, D=2.41, E=5.45 mm).
  - Each pad is 1.68 mm wide (A) × 1.52 mm long (B), spaced 3.93 mm center-to-center (C) with 2.41 mm inner gap (D) and 5.45 mm outer span (E).


