# SIQ-02FVS3 — PCB & DFM Design Guide

> [!WARNING]
> - **[JLC DFM]** [JLC-2026-Q4] 原厂推荐钢网厚度 150µm 与嘉立创 SMT 整板默认 120µm 存在差异 — see §7

## 1. Package & View Orientation

- **Package / Connector**: `SMT Reflow Side/Dial Rotary Encoder + Slide/Push Switch (SIQ-02FVS3, with ø14.5 mm black dial knob)`
- **Pinout View**: `top_view` | **Land Pattern View**: `top_view`
- **Pin 1 Location & Order**: Top view (looking down at black dial knob with the 4 electrical terminals at the bottom edge): electrical terminals left-to-right are A (x=-4.0 mm), S (x=-1.475 mm), C (x=+1.475 mm), B (x=+4.0 mm) relative to dial center (p.3 SIQ-02FVS3).
- **Pin 1 / Polarity Marking**: Asymmetric mechanical outline with 2 locator bosses (2-ø1.55 mm) at y=+4.5 mm below dial center, 4 electrical terminals along bottom edge (y=+7.25 mm), and 'MITSUMI' molded on lower-left housing (p.3).
- **Pitch**: `Non-uniform: A-B outer span 8.0 mm, S-C inner span 2.95 mm (A-S and C-B = 2.525 mm) mm` | **Body**: `Frame 10.3 x 11.1 (3.85+7.25); Dial Knob ø14.5±0.1 mm` | **Max Height**: `4 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dial Knob Outer Diameter (Black) |  | 14.5 |  | ±0.1 | mm |  | p.3 SIQ-02FVS3 Mechanical Outline |
| Total Mounting Height Above PCB |  | 4 |  |  | mm |  | p.3 SIQ-02FVS3 Mechanical Outline |
| Dial Knob Thickness |  | 2 |  |  | mm |  | p.3 SIQ-02FVS3 Mechanical Outline |
| Switch Housing Width |  | 10.3 |  |  | mm |  | p.3 SIQ-02FVS3 Mechanical Outline |
| Dial Center to Top Frame Edge |  | 3.85 |  |  | mm |  | p.3 SIQ-02FVS3 Mechanical Outline |
| Dial Center to Bottom Terminal Edge |  | 7.25 |  |  | mm |  | p.3 SIQ-02FVS3 Mechanical Outline |
| Electrical Terminal Width (4x) |  | 1 |  | +0/-0.1 | mm |  | p.3 SIQ-02FVS3 Mechanical Outline |
| Outer Electrical Terminal Span (A to B) |  | 8 |  |  | mm |  | p.3 SIQ-02FVS3 Mechanical Outline & Land Dimensions |
| Inner Electrical Terminal Span (S to C) |  | 2.95 |  |  | mm |  | p.3 SIQ-02FVS3 Mechanical Outline & Land Dimensions |
| Locator Boss Diameter (2x, plastic boss on component base) |  | 1.55 |  | +0/-0.05 | mm |  | p.3 SIQ-02FVS3 Mechanical Outline |
| Locator Boss Protrusion Depth Below Seating Plane |  | 0.5 |  |  | mm |  | p.3 SIQ-02FVS3 Mechanical Outline |
| PCB NPTH Locator Hole Diameter (2x) |  | 1.6 |  | +0.05/0 | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB NPTH Locator Hole Center-to-Center Pitch |  | 6 |  | ±0.05 | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB NPTH Locator Hole Offset Below Dial Center |  | 4.5 |  | ±0.05 | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB Electrical Solder Pad Width (4x) |  | 1.3 |  |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB Electrical Solder Pad Y-Extent Below Dial Center | 7.1 |  | 8.3 |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB Side Anchor Pad Width (4x) |  | 1.2 |  |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB Side Anchor Pad Height (4x) |  | 1.3 |  |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB Side Anchor Pad Horizontal Center Span |  | 9.6 |  |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB Upper Side Anchor Pad Y-Offset Below Dial Center |  | 1.3 |  |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB Lower Side Anchor Pad Y-Offset Below Dial Center |  | 5.4 |  |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB 45° Angled Anchor Pad Radial Width (2x) |  | 0.85 |  |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB 45° Angled Anchor Pad Tangential Length (2x) |  | 1.2 |  |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |
| PCB 45° Angled Anchor Pad Inner Radial Distance from Dial Center (2x) |  | 4 |  |  | mm |  | p.3 SIQ-02FVS3 Land Dimensions |

## 3. PCB Cutouts, Holes & Apertures

- 2× NPTH locating holes: ø1.6 +0.05/-0 mm, spaced 6±0.05 mm horizontally (±3.0 mm from dial centerline) and located 4.5 mm below the dial knob center (mating with component's 2× ø1.55 +0/-0.05 mm, 0.5 mm tall locating bosses). (p.3 SIQ-02FVS3 Land Dimensions)

## 4. Land Pattern, Stencil & Solder Mask

- **Pad**: 4 electrical SMT pads along bottom edge: each 1.3 mm wide × 1.2 mm tall (y=7.1 to 8.3 mm below dial center), centered at x = -4.0 (A), -1.475 (S), +1.475 (C), +4.0 (B) mm. (p.3 SIQ-02FVS3 Land Dimensions)
- **Pad**: 4 side SMT mechanical anchor pads: each 1.2 mm wide × 1.3 mm tall, horizontal center span 9.6 mm (x = ±4.8 mm), vertical centers at y = 1.3 mm and y = 5.4 mm below dial center. (p.3 SIQ-02FVS3 Land Dimensions)
- **Pad**: 2 upper angled SMT mechanical anchor pads rotated 45° (left and right of vertical centerline above dial center): 0.85 mm (radial) × 1.2 mm (tangential), inner edge at 4.0 mm radius from dial center. (p.3 SIQ-02FVS3 Land Dimensions)
- **Stencil/Mask**: Datasheet specifies Metal_Mask (stencil) thickness t = 150 µm (0.15 mm) with Aperture Rate: 100%. (p.3 SIQ-02FVS3 Land Dimensions)

## 5. Thermal Vias, Routing & Keepout

- **Keepout/Clearance**: The ø14.5±0.1 mm black dial knob extends radially 7.25 mm from the dial center (overhanging the 10.3 mm housing width by ~2.1 mm per side and the 3.85 mm top frame edge by 3.4 mm) at 2 mm height above the PCB (4 mm total height). Keep components taller than 2 mm outside the ø14.5 mm rotation & slide envelope, plus radial slide travel clearance. (p.3 SIQ-02FVS3 Mechanical Outline)
- **Keepout/Clearance**: If the dial knob is positioned to protrude past the PCB edge for side-thumb operation (per system design), verify enclosure cutout clearance and PCB panelization V-cut/mouse-bite keepout. (p.3 SIQ-02FVS3 Mechanical Outline)

## 6. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Confirm the EasyEDA Pro footprint is for reflow SMT SIQ-02FVS3 (10 SMT pads + 2× ø1.6 mm NPTH locator holes), NOT THT hand-soldering SIQ-02FVS1 (6× ø1.1 mm PTH + 2× ø1.55 mm holes). (p.3 SIQ-02FVS3 Land Dimensions)
- [ ] Verify pad numbering/order A (x=-4.0), S (x=-1.475), C (x=+1.475), B (x=+4.0) from left to right in Top View, plus all 6 mechanical anchor pads (2 angled 45° + 4 side pads). (p.3 SIQ-02FVS3 Mechanical Outline & Land Dimensions)

## 7. JLCPCB (嘉立创) DFM Alerts (Baseline 2026-Q4)

- [JLC-2026-Q4] 原厂推荐钢网厚度 150µm 与嘉立创 SMT 整板默认 120µm 存在差异：请评估局部阶梯钢网、调整开口面积比或核对整板细间距器件锡量平衡。

## 8. PCB Layout Rules & Soldering / MSL

- **[MUST] NPTH Locating Holes & 6 Mechanical Anchor Pads** (p.3 SIQ-02FVS3 Land Dimensions): Include both ø1.6 +0.05/-0 mm NPTH locating holes (6±0.05 mm spacing) and all 6 SMT mechanical anchor pads to withstand the 3~6 N radial slide actuation force without lifting electrical pads.
- **[WARNING] Stencil Thickness 150 µm vs Standard 120 µm** (p.3 SIQ-02FVS3 Land Dimensions): Datasheet recommends 150 µm metal mask at 100% aperture rate; if assembling with JLCPCB standard 120 µm stencil, monitor solder volume on the 6 mechanical anchor pads or specify 0.15 mm stencil if fine-pitch ICs on the board allow.
- **Soldering/MSL**: SIQ-02FVS3 is the SMT reflow-soldering type ('3 = Re-flow soldering type'); supplied on 24 mm tape-and-reel (1000 pcs per ø380 mm reel per p.4, 500 pcs pack per p.2 TYPE table). (p.1 FEATURES & MODEL NAME CODE)

## 9. Mechanical & PCB Figures

### fig_01: SIQ-02FVS3 Mechanical Outline, Terminals & Equivalent Circuit (`mechanical_outline`)
![SIQ-02FVS3 Mechanical Outline, Terminals & Equivalent Circuit](../figures/fig_01_p03.png)
- **Summary**: Multi-view mechanical outline of reflow SMT SIQ-02FVS3 (ø14.5±0.1 mm black dial knob, 4 mm height, 10.3 mm width, 2-ø1.55 mm bosses), terminal legend (A/B=ENCODER, S=SLIDE SW, C=COM), and internal equivalent circuit.
  - Top view with terminals at bottom shows electrical terminals left-to-right: A, S, C, B (outer span 8 mm, inner span 2.95 mm, terminal width 1 +0/-0.1 mm).
  - Dial knob is ø14.5±0.1 mm (2 mm thick) mounted 2 mm above PCB seating plane (4 mm total height); housing is 10.3 mm wide × 11.1 mm (3.85 + 7.25 mm).
  - Bottom view shows 2 locating bosses ø1.55 +0/-0.05 mm (0.5 mm tall) spaced 6 mm apart at 4.5±0.05 mm below dial center.

### fig_02: SIQ-02FVS3 Recommended PCB Land Dimensions & Metal Mask (`land_pattern`)
![SIQ-02FVS3 Recommended PCB Land Dimensions & Metal Mask](../figures/fig_02_p03.png)
- **Summary**: Recommended SMT PCB land pattern for SIQ-02FVS3 showing 4 electrical pads, 4 side anchor pads, 2 angled 45° anchor pads, 2× ø1.6 +0.05/-0 mm NPTH holes, and 150 µm stencil specification.
  - 2× ø1.6 +0.05/-0 mm NPTH locator holes at 6±0.05 mm horizontal pitch, 4.5 mm below dial center.
  - 4 electrical pads (1.3 × 1.2 mm, y=7.1..8.3 mm) plus 4 side pads (1.2 × 1.3 mm, span 9.6 mm, y=1.3 & 5.4 mm) and 2 angled 45° pads (0.85 × 1.2 mm at R=4 mm).
  - Explicitly specifies Metal_Mask: t=150 µm, Aperture Rate: 100%.


