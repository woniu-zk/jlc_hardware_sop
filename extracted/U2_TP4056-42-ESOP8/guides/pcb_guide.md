# TP4056-42-ESOP8 — PCB & DFM Design Guide

> [!WARNING]
> - **[datasheet_internal] Pin numbering error in p.12 Fig. 6 (USB + AC adapter dual-input circuit)**: p.3 封装/订购信息, p.6 引脚功能, p.7 方框图, p.15 典型应用 (Pin 2=PROG, Pin 3=GND, Pin 4=VCC, Pin 5=BAT) vs p.12 图6 (labels BAT as Pin 3 and PROG as Pin 5) → Follow the official ESOP-8 pinout on p.3, p.6, p.7, and p.15 (Pin 2=PROG, Pin 3=GND, Pin 4=VCC, Pin 5=BAT). Page 12 Fig. 6 contains a diagram labeling error inherited from a 5-pin SOT-23 charger reference.
> - **[datasheet_internal] R_PROG = 1.2kΩ charging current (1000mA vs 900mA) and p.16 1300mA exceeding 1200mA abs max**: p.4 电特性 (RPROG=1.2kΩ → IBAT min 950 / typ 1000 / max 1050 mA) and p.8 formula R_PROG = 1200 / I_BAT (±10%) vs p.8 lookup table (RPROG=1.2kΩ → 900mA, 1.1kΩ → 1000mA) and p.16 Demo Board (RPROG=1kΩ → 1300mA, exceeding p.2 abs max 1200mA BAT pin current) → Use R_PROG = 1200 / I_BAT (±10%) and p.4 Electrical Characteristics as primary spec (1.2kΩ for nominal 1A; p.8 table reflects typical empirical derating to ~900mA). Never use R_PROG < 1.1kΩ or allow continuous I_BAT > 1000mA (abs max 1200mA on p.2).
> - **Missing Source (`pcb_land_pattern`)**: Datasheet provides the ESOP-8 package mechanical outline (p.13) and EMSOP-8 outline (p.14) plus qualitative thermal copper/via guidance (p.11, p.16), but omits a quantitative recommended PCB land pattern drawing.
> - **Missing Source (`stencil_aperture_spec`)**: Datasheet does not specify stencil thickness or exposed-pad solder paste aperture segmentation percentages.
> - **Missing Source (`msl_and_reflow_profile`)**: Datasheet lists max lead soldering temperature (260°C, 10s on p.2) but omits Moisture Sensitivity Level (MSL) and JEDEC J-STD-020 reflow temperature profile.
> - **[W02_MISSING_LAND_PATTERN]** 源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核
> - **[W08_VIEW_ORIENTATION_MISSING]** pinout_view='top_view' / land_pattern_view='unspecified' unspecified; verify Top/Bottom view to prevent footprint mirroring

## 1. Package & View Orientation

