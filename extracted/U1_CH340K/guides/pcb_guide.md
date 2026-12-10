# CH340K — PCB & DFM Design Guide

> [!WARNING]
> - **[bom_vs_datasheet] Package designation (ESOP-10 vs ESSOP-10)**: BOM role_hint: 'USB 转串口烧录/调试芯片 (ESOP-10)' vs Datasheet p.1 §2 & p.2 §3 Package Table: 'ESSOP-10' (body width 3.9mm / 150mil, pin pitch 1.00mm / 39mil, '带底板的窄距 10 脚贴片') → Follow datasheet package ESSOP-10 (1.00mm pitch, 3.9mm body width, exposed bottom pad 0# GND); verify EasyEDA Pro / LCSC C968586 footprint uses 1.00mm pitch (NOT 1.27mm standard ESOP pitch).
> - **Missing Source (`pcb_land_pattern`)**: Datasheet CH340DS1 (v3D) does not provide a recommended PCB land pattern, pad dimensions, or stencil aperture drawing for ESSOP-10; verify EasyEDA Pro / LCSC C968586 library footprint via IPC-7351 and WCH package drawing.
> - **Missing Source (`package_mechanical_outline_full`)**: Datasheet p.2 §3 table specifies only ESSOP-10 body width (3.9mm / 150mil) and pin pitch (1.00mm / 39mil); body length, lead span, max height, lead dimensions, and bottom exposed pad (0# GND) dimensions are omitted from CH340DS1 v3D.
> - **Missing Source (`soldering_and_msl`)**: Datasheet CH340DS1 (v3D) does not specify MSL level or peak reflow soldering profile.
> - **[W02_MISSING_LAND_PATTERN]** 源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核
> - **[W08_VIEW_ORIENTATION_MISSING]** pinout_view='top_view' / land_pattern_view='unspecified' unspecified; verify Top/Bottom view to prevent footprint mirroring

## 1. Package & View Orientation

- **Package / Connector**: `ESSOP-10`
- **Pinout View**: `top_view` | **Land Pattern View**: `unspecified`
- **Pin 1 Location & Order**: Top view: Pin 1 (UD+) at top-left, counter-clockwise numbering 1-5 down the left edge and 6-10 up the right edge; bottom exposed pad is designated Pin 0 (GND) (p.1 §3, p.2 §3-4).
- **Pin 1 / Polarity Marking**: Not detailed in CH340DS1 v3D mechanical data; verify Pin 1 dot/chamfer silkscreen orientation against EasyEDA Pro / LCSC C968586 ESSOP-10 footprint.
- **Pitch**: `1.00 mm` | **Body**: `3.9 width (body length not specified in CH340DS1 v3D) mm` | **Max Height**: ` mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Package body width (塑体宽度) |  | 3.9 |  |  | mm | 150 mil | p.2 §3 Package Table (CH340K / ESSOP-10) |
| Pin pitch (引脚间距) |  | 1.00 |  |  | mm | 39 mil | p.2 §3 Package Table (CH340K / ESSOP-10) |

## 3. Thermal Vias, Routing & Keepout

- **Thermal/Via**: Bottom exposed pad (Pin 0, GND) is an optional GND connection per WCH datasheet (may connect to GND or float for PCB routing convenience); Pin 3 (GND) MUST connect directly to USB GND. If Pin 0 pad is grounded on PCB, keep solder paste coverage and any thermal vias IPC-7351 compliant to prevent solder wicking. (p.2 §3 note; p.9 §7.8)
- **High-Speed/Impedance**: Route USB D+ (Pin 1) and D- (Pin 2) closely in parallel as a differential pair; surround/flank both sides with ground traces or copper pour to reduce external interference. Do NOT add series resistors on UD+/UD- (p.2 note & §4). (p.6 §7.1 PCB Layout Guidelines)

## 4. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro / LCSC C968586 footprint is ESSOP-10 with 1.00mm (39mil) pin pitch and 3.9mm (150mil) body width — NOT standard 1.27mm ESOP pitch. (p.2 §3 Package Table (CH340K / ESSOP-10))
- [ ] Verify Pin 0 exposed bottom pad mapping and clearance (optional GND connection) and confirm Pin 3 (GND) has a solid direct connection to USB GND. (p.2 p.1 §3; p.2 §3 note & §4)
- [ ] Verify top-view counter-clockwise pin numbering: Pins 1-5 on left (UD+, UD-, GND, DTR#, CTS#) and Pins 6-10 on right (RTS#, VCC, TXD, RXD, V3) matching figures/fig_01_p01.png. (p.1 §3 CH340K Pinout)
- [ ] Because CH340DS1 v3D omits full mechanical dimensions and land pattern, verify body length, lead span, pad sizes, and exposed pad size against WCH package outline drawing / IPC-7351 and LCSC C968586 3D model. (p.2 §3 Package Table)

## 5. PCB Layout Rules & Soldering / MSL

- **[MUST] Decoupling Capacitor Placement** (p.6 §7.1): Place 0.1µF decoupling capacitors for VCC (Pin 7) and V3 (Pin 10, in 5V mode) as close as possible to the corresponding CH340K pins.
- **[MUST] USB Differential Pair Routing** (p.6 §7.1; p.2 §3 note): Route UD+ (Pin 1) and UD- (Pin 2) closely in parallel with ground traces or copper pour on both sides for EMI shielding; do not place series resistors in the signal path.
- **[MUST] Ground Pin vs Exposed Pad Routing** (p.2 §3 note; p.9 §7.8): Route Pin 3 (GND) directly to USB bus ground; Pin 0 bottom exposed pad may be connected to GND or left floating depending on routing convenience.
- **Soldering/MSL**: Lead-free ESSOP-10 package, RoHS compliant. No MSL rating or reflow profile is specified in CH340DS1 v3D. (p.1 §2 Features)

