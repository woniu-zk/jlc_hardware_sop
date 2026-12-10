# QMI8658C — PCB & DFM Design Guide

> [!WARNING]
> - **[datasheet_internal] Pin 10 and Pin 11 naming mismatch between pinout diagram and Table 3 / Application Diagrams**: p.11 Figure 7 & Figure 8: Pin 10 labeled CS-AUX, Pin 11 labeled SDO-AUX vs p.9-10 Figures 4–6, p.12 Table 3, p.88 Rev 1.0 History: Pin 10 named RESV, Pin 11 named RESV-NC → Use Rev 1.0 updated pin names RESV (Pin 10) and RESV-NC (Pin 11); CS-AUX/SDO-AUX in Figures 7–8 are legacy un-updated labels.
> - **[datasheet_internal] Pin 11 (RESV-NC) pin direction and termination guidance conflict**: p.10 §1.5 & Figures 4–6: Pin 11 (RESV-NC) is an output pin by default and should be left floating (Float); connecting High/Low requires Pin 10 (RESV) firmly tied to VDDIO first to disable Pin 11 output. vs p.12 Table 3: Lists Pin 11 Type as 'I' and states 'Connect to VDDIO or Logic High, GND or Logic Low. Refer to 1.5 Application Diagrams.' → Follow p.10 §1.5 and Figures 4–6: leave Pin 11 (RESV-NC) floating (must_leave_floating / EasyEDA Pro X) and connect Pin 10 (RESV) firmly to VDDIO to prevent output contention and leakage.
> - **[datasheet_internal] Pin 13 (SCL) function description typo in Table 3**: p.12 Table 3: Pin 13 (SCL) function prints 'I2C/I3C-UI Data (SDA) in I2C/I3C mode' vs p.10 Table 2, p.10 Figure 6, p.84 §16.3: Pin 13 is I2C/I3C Serial Clock (SCL) and SPI Serial Clock (SPC) → Table 3 contains a copy-paste typo; Pin 13 is definitively Serial Clock (SCL in I2C/I3C mode, SPC in SPI mode).
> - **[JLC DFM]** [JLC-2026-Q4] 器件湿敏等级 MSL 3（≥ MSL 3） — see §5
> - **Missing Source (`pcb_land_pattern`)**: Datasheet §17.1 provides only the LGA-14 package mechanical outline (Fig. 38) and omits a recommended PCB land pattern drawing and solder stencil aperture specification. Verify EasyEDA Pro library footprint against Fig. 38 pad dimensions (0.475 x 0.25 mm, 0.5 mm pitch, 0.1 mm pullback) and IPC-7351 LGA guidelines.
> - **[W02_MISSING_LAND_PATTERN]** 源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核
> - **[W08_VIEW_ORIENTATION_MISSING]** pinout_view='top_view' / land_pattern_view='unspecified' unspecified; verify Top/Bottom view to prevent footprint mirroring

## 1. Package & View Orientation

