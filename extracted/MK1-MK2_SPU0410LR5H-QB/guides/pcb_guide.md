# SPU0410LR5H-QB — PCB & DFM Design Guide

> [!WARNING]
> - **[bom_vs_datasheet] Acoustic port orientation (Top-Port vs Bottom-Port)**: BOM / role_hint: '模拟 MEMS 麦克风 (顶进音, ×2)' (claims Top-Port) vs Knowles SPU0410LR5H-QB Datasheet Rev H (p.1 description 'bottom port silicon microphone', p.1 product photo, p.5 §4 Bottom View 'AP', p.6 §5 PCB Land Pattern 'AP') → Follow manufacturer datasheet: SPU0410LR5H-QB is a BOTTOM-PORT MEMS microphone. PCB MUST include an acoustic port through-hole concentric with Pin 6 (inside Ø0.610 mm ID ring) and enclosure sound entry must route to the PCB bottom side — or replace the BOM part with a genuine top-port MEMS mic if top-side sound entry is required.
> - **[JLC DFM]** [JLC-2026-Q4] 器件禁止水洗/超声波清洗（含声孔或敏感腔体） — see §7
> - **Missing Source (`pcb_acoustic_port_drill_diameter`)**: Section 5 Example Land Pattern (p.6) labels the PCB acoustic port through-hole as '"AP" SEE NOTE' inside the Ø0.610 mm Pin 6 inner ring and defers exact PCB hole sizing to the external Knowles SiSonic™ Design Guide application note (package body AP is Ø0.25 ± 0.08 mm on p.5).
> - **Missing Source (`stencil_thickness_um`)**: Section 6 Example Solder Stencil Pattern (p.6) specifies aperture geometry and 0.150 mm webs on Pin 6, but does not state a recommended stencil foil thickness in µm.

## 1. Package & View Orientation

- **Package / Connector**: `LGA-6 Bottom-Port MEMS Microphone (Zero-Height SiSonic™, 3.76 × 3.00 × 1.10 mm)`
- **Pinout View**: `bottom_view` | **Land Pattern View**: `top_view`
- **Pin 1 Location & Order**: Package Bottom View (p.5 §4 right): Top row L→R = Pin 4 (VDD), Pin 5 (GND), Pin 1 (OUTPUT); Bottom row L→R = Pin 3 (GND), Pin 6 (GND ring around AP), Pin 2 (GND). PCB Top View Land Pattern (p.6 §5): Top row L→R = Pin 1 (OUTPUT), Pin 5 (GND), Pin 4 (VDD); Bottom row L→R = Pin 2 (GND), Pin 6 (GND ring around AP), Pin 3 (GND).
- **Pin 1 / Polarity Marking**: Circular Pin 1 dot marked on the top-left corner of the metal lid in Top View (p.5 §4 left, p.7 §7 Tape & Reel marking detail) adjacent to marking 'A "JIN NUMBER"'. Asymmetric pad layout (3 pads on Pin 1/5/4 end, 2 pads + AP ring on Pin 2/6/3 end) enforces unique rotational orientation.
- **Pitch**: `0.966 (Pins 1–5–4 horizontal), 1.015 (Pin 2–6–3 horizontal), 2.103 / 0.634 (vertical to AP center) mm` | **Body**: `3.76 × 3.00 (±0.10) mm` | **Max Height**: `1.20 (1.10 ± 0.10) mm`

## 2. Mechanical Dimensions

| Feature | Min | Nominal | Max | Tolerance | Unit | Alt Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Package Length (L) |  | 3.76 |  | ±0.10 | mm |  | p.5 §4 Mechanical Specifications Table |
| Package Width (W) |  | 3.00 |  | ±0.10 | mm |  | p.5 §4 Mechanical Specifications Table |
| Package Height (H) |  | 1.10 |  | ±0.10 | mm |  | p.5 §4 Mechanical Specifications Table |
| Component Body Acoustic Port (AP) Aperture Diameter |  | 0.25 |  | ±0.08 | mm | Package body bottom aperture only — distinct from PCB through-hole cutout (p.6) | p.5 §4 Mechanical Specifications Table |

## 3. PCB Cutouts, Holes & Apertures

