# AO3401A — PCB & DFM Design Guide

> [!WARNING]
> - **[datasheet_internal] Thermal Resistance Junction-to-Ambient (RθJA)**: p.1 Thermal Characteristic table: RθJA = 104 °C/W vs p.5 Figure 14 legend: RθJA = 100 °C/W → Use the more conservative tabular value RθJA = 104 °C/W from p.1, which is algebraically consistent with PD = 1.2 W at TA = 25 °C and TJ(max) = 150 °C ((150 - 25) / 1.2 = 104.2 °C/W).
> - **Missing Source (`pcb_land_pattern`)**: Datasheet provides SOT-23 package mechanical outline (p.6) but does not include a recommended PCB land pattern / footprint drawing across all 6 pages.
> - **Missing Source (`soldering_reflow_and_msl`)**: Datasheet does not specify reflow soldering profile, peak temperature, stencil thickness, or MSL rating across all 6 pages.
> - **[W09_VALUE_GROUNDING_UNVERIFIED]** Page 1 is scanned/unmapped/Type3-font; could not text-verify numeric values: schematic.absolute_maximum_ratings[0].max_val='-30', schematic.absolute_maximum_ratings[1].min_val='-12', schematic.absolute_maximum_ratings[1].max_val='+12', schematic.absolute_maximum_ratings[2].max_val='-4.2', schematic.absolute_maximum_ratings[3].max_val='-30' (+4 more)
> - **[W09_VALUE_GROUNDING_UNVERIFIED]** Page 2 is scanned/unmapped/Type3-font; could not text-verify numeric values: schematic.key_electrical_characteristics[0].min_val='-30', schematic.key_electrical_characteristics[1].max_val='-1', schematic.key_electrical_characteristics[2].max_val='±100', schematic.key_electrical_characteristics[3].min_val='-0.7', schematic.key_electrical_characteristics[3].typ_val='-1' (+19 more)
> - **[W09_VALUE_GROUNDING_UNVERIFIED]** Page 6 is scanned/unmapped/Type3-font; could not text-verify numeric values: pcb.dimensions[0].min_val='0.900', pcb.dimensions[0].max_val='1.150', pcb.dimensions[1].min_val='0.000', pcb.dimensions[1].max_val='0.100', pcb.dimensions[2].min_val='0.900' (+19 more)
> - **[W02_MISSING_LAND_PATTERN]** 源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核
> - **[W08_VIEW_ORIENTATION_MISSING]** pinout_view='top_view' / land_pattern_view='unspecified' unspecified; verify Top/Bottom view to prevent footprint mirroring

## 1. Package & View Orientation