- **Package / Connector**: `LGA-14 (2.5 x 3.0 x 0.86 mm)`
- **Pinout View**: `top_view` | **Land Pattern View**: `unspecified`
- **Pin 1 Location & Order**: Top View (Pins Face Down, Fig. 7 & Fig. 38): Pin 1 is at the top-left corner along the 2.5 mm left edge; numbering runs counter-clockwise — Pins 1–4 down left edge (2.5 mm side), Pins 5–7 across bottom edge (3.0 mm side), Pins 8–11 up right edge (2.5 mm side), Pins 12–14 right-to-left across top edge (3.0 mm side). Bottom View (Pads Visible, Fig. 8 & Fig. 38): Pin 1 is at the top-right corner and runs clockwise.
- **Pin 1 / Polarity Marking**: Top face: circular Pin 1 identifier dot at top-left corner (Fig. 38 Top View; also shown as '●' at Row 3 left on Fig. 1 Top Mark). Bottom face: dedicated 0.3 ±0.05 mm × 0.1 ±0.05 mm rectangular Pin 1 identifier mark inset 0.1 mm from top-right corner above Pin 1 pad (Fig. 38 Detail 1).
- **Pitch**: `0.5 mm` | **Body**: `3.0 x 2.5 mm` | **Max Height**: `0.86 (±0.1) mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Package Body Length (3-pin sides) |  | 3.0 |  |  | mm | ±0.1 mm general tolerance (visually verified on Fig. 38 raster drawing) | p.86 §17.1 Figure 38 (Top & Bottom View) |
| Package Body Width (4-pin sides) |  | 2.5 |  |  | mm | ±0.1 mm general tolerance (visually verified on Fig. 38 raster drawing) | p.86 §17.1 Figure 38 (Top & Bottom View) |
| Package Total Height |  | 0.86 |  |  | mm | ±0.1 mm general tolerance; stackup = 0.76 ±0.05 mm mold cap + 0.1 ±0.05 mm substrate (visually verified on Fig. 38 raster drawing) | p.86 §17.1 Figure 38 (Side View) |

## 3. Thermal Vias, Routing & Keepout

- **Thermal/Via**: LGA-14 package has NO center exposed thermal pad — only 14 perimeter pads. Do NOT place an exposed thermal pad in the footprint center. (p.86 §17.1 Figure 38 (Bottom View))
- **Keepout/Clearance**: Align package orientation carefully with PCB system axes: looking at Top View with Pin 1 dot at the top-left corner (4-pin edge on left, 3-pin edge on top/bottom), +X points right (away from Pin 1 along 3.0 mm edge), +Y points up (toward Pins 14–12 along 2.5 mm edge), and +Z points upward out of the package top face (right-handed coordinate system). (p.14 §2 Figure 10)
- **Keepout/Clearance**: MEMS inertial sensor is sensitive to PCB mechanical stress (significant PCB stress shifts gyroscope/accelerometer calibration). Mount away from PCB flexing zones, board snap-off tabs, mounting screw bosses, and heavy connectors. (p.46 §5.10.6.5, p.73 §14.4)

## 4. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] CRITICAL Top View vs Bottom View check: Verify in EasyEDA Pro PCB footprint (always Top View looking down onto PCB) that Pin 1 is top-left, Pins 1–4 go down the 2.5 mm left edge, Pins 5–7 go left-to-right across the 3.0 mm bottom edge, Pins 8–11 go up the 2.5 mm right edge, and Pins 12–14 go right-to-left across the 3.0 mm top edge (counter-clockwise). (p.11 Fig. 7 & Fig. 8, p.86 Fig. 38)
- [ ] Verify package outline is 3.0 ±0.1 mm (X, 3-pin edges) × 2.5 ±0.1 mm (Y, 4-pin edges) × 0.86 ±0.1 mm height (0.76 ±0.05 mm mold cap + 0.1 ±0.05 mm substrate), NO center exposed pad, and 14 perimeter pads at 0.5 mm pitch (1.5 mm 4-pin span): pad length 0.475 ±0.05 mm, pad width 0.25 ±0.05 mm, pad-to-pad gap 0.25 ±0.05 mm, edge pullback 0.1 mm on all 4 sides, plus 0.3 ±0.05 × 0.1 ±0.05 mm bottom Pin 1 mark (Detail 1); verify land pattern expansion per IPC-7351 LGA guidelines. (p.86 §17.1 Figure 38 (Bottom View & Detail 1))
- [ ] Verify Pin 1 silkscreen dot outside courtyard aligns with Top View Pin 1 corner and record +X/+Y/+Z sensing axes on assembly silkscreen/layer. (p.14 §2 Figure 10)

## 5. JLCPCB (嘉立创) DFM Alerts (Baseline 2026-Q4)

- [JLC-2026-Q4] 器件湿敏等级 MSL 3（≥ MSL 3）：SMT 贴片前须确认防潮袋密封状态及车间寿命，超期须按 IPC/JEDEC J-STD-033 烘烤。

## 6. PCB Layout Rules & Soldering / MSL

- **[MUST] Decoupling Capacitor Placement** (p.13 §1.7 Table 4 & Fig. 9): Place 100 nF ceramic capacitors Cp1 (VDDIO, Pin 5) and Cp2 (VDD, Pin 8) immediately adjacent to their respective pins with short low-inductance return paths to Pins 6 & 7 (GND).
- **[MUST] Clean Power Rail Routing** (p.16-17 §3.3.1-3.3.3): Keep VDD and VDDIO traces low-impedance and free of switching noise/transients after Startup Delay to prevent POR/initialization failures.
- **[RECOMMENDED] MEMS PCB Stress Mitigation** (p.46 §5.10.6.5, p.73 §14.4): Place U5 away from board edges, V-score/mouse-bite breakaway tabs, mounting screws, and high-heat components to minimize PCB warpage and thermal/mechanical stress on the MEMS die.
- **[WARNING] Mechanical Shock Sensitivity** (p.15 §3.1 Table 5 Note 5): MEMS sensor is mechanical-shock sensitive (Abs Max 10,000 g for 0.2 ms un-powered); avoid harsh depaneling shock or dropping assembled PCBs.
- **Soldering/MSL**: Pb-Free Reflow Profile (JEDEC J-STD-020): Preheat Tsmin=150°C to Tsmax=200°C for tS=60–120 s; Liquidous TL=217°C maintained for tL=60–150 s; Ramp-up max 3°C/s; Peak body temperature TP=260°C (+0°C/-5°C), tP=30 s within 5°C of 260°C; Ramp-down max 6°C/s; Time 25°C to Peak max 8 minutes. (p.87 §17.2 Figure 39)
- **Soldering/MSL**: Moisture Sensitivity Level: MSL 3 per IPC/JEDEC J-STD-020D.01. Floor life after opening moisture-sealed bag is 168 hours at ambient to <=30°C and 60%RH; bake before reflow if exceeded. (p.87 §17.3)

## 7. Mechanical & PCB Figures

### fig_06: 14-Pin LGA 2.5 x 3.0 x 0.86 mm Package Drawing (Figure 38) (`mechanical_outline`)
![14-Pin LGA 2.5 x 3.0 x 0.86 mm Package Drawing (Figure 38)](../figures/fig_06_p86.png)
- **Summary**: Dimensioned mechanical drawing (Top View, Side View, Bottom View, and Detail 1 Pin 1 Identifier) of the 14-pin LGA package in millimeters.
  - Body: 3.0 × 2.5 × 0.86 mm (±0.1 mm general tolerance); mold cap 0.76 ±0.05 mm + substrate 0.1 ±0.05 mm.
  - 14 perimeter LGA pads at 0.5 mm pitch: pad length 0.475 ±0.05 mm, pad width 0.25 ±0.05 mm, gap 0.25 ±0.05 mm, 0.1 mm pullback from all 4 package edges, no exposed thermal pad.
  - Detail 1 shows a 0.3 ±0.05 × 0.1 ±0.05 mm rectangular Pin 1 mark on the bottom surface inset 0.1 mm from the top-right corner above Pin 1.

### fig_07: JEDEC J-STD-020 Pb-Free Reflow Profile (Figure 39) (`reflow_profile`)
![JEDEC J-STD-020 Pb-Free Reflow Profile (Figure 39)](../figures/fig_07_p87.png)
- **Summary**: Standard JEDEC J-STD-020 Pb-free reflow soldering temperature profile curve and parameter table for QMI8658C assembly.
  - Preheat 150°C–200°C for 60–120 s; Liquidous 217°C for 60–150 s; Peak body temperature 260°C (+0°C/-5°C) for 30 s within 5°C of peak.
  - Max ramp-up rate 3°C/s, max ramp-down rate 6°C/s, total time 25°C to peak <= 8 minutes.