- COMPONENT BODY APERTURE (NOT PCB HOLE): Package bottom acoustic port ('AP') is Ø0.25 ± 0.08 mm, located at X = centered (1.015 mm from Pin 2/3 centers), Y = 2.636 mm from the Pin 1/5/4 top body edge (2.103 mm below Pin 1/5/4 row, 0.634 mm above Pin 2/3 row). (p.5 §4 Mechanical Specifications Table & Bottom View)
- PCB ACOUSTIC PORT THROUGH-HOLE ('AP' SEE NOTE): A through-hole in the PCB MUST be drilled concentric with Pin 6 annular ground ring (pad OD Ø1.224 mm, pad ID Ø0.610 mm) so sound reaches the bottom-port MEMS aperture from the underside of the PCB. Page 6 does not fix a single numeric PCB drill diameter and refers to the Knowles SiSonic™ Design Guide; keep the PCB hole strictly within the Ø0.610 mm Pin 6 inner diameter (never intruding on the solder ring). Note JLCPCB min NPTH drill is 0.50 mm — verify whether an NPTH ≥ Ø0.50 mm leaves adequate solder-mask/ring margin inside Ø0.610 mm ID (only 0.055 mm radial clearance!) or consult Knowles Design Guide / plated acoustic port guidance. (p.6 §5 Example Land Pattern)

## 4. Land Pattern, Stencil & Solder Mask

- **Pad**: Pad diameters (1:1 with p.5 package pads): Pin 1 (OUTPUT) & Pin 4 (VDD) = Ø0.723 mm (2×); Pin 5 (GND) = Ø0.612 mm (1×); Pin 2 (GND) & Pin 3 (GND) = Ø0.562 mm (2×); Pin 6 (GND acoustic ring) = annular ring OD Ø1.224 mm / ID Ø0.610 mm. (p.6 §5 Example Land Pattern (PCB Top View))
- **Pad**: Pad center coordinates (PCB Top View, origin at Pin 6 / AP center): Pin 1 = (-0.966, +2.103) mm; Pin 5 = (0.000, +2.103) mm; Pin 4 = (+0.966, +2.103) mm; Pin 2 = (-1.015, -0.634) mm; Pin 6 = (0.000, 0.000) mm; Pin 3 = (+1.015, -0.634) mm. Verify exact pad-to-body offsets from p.5: 0.534 mm from left/right body edges to Pin 1/4 centers (span 1.932 mm); 0.485 mm from left/right body edges to Pin 2/3 centers (span 2.031 mm); 2.636 mm from top body edge to AP center. (p.6 §5 Example Land Pattern (PCB Top View); p.5 §4 Bottom View)
- **Pad**: Default mechanical tolerance is ±0.15 mm unless otherwise specified; third-angle projection used in Section 4 drawings. (p.5 §4 Notes)
- **Stencil/Mask**: Signal/power pads (Pins 1–5): 1:1 circular stencil apertures matching land pattern diameters (Ø0.723 mm 2×, Ø0.612 mm 1×, Ø0.562 mm 2×). (p.6 §6 Example Solder Stencil Pattern)
- **Stencil/Mask**: Acoustic ring Pin 6 stencil aperture: OD Ø1.224 mm, ID Ø0.610 mm, segmented into 4 equal arc quadrants by 4× 0.150 mm diagonal web bridges (at 45°/135°/225°/315°) to control paste volume, prevent solder collapse/wicking into the acoustic port hole, and still reflow into a continuous 360° acoustic seal. (p.6 §6 Example Solder Stencil Pattern)
- **Stencil/Mask**: Datasheet does not specify stencil foil thickness in µm; states 'Further optimizations based on application should be performed' and refers to the Knowles SiSonic™ Design Guide. (p.6 §6 Notes)

## 5. Thermal Vias, Routing & Keepout

- **Thermal/Via**: Do NOT place open vias inside the Pin 6 acoustic ring or bridging into the acoustic port hole, as air leaks destroy low-frequency response and solder wicking can block the port. Connect Pins 2, 3, 5, and 6 to the ground plane using clean short traces/tent-covered vias outside the acoustic seal ring. (p.6 §5 Example Land Pattern)
- **High-Speed/Impedance**: Route the analog OUTPUT trace (Pin 1) away from noisy digital clocks/switching lines with a solid GND reference beneath; place the 0.1 µF non-Class-2 decoupling capacitor close to VDD (Pin 4). (p.4 Interface Circuit)
- **Keepout/Clearance**: SMT PICK-AND-PLACE AREA: Vacuum pickup nozzle MUST only contact the hatched Pick Area on the top metal lid (3.324 mm × 2.534 mm; 0.250 mm inset from outer edge, corner radius R0.279 mm / R0.254 mm; lid flange 0.320 mm). Note: 'Pick Area only extends to 0.25 mm of any edge or hole unless otherwise specified.' (p.5 §4 Mechanical Specifications (Top View & Notes); p.7 §7 Notes)
- **Keepout/Clearance**: ACOUSTIC PORT KEEPOUT: Never pull a vacuum over the microphone port hole, never insert any object into the port hole, and never apply > 30 psi air pressure into the port hole. (p.9 §9(C) Additional Notes)
- **Keepout/Clearance**: Keep PCB bottom-side acoustic port hole completely unobstructed (no silkscreen, no solder mask plug, no components, and no enclosure obstruction blocking the acoustic path on the PCB bottom face). (p.6 §5 Example Land Pattern)

