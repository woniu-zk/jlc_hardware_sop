# AO3400A — PCB & DFM Design Guide

> [!WARNING]
> - **Missing Source (`package_mechanical_outline`)**: All 5 pages of the AOS AO3400A Rev 3 (Dec 2011) datasheet were inspected; p.1 shows only a 3D perspective SOT23 Top/Bottom View pinout with no mechanical outline drawing or dimensional table (body size, height, lead pitch, lead width).
> - **Missing Source (`pcb_land_pattern`)**: All 5 pages of the AOS AO3400A Rev 3 (Dec 2011) datasheet were inspected; no recommended PCB land pattern drawing or pad dimensions are included. Verify EasyEDA Pro C20917 SOT-23 footprint against IPC-7351.
> - **Missing Source (`soldering_and_msl`)**: All 5 pages of the datasheet were inspected; no reflow soldering profile, peak temperature, or Moisture Sensitivity Level (MSL) is specified.
> - **[W02_MISSING_LAND_PATTERN]** 源手册未附推荐 PCB 焊盘图，在立创EDA Pro 放置系统库后请按 IPC-7351 与实物尺寸复核
> - **[W08_VIEW_ORIENTATION_MISSING]** pinout_view='top_view' / land_pattern_view='unspecified' unspecified; verify Top/Bottom view to prevent footprint mirroring

## 1. Package & View Orientation

- **Package / Connector**: `SOT23`
- **Pinout View**: `top_view` | **Land Pattern View**: `unspecified`
- **Pin 1 Location & Order**: SOT23 Top View (p.1): 2-lead front edge has Pin 1 = Gate (G, left lead, marked by white Pin 1 dot on package top) and Pin 2 = Source (S, right lead); single-lead back edge has Pin 3 = Drain (D, centered). Bottom View (p.1) shows the mirrored underside with D at top-left, S at bottom-left, G at bottom-right.
- **Pin 1 / Polarity Marking**: White circular Pin 1 index dot on the top surface of the SOT23 package adjacent to the Gate (G) lead (p.1 Top View); asymmetric 3-lead package outline (2 leads on G/S side, 1 lead on D side).

## 2. Thermal Vias, Routing & Keepout

- **Thermal/Via**: RθJA (max 125°C/W steady-state, max 90°C/W for t ≤ 10s) is measured on a 1in² FR-4 board with 2oz copper in still air at TA=25°C. Because RθJL is max 80°C/W, heat exits primarily via the leads—expand copper pour on Drain (Pin 3) and Source (Pin 2) when carrying multi-amp or Boost switching currents on 1oz Cu boards. (p.2 Notes A, D, F & p.1 Thermal Characteristics)

## 3. EasyEDA Pro (立创EDA Pro) Footprint Verification

- [ ] Verify EasyEDA Pro C20917 SOT-23 footprint pad mapping in Top View: Pad 1 = Gate (G, bottom-left, Pin 1 dot), Pad 2 = Source (S, bottom-right), Pad 3 = Drain (D, top-center). (p.1 SOT23 Top View / Bottom View)
- [ ] Because the 5-page AOS AO3400A Rev 3 datasheet omits package mechanical dimensions and land pattern geometry, verify EasyEDA Pro C20917 SOT-23 pad size, pitch, and courtyard against IPC-7351 SOT-23 and the AOS SOT-23 package outline document before manufacturing. (p.1 SOT23 Pinout (No Mechanical Drawing in Datasheet))

## 4. PCB Layout Rules & Soldering / MSL

- **[RECOMMENDED] Drain/Source Copper Area for Thermal Spreading** (p.2 Notes A, D & p.1 Thermal Characteristics): Use wide copper pours on Drain (Pin 3) and Source (Pin 2) to reduce lead-to-ambient thermal resistance; datasheet RθJA (125°C/W max steady-state) requires 1in² of 2oz copper.
- **[RECOMMENDED] Compact Gate Drive & High-di/dt Switching Loops** (p.2 Switching Parameters (tr=2.5ns, tf=4ns, Ciss=630pF)): Keep the gate drive loop (driver -> Pin 1 G -> Pin 2 S -> driver return) and Boost switching loop (inductor -> Pin 3 D -> Pin 2 S -> PGND / rectifier / output cap) as short and low-inductance as possible to prevent Drain ringing above VDS max = 30V.