- **Package / Connector**: `ESOP-8 (8-Pin Exposed-Pad SOIC, 1.27mm pitch)`
- **Pinout View**: `top_view` | **Land Pattern View**: `unspecified`
- **Pin 1 Location & Order**: Top view: Pin 1 (TEMP) is at the upper-left corner marked by a circular Pin 1 index dot; pins run counter-clockwise 1–4 down the left side (TEMP, PROG, GND, VCC) and 5–8 up the right side (BAT, STDBY, CHRG, CE), with the exposed thermal pad (EP) centered underneath the package body (p.3, p.13).
- **Pin 1 / Polarity Marking**: Circular Pin 1 dot in top-left corner on package top face; laser marking shows Top Power logo, 'TP4056', and lot code 'XXXX' (p.3).
- **Pitch**: `1.270 (BSC) mm` | **Body**: `4.700-5.100 × 3.800-4.000 (overall E1 incl. leads: 5.800-6.200; bottom exposed thermal pad D1×E2: 3.202-3.402 × 2.313-2.513) mm` | **Max Height**: `1.750 mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A (Overall Package Height) | 1.350 |  | 1.750 |  | mm | 0.053 - 0.069 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| A1 (Standoff Height) | 0.050 |  | 0.150 |  | mm | 0.004 - 0.010 in (as printed in datasheet table) | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| A2 (Body Thickness) | 1.350 |  | 1.550 |  | mm | 0.053 - 0.061 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| b (Lead Width) | 0.330 |  | 0.510 |  | mm | 0.013 - 0.020 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| c (Lead Thickness) | 0.170 |  | 0.250 |  | mm | 0.006 - 0.010 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| D (Body Length) | 4.700 |  | 5.100 |  | mm | 0.185 - 0.200 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| D1 (Exposed Thermal Pad Length) | 3.202 |  | 3.402 |  | mm | 0.126 - 0.134 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| E (Body Width) | 3.800 |  | 4.000 |  | mm | 0.150 - 0.157 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| E1 (Overall Width, Lead-Tip to Lead-Tip) | 5.800 |  | 6.200 |  | mm | 0.228 - 0.244 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| E2 (Exposed Thermal Pad Width) | 2.313 |  | 2.513 |  | mm | 0.091 - 0.099 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| e (Lead Pitch) |  | 1.270 |  | BSC | mm | 0.050 in (BSC) | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| L (Lead Foot Length) | 0.400 |  | 1.270 |  | mm | 0.016 - 0.050 in | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |
| θ (Lead Foot Angle) | 0 |  | 8 |  | ° |  | p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png) |

## 3. Thermal Vias, Routing & Keepout

- **Thermal/Via**: Primary heat path flows from die to leadframe and through the bottom exposed thermal pad into the PCB copper plane. Connect the exposed pad to as wide a copper foil area as possible, extending outward to larger copper planes to dissipate heat into ambient air. (p.11 热考虑)
- **Thermal/Via**: Place an array of thermal vias inside the bottom exposed pad region connecting to inner and bottom-layer copper planes to minimize θJA and prevent premature thermal charge-current foldback (p.16 also notes backside vias aid hand-soldering by allowing solder fill from the rear). (p.11 热考虑, p.16 使用注意事项)
- **Thermal/Via**: Keep unrelated heat-generating components separated from TP4056 on the PCB, as external heat sources increase junction temperature and reduce maximum sustainable charging current. (p.11 热考虑)

## 4. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro C16581 (ESOP-8) library footprint matches p.13 package outline via IPC-7351: pitch e=1.270mm BSC, lead span E1=5.800–6.200mm, body D=4.700–5.100mm × E=3.800–4.000mm, lead width b=0.330–0.510mm, foot length L=0.400–1.270mm. (p.13 8引脚ESOP封装尺寸表 (embedded raster image, verified via fig_05_p13.png))
- [ ] Verify exposed thermal pad (Pin 9 / EP) matches D1=3.202–3.402mm × E2=2.313–2.513mm with adequate clearance to perimeter pins 1–8, connects to GND copper pour, and uses segmented stencil paste apertures (window-pane) plus appropriate JLCPCB thermal via strategy (standard tented/non-solder-wicking or epoxy-filled via-in-pad if SMT reflowing). (p.13 8引脚ESOP封装尺寸表, p.16 使用注意事项)
- [ ] Verify Pin 1 silkscreen dot/chamfer corresponds to top-left TEMP (Pin 1) in top view and counter-clockwise pin order 1–8. (p.3 封装/订购信息)

## 5. PCB Layout Rules & Soldering / MSL

- **[MUST] Exposed thermal pad soldering & copper pour** (p.16 p.11 热考虑, p.16 使用注意事项): Solder the ESOP-8 bottom exposed pad firmly to a large PCB copper area with sufficient thermal vias to internal/bottom copper planes; poor thermal sinking triggers 145°C thermal foldback and lowers charge current.
- **[MUST] Decoupling capacitor placement (VCC & BAT)** (p.16 使用注意事项): Place the 10µF and 0.1µF ceramic capacitors on both VCC (Pin 4) and BAT (Pin 5) immediately adjacent to the TP4056 pins to prevent voltage spikes and ensure loop stability.
- **[RECOMMENDED] PROG pin parasitic capacitance control** (p.10 稳定性的考虑): Keep the trace from PROG (Pin 2) to R_PROG short and away from noisy switching nodes to minimize parasitic capacitance C_PROG and maintain CC-loop stability.
- **[RECOMMENDED] Series thermal dissipation resistor placement (>700mA)** (p.16 使用注意事项): When using a 0.2–0.5Ω series resistor R_CC on VCC for >700mA charging, give R_CC adequate copper pad area for heat dissipation and keep it spaced slightly away from TP4056 so its heat does not couple back into the IC.
- **Soldering/MSL**: Maximum lead soldering temperature: 260°C for 10 seconds. (p.2 绝对最大额定值)
- **Soldering/MSL**: Bottom exposed thermal pad must be soldered reliably; backside thermal vias can assist hand-soldering by allowing solder application from the bottom side, while SMT reflow designs should control solder wicking into vias. (p.16 使用注意事项)

## 6. Mechanical & PCB Figures

### fig_05: ESOP-8 Package Mechanical Outline & Dimensions (with Exposed Thermal Pad) (`mechanical_outline`)
![ESOP-8 Package Mechanical Outline & Dimensions (with Exposed Thermal Pad)](../figures/fig_05_p13.png)
- **Summary**: ESOP-8 multi-view mechanical package outline drawing and complete millimeter/inch dimension table including bottom exposed thermal pad dimensions D1 and E2.
  - Body D=4.700–5.100 mm, E=3.800–4.000 mm, overall lead span E1=5.800–6.200 mm, max height A=1.750 mm.
  - Lead pitch e=1.270 mm (BSC), lead width b=0.330–0.510 mm, foot length L=0.400–1.270 mm.
  - Exposed thermal pad shown in dashed lines: D1=3.202–3.402 mm × E2=2.313–2.513 mm.