## 6. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro footprint for C2918083 is oriented in PCB TOP VIEW with Pin 1 at Top-Left (Top row L→R = 1, 5, 4; Bottom row L→R = 2, 6, 3) — NOT mirrored from Page 5 Bottom View! (p.6 §5-6 Example Land & Stencil Pattern)
- [ ] Verify Pin 6 is a full annular ring pad (OD Ø1.224 mm, ID Ø0.610 mm) with an unobstructed through-hole acoustic port inside the Ø0.610 mm inner diameter and NO solder paste covering the hole (4-quadrant segmented paste mask with 0.150 mm gaps per p.6 §6). (p.6 §5 Example Land Pattern)
- [ ] Verify pad diameters (Ø0.723 / Ø0.612 / Ø0.562 / Ø1.224-ID0.610 mm), exact pitches (0.966, 1.015, 2.103, 0.634 mm), courtyard/body outline (3.76 × 3.00 mm), and Pin 1 silkscreen dot at Top-Left. (p.5 §4 Mechanical Specifications)

## 7. JLCPCB (嘉立创) DFM Alerts (Baseline 2026-Q4)

- [JLC-2026-Q4] 器件禁止水洗/超声波清洗（含声孔或敏感腔体）：嘉立创 SMT 下单须备注免洗焊膏工艺并禁止板级超声波清洗。

## 8. PCB Layout Rules & Soldering / MSL

- **[MUST] No-Wash & Ultrasonic Cleaning Prohibition** (p.9 §9(C) Additional Notes): Do NOT board wash, clean, brush (with or without solvents), or expose to ultrasonic processing/welding/cleaning after reflow. Specify no-clean solder paste and mark 'NO WASH / NO ULTRASONIC' on JLCPCB/PCBA assembly notes.
- **[MUST] Bottom-Port PCB Acoustic Through-Hole** (p.6 §5 Example Land Pattern; p.5 §4): Include an unobstructed PCB through-hole concentric with Pin 6 annular ring (ID Ø0.610 mm) aligned with the package bottom acoustic port (Ø0.25 ± 0.08 mm), and verify hole diameter against JLCPCB NPTH capability and Knowles SiSonic™ Design Guide.
- **[MUST] Segmented Pin 6 Paste Mask** (p.6 §6 Example Solder Stencil Pattern): Segment the Pin 6 annular solder paste aperture into 4 quadrants separated by 0.150 mm webs to prevent solder paste from wicking into the acoustic port hole while maintaining a continuous 360° reflowed acoustic seal.
- **[MUST] Avoid Class 2 MLCCs Near Microphone** (p.4 Interface Circuit Note): Keep Class 2 dielectric ceramic capacitors (X5R/X7R/Y5V) away from the MEMS microphone to prevent mechanical/piezoelectric coupling into the acoustic sensor; use Class 1 (C0G/NP0) near the mic.
- **[MUST] SMT Pick-and-Place & Handling** (p.7 §7 Notes; p.5 §4; p.9 §9(C)): Restrict SMT vacuum pickup strictly to the top-lid Pick Area (p.5); never pull vacuum over the port hole, insert objects into the port, or apply > 30 psi air pressure.
- **Soldering/MSL**: MSL Class 1 (unlimited floor life at ≤ 30 °C / 85% R.H.; unopened ESD bag shelf life 12 months at ≤ 30 °C, 70% R.H. per p.7). Maximum of 3 reflow cycles is recommended (reliability tested to 5 cycles at +260 °C per p.10). (p.9 §9(A)-(B) Additional Notes)
- **Soldering/MSL**: Pb-Free reflow profile (IPC/JEDEC J-STD-020 Rev C, measured on package top surface): Ramp-up ≤ 3 °C/s; Preheat 150–200 °C for 60–180 s; Time above liquidus 217 °C for 60–150 s; Peak temperature TP = 260 °C (within 5 °C of peak for 20–40 s); Ramp-down ≤ 6 °C/s; Time 25 °C to Peak ≤ 8 min. (p.8 §8 Recommended Reflow Profile)
- **Soldering/MSL**: Strictly NO board washing, solvent brushing, or ultrasonic cleaning/welding after reflow; repacking vacuum rate must not exceed 0.5 atm/sec. (p.9 §9(C) Additional Notes)