- **Package / Connector**: `SOT-23`
- **Pinout View**: `top_view` | **Land Pattern View**: `unspecified`
- **Pin 1 Location & Order**: Top View (p.1 SOT23 3D drawing & p.6 Top View outline): 2 leads along the bottom edge, 1 centered lead on the top edge. Pin 1 = Gate (G, bottom-left), Pin 2 = Source (S, bottom-right), Pin 3 = Drain (D, top-center) per JEDEC TO-236 / SOT-23 numbering. Note: datasheet p.1 marks terminal letters G/S/D without numeric labels 1/2/3.
- **Pin 1 / Polarity Marking**: Asymmetric 3-lead SOT-23 package (2 leads on one side, 1 centered lead on opposite side) mechanically keys orientation; no top-surface marking code or Pin 1 index dot is specified in the datasheet (checked p.1–p.6).
- **Pitch**: `0.950 TYP (e, half-pitch); 1.800–2.000 (e1, Pin 1 to Pin 2 center-to-center) mm` | **Body**: `2.800–3.000 × 1.200–1.400 (overall lead-tip width E1: 2.250–2.550) mm` | **Max Height**: `1.150 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A (Overall height) | 0.900 |  | 1.150 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| A1 (Standoff height) | 0.000 |  | 0.100 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| A2 (Body height) | 0.900 |  | 1.050 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| b (Lead width) | 0.300 |  | 0.500 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| c (Lead thickness) | 0.080 |  | 0.150 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| D (Body length) | 2.800 |  | 3.000 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| E (Body width) | 1.200 |  | 1.400 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| E1 (Overall width, lead tip to tip) | 2.250 |  | 2.550 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| e (Lead pitch, Pin 1/2 to Pin 3 centerline) |  | 0.950 |  | TYP | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| e1 (Lead pitch, Pin 1 to Pin 2 center-to-center) | 1.800 |  | 2.000 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| L (Lead length) |  | 0.550 |  | REF | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| L1 (Lead foot length) | 0.300 |  | 0.500 |  | mm |  | p.6 Package Outline Dimensions (SOT-23) |
| θ (Lead foot angle) | 0 |  | 8 |  | ° |  | p.6 Package Outline Dimensions (SOT-23) |

## 3. Thermal Vias, Routing & Keepout

- **Thermal/Via**: SOT-23 has no exposed thermal pad (RθJA = 104 °C/W, PD = 1.2 W max at TA = 25 °C). Provide generous copper pours connected to Drain (Pin 3) and Source (Pin 2) pads for heat spreading and low conduction loss when carrying continuous load current up to -4.2 A. (p.1 Absolute Maximum Ratings & Thermal Characteristic)

## 4. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro SOT-23 symbol-to-footprint pin assignment: Pin 1 = G (bottom-left, Top View), Pin 2 = S (bottom-right, Top View), Pin 3 = D (top-center, Top View). (p.1 Package and Pin Configuration)
- [ ] Because the datasheet omits a recommended land pattern, verify the EasyEDA Pro SOT-23 library footprint per IPC-7351 against D = 2.800–3.000 mm, overall lead span E1 = 2.250–2.550 mm, lead width b = 0.300–0.500 mm, pitch e = 0.950 mm TYP (e1 = 1.800–2.000 mm), and foot length L1 = 0.300–0.500 mm. (p.6 Package Outline Dimensions (SOT-23))

## 5. PCB Layout Rules & Soldering / MSL

- **[RECOMMENDED] Power-Path Copper & Thermal Spreading** (p.1 Absolute Maximum Ratings & Thermal Characteristic): Use wide copper pours on Drain (Pin 3) and Source (Pin 2) sized for load current (rated up to -4.2A continuous at TA = 25°C, PD = 1.2W, RθJA = 104°C/W) and place thermal stitching vias outside the SMD pads to transfer heat to inner/bottom copper layers.
- **[RECOMMENDED] Short Gate Drive Loop** (p.2 Switching Characteristics): Place the gate pull-up resistor and series gate resistor close to Pin 1 (G) and Pin 2 (S) to keep the gate drive loop compact and prevent ringing or false turn-on during fast switching (td(on) = 7ns, tr = 3ns).

## 6. Mechanical & PCB Figures

### fig_02: SOT-23 Package Outline Dimensions (`mechanical_outline`)
![SOT-23 Package Outline Dimensions](../figures/fig_02_p06.png)
- **Summary**: Top, side, and end mechanical outline drawings of the 3-lead SOT-23 package together with the complete millimeter dimension table (A, A1, A2, b, c, D, E, E1, e, e1, L, L1, θ).
  - Body D = 2.800–3.000 mm, E = 1.200–1.400 mm; overall lead tip-to-tip width E1 = 2.250–2.550 mm; max height A = 1.150 mm.
  - Lead pitch e = 0.950 mm TYP (half-pitch), e1 = 1.800–2.000 mm (Pin 1 to Pin 2), lead width b = 0.300–0.500 mm, foot length L1 = 0.300–0.500 mm.
  - No recommended PCB land pattern is provided on p.6 or elsewhere in the PDF; verify EasyEDA Pro SOT-23 footprint per IPC-7351.


