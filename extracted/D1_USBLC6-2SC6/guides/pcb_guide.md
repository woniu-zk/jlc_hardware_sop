# USBLC6-2SC6 — PCB & DFM Design Guide

> [!WARNING]
> - **Missing Source (`pcb_land_pattern`)**: Datasheet provides SOT-23-6 package outline dimensions on p.5 but omits a recommended PCB land pattern / solder mask / stencil drawing.
> - **[W02_MISSING_LAND_PATTERN]** 源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核
> - **[W08_VIEW_ORIENTATION_MISSING]** pinout_view='top_view' / land_pattern_view='unspecified' unspecified; verify Top/Bottom view to prevent footprint mirroring

## 1. Package & View Orientation

- **Package / Connector**: `SOT-23-6 (SOT23-6)`
- **Pinout View**: `top_view` | **Land Pattern View**: `unspecified`
- **Pin 1 Location & Order**: Top view with Pin 1 index dot at bottom-left: bottom row left-to-right = Pin 1 (I/O1), Pin 2 (GND), Pin 3 (I/O2); top row right-to-left = Pin 4 (I/O2), Pin 5 (VBUS), Pin 6 (I/O1) (counter-clockwise, p.1 §4 & p.6 §9).
- **Pin 1 / Polarity Marking**: Top marking 'UL26' on line 1, 'UMW yww' (yww = Batch Code) on line 2, with Pin 1 dot at bottom-left corner next to Pin 1 (p.6 §9).
- **Pitch**: `0.950 mm` | **Body**: `2.820-3.020 x 1.500-1.700 (lead span E: 2.650-2.950) mm` | **Max Height**: `1.250 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A (Total Package Height) | 1.050 |  | 1.250 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| A1 (Seating Plane Standoff) | 0.000 |  | 0.100 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| A2 (Molded Body Thickness) | 1.050 |  | 1.150 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| b (Lead Width) | 0.300 |  | 0.500 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| c (Lead Thickness) | 0.100 |  | 0.200 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| D (Body Length) | 2.820 |  | 3.020 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| E1 (Body Width) | 1.500 |  | 1.700 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| E (Overall Lead Tip-to-Tip Span) | 2.650 |  | 2.950 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| e (Lead Pitch) |  | 0.950 |  | BSC | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| e1 (Outer Lead Center-to-Center Span) | 1.800 |  | 2.000 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| L (Lead Foot Length) | 0.300 |  | 0.600 |  | mm |  | p.5 §8 SOT-23-6 Package Outline Dimensions |
| θ (Lead Foot Angle) | 0 |  | 8 |  | ° |  | p.5 §8 SOT-23-6 Package Outline Dimensions |

## 3. Thermal Vias, Routing & Keepout

- **High-Speed/Impedance**: Flow-through pinout (Pin 1<->Pin 6 = I/O1, Pin 3<->Pin 4 = I/O2) allows USB 2.0 D+/D- 90 Ω differential traces to pass straight across the SOT-23-6 package without stubs. (p.1 §4 Pinning information)

## 4. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro SOT-23-6 footprint matches lead pitch e=0.950 mm BSC, outer span E=2.650-2.950 mm, lead width b=0.300-0.500 mm, and IPC-7351 courtyard/pad extension. (p.5 §8 SOT-23-6 Package Outline Dimensions)
- [ ] Confirm Pin 1 silkscreen dot aligns with Pin 1 (I/O1, bottom-left when 'UL26' marking is upright) so Pin 2 (GND) and Pin 5 (VBUS) are not swapped. (p.6 §9 Ordering information)

## 5. PCB Layout Rules & Soldering / MSL

- **[MUST] ESD Placement & Low-Inductance Grounding** (p.1 §4 Pinning information): Place USBLC6-2SC6 as close as possible to the USB connector pins; connect Pin 2 (GND) directly to the ground plane with short wide trace/via to minimize ESD clamping inductance.
- **[RECOMMENDED] Flow-Through USB Differential Routing** (p.1 §4 Pinning information): Route USB D+ and D- straight through Pins 1->6 (I/O1) and Pins 3->4 (I/O2) to avoid stubs and preserve 90 Ω differential impedance.
- **Soldering/MSL**: Lead finish: Matte Tin; Pb-Free, Halogen Free, RoHS/WEEE compliant; UL 94V-0 flammability rating. (p.1 §3 Mechanical Characteristics)

## 6. Mechanical & PCB Figures

### fig_02: SOT-23-6 Package Outline Dimensions (`mechanical_outline`)
![SOT-23-6 Package Outline Dimensions](../figures/fig_02_p05.png)
- **Summary**: Top, side, and end mechanical outline views plus full millimeter dimension table (A, A1, A2, b, c, D, E1, E, e, e1, L, θ) for SOT-23-6.
  - Body D = 2.820–3.020 mm, E1 = 1.500–1.700 mm, overall lead span E = 2.650–2.950 mm, total height A = 1.050–1.250 mm.
  - Lead pitch e = 0.950 mm BSC; lead width b = 0.300–0.500 mm; foot length L = 0.300–0.600 mm.
  - No recommended PCB land pattern is provided on this page or elsewhere in the datasheet.