## 9. Mechanical & PCB Figures

### fig_02: Mechanical Specifications and Pinout (`mechanical_outline`)
![Mechanical Specifications and Pinout](../figures/fig_02_p05.png)
- **Summary**: Complete Section 4 mechanical drawing (Top View with Pick Area & Pin 1 indicator, Side View, Bottom View with pad coordinates and Acoustic Port 'AP'), dimension table, pinout table (Pins 1–6), and tolerance/pick-area notes.
  - Body dimensions: L = 3.76 ± 0.10 mm, W = 3.00 ± 0.10 mm, H = 1.10 ± 0.10 mm; Component Body Acoustic Port (AP) = Ø0.25 ± 0.08 mm on bottom side.
  - Top View (left) shows Pin 1 dot at top-left and hatched Pick Area (3.324 × 2.534 mm, 0.250 mm inset from edge).
  - Bottom View (right, third-angle projection) shows Top row L→R = Pin 4 (VDD), 5 (GND), 1 (OUTPUT) and Bottom row L→R = Pin 3 (GND), 6 (GND ring around AP), 2 (GND).
  - Pad diameters: Ø0.723 mm (2×, Pins 1 & 4), Ø0.612 mm (Pin 5), Ø0.562 mm (2×, Pins 2 & 3), annular ring Pin 6 OD Ø1.224 mm / ID Ø0.610 mm.

### fig_03: Example Land Pattern (PCB Top View) (`land_pattern`)
![Example Land Pattern (PCB Top View)](../figures/fig_03_p06.png)
- **Summary**: Recommended PCB top-view footprint showing pad numbering (1–6), pad diameters, center-to-center pitches, and bottom-port PCB acoustic hole ('AP' SEE NOTE) concentric with Pin 6.
  - PCB Top View orientation: Top row L→R = Pin 1, 5, 4 (pitch 0.966 mm 2×); Bottom row L→R = Pin 2, 6, 3 (pitch 1.015 mm 2×).
  - Vertical spacing from AP/Pin 6 center: +2.103 mm to Pin 1/5/4 row, -0.634 mm to Pin 2/3 row.
  - Pin 6 annular copper ring is OD Ø1.224 mm, ID Ø0.610 mm; concentric PCB hole labeled '"AP" SEE NOTE' (size per Knowles SiSonic™ Design Guide).

### fig_04: Example Solder Stencil Pattern (PCB Top View) (`stencil_pattern`)
![Example Solder Stencil Pattern (PCB Top View)](../figures/fig_04_p06.png)
- **Summary**: Recommended PCB top-view solder paste stencil openings with 1:1 circular apertures for Pins 1–5 and 4-quadrant segmented ring aperture for Pin 6.
  - Pin 6 annular stencil aperture (OD Ø1.224 mm, ID Ø0.610 mm) is divided into 4 equal arcs by 4× 0.150 mm diagonal bridges to prevent solder wicking into the acoustic port.
  - Pins 1–5 use 1:1 circular apertures (Ø0.723 mm 2×, Ø0.612 mm 1×, Ø0.562 mm 2×).
  - Notes refer to the latest SiSonic™ Design Guide for AP size considerations and application-specific stencil optimization.

### fig_06: Recommended Reflow Profile (`reflow_profile`)
![Recommended Reflow Profile](../figures/fig_06_p08.png)
- **Summary**: Pb-Free SMD reflow temperature profile and parameter table based on IPC/JEDEC J-STD-020 Revision C (peak 260 °C).
  - Preheat: 150 °C to 200 °C for 60–180 seconds; Ramp-up ≤ 3 °C/s.
  - Time above liquidus (217 °C): 60–150 seconds.
  - Peak temperature TP = 260 °C, time within 5 °C of peak = 20–40 seconds; Ramp-down ≤ 6 °C/s; Time 25 °C to Peak ≤ 8 minutes.
  - All temperatures measured on package topside surface.


