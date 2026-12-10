# AO3401A — Schematic Design Guide

Designator: `Q3, Q4, Q5` | LCSC: `C5122001` | Variant: `AO3401A (SOT-23)`

> [!WARNING]
> - **[datasheet_internal] Thermal Resistance Junction-to-Ambient (RθJA)**: p.1 Thermal Characteristic table: RθJA = 104 °C/W vs p.5 Figure 14 legend: RθJA = 100 °C/W → Use the more conservative tabular value RθJA = 104 °C/W from p.1, which is algebraically consistent with PD = 1.2 W at TA = 25 °C and TJ(max) = 150 °C ((150 - 25) / 1.2 = 104.2 °C/W).
> - **Missing Source (`marking_code`)**: Datasheet does not specify package top-surface marking code or ordering information table across all 6 pages.
> - **Missing Source (`explicit_numeric_pin_labels`)**: Datasheet p.1 labels SOT-23 leads only with terminal symbols G, S, D on the 3D top-view diagram without printed numbers 1/2/3; pin numbers 1=G, 2=S, 3=D follow standard JEDEC TO-236 / SOT-23 convention and must be verified against the EasyEDA Pro library footprint.
> - **Missing Source (`footnote_definitions`)**: Tables on p.1 and p.2 reference Note 1, Note 2, Note 3, and Note 4, but footnote definitions are omitted from the 6-page PDF.
> - **Missing Source (`typical_application_circuit`)**: Datasheet provides only a switching test circuit (p.3 Fig.1) and no typical application circuit diagram.

## 1. Pinout & ERC Summary

- **Package**: `SOT-23` | **Pin Count**: `3` | **Exposed Pad**: `False`
- **ERC Unused Pin Actions**:
  - `see_note`: 1(G)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Drain-Source Voltage | VDS |  | -30 | V | TA=25°C | p.1 Absolute Maximum Ratings |
| Gate-Source Voltage | VGS | -12 | +12 | V | TA=25°C (datasheet limit: ±12V) | p.1 Absolute Maximum Ratings |
| Drain Current-Continuous | ID |  | -4.2 | A | TA=25°C | p.1 Absolute Maximum Ratings |
| Drain Current-Pulsed | IDM |  | -30 | A | TA=25°C (Note 1; footnote text omitted in PDF) | p.1 Absolute Maximum Ratings |
| Maximum Power Dissipation | PD |  | 1.2 | W | TA=25°C | p.1 Absolute Maximum Ratings |
| Operating Junction and Storage Temperature Range | TJ, TSTG | -55 | 150 | °C | Operating junction and storage | p.1 Absolute Maximum Ratings |

## 3. Thermal Parameters

| Parameter | Symbol | Min | Typ | Max | Unit | Notes | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Thermal Resistance, Junction-to-Ambient | RθJA |  | 104 |  | °C/W | p.1 table lists 104 °C/W (consistent with PD=1.2W at TA=25°C, TJ(max)=150°C); p.5 Fig.14 legend prints 100 °C/W — use conservative 104 °C/W. | p.1 Thermal Characteristic |

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Drain-Source Breakdown Voltage | BVDSS | VGS=0V, ID=-250µA, TA=25°C | -30 |  |  | V | p.2 Electrical Characteristics (Off Characteristics) |
| Zero Gate Voltage Drain Current | IDSS | VDS=-24V, VGS=0V, TA=25°C |  |  | -1 | µA | p.2 Electrical Characteristics (Off Characteristics) |
| Gate-Body Leakage Current | IGSS | VGS=±10V, VDS=0V, TA=25°C |  |  | ±100 | nA | p.2 Electrical Characteristics (Off Characteristics) |
| Gate Threshold Voltage | VGS(th) | VDS=VGS, ID=-250µA, TA=25°C | -0.7 | -1 | -1.3 | V | p.2 Electrical Characteristics (On Characteristics) |
| Drain-Source On-State Resistance | RDS(ON) | VGS=-10V, ID=-4.2A, TA=25°C |  | 48 | 55 | mΩ | p.2 Electrical Characteristics (On Characteristics) |
| Drain-Source On-State Resistance | RDS(ON) | VGS=-4.5V, ID=-4A, TA=25°C |  | 56 | 75 | mΩ | p.2 Electrical Characteristics (On Characteristics) |
| Drain-Source On-State Resistance | RDS(ON) | VGS=-2.5V, ID=-1A, TA=25°C |  | 72 | 90 | mΩ | p.2 Electrical Characteristics (On Characteristics) |
| Forward Transconductance | gFS | VDS=-5V, ID=-4.2A, TA=25°C |  | 10 |  | S | p.2 Electrical Characteristics (On Characteristics) |
| Input Capacitance | Ciss | VDS=-15V, VGS=0V, F=1.0MHz |  | 880 |  | pF | p.2 Electrical Characteristics (Dynamic Characteristics) |
| Output Capacitance | Coss | VDS=-15V, VGS=0V, F=1.0MHz |  | 105 |  | pF | p.2 Electrical Characteristics (Dynamic Characteristics) |
| Reverse Transfer Capacitance | Crss | VDS=-15V, VGS=0V, F=1.0MHz |  | 65 |  | pF | p.2 Electrical Characteristics (Dynamic Characteristics) |
| Turn-on Delay Time | td(on) | VDD=-15V, ID=-4.2A, VGS=-10V, RGEN=6Ω |  | 7 |  | ns | p.2 Electrical Characteristics (Switching Characteristics) |
| Turn-on Rise Time | tr | VDD=-15V, ID=-4.2A, VGS=-10V, RGEN=6Ω |  | 3 |  | ns | p.2 Electrical Characteristics (Switching Characteristics) |
| Turn-Off Delay Time | td(off) | VDD=-15V, ID=-4.2A, VGS=-10V, RGEN=6Ω |  | 30 |  | ns | p.2 Electrical Characteristics (Switching Characteristics) |
| Turn-Off Fall Time | tf | VDD=-15V, ID=-4.2A, VGS=-10V, RGEN=6Ω |  | 12 |  | ns | p.2 Electrical Characteristics (Switching Characteristics) |
| Total Gate Charge | Qg | VDS=-15V, ID=-4.2A, VGS=-4.5V |  | 8.5 |  | nC | p.2 Electrical Characteristics (Switching Characteristics) |
| Gate-Source Charge | Qgs | VDS=-15V, ID=-4.2A, VGS=-4.5V |  | 1.8 |  | nC | p.2 Electrical Characteristics (Switching Characteristics) |
| Gate-Drain Charge | Qgd | VDS=-15V, ID=-4.2A, VGS=-4.5V |  | 2.7 |  | nC | p.2 Electrical Characteristics (Switching Characteristics) |
| Diode Forward Voltage | VSD | VGS=0V, IS=-4.2A, TA=25°C |  |  | -1.2 | V | p.2 Electrical Characteristics (Drain-Source Diode Characteristics) |

## 5. Design Formulas

- **Steady-State Conduction Power & Junction Temperature** (p.1 Thermal Characteristic & p.4 Fig.8): `PD = ID^2 * RDS(ON)(TJ);  TJ = TA + PD * RθJA <= 150°C`
  - Constraints: RθJA = 104 °C/W (p.1), PD(max) = 1.2 W at TA = 25°C. Account for normalized RDS(ON) temperature coefficient from p.4 Fig.8 (~1.5x at TJ = 150°C relative to 25°C).
  - Example: At ID = -2.0A, VGS = -4.5V (RDS(ON) max 75mΩ @ 25°C, ~100mΩ hot): PD ≈ 0.40W, ΔT ≈ 41.6°C.
- **Peak Transient Junction Temperature** (p.5 Figure 14): `TJ,PK = TA + PDM * r(t) * RθJA  (D = Ton / T)`
  - Constraints: r(t) is the normalized effective transient thermal impedance read from p.5 Fig.14 for pulse duration Ton and duty cycle D = Ton/T. Note: p.5 Fig.14 annotates 'TJ,PK = TA + PDM·ZθJA·RθJA' with RθJA = 100 °C/W; use conservative RθJA = 104 °C/W from p.1.

## 6. Strapping, Boot & Unused Pins

- **Unused Pin**: All 3 terminals (G, S, D) are active in circuit; never leave Gate (Pin 1) floating — tie Gate to Source through a pull-up resistor when driven by open-drain or Hi-Z MCU pins. (p.1 Circuit diagram)

## 7. Schematic Design Rules

- **[MUST] Gate-Source Voltage Limit (|VGS| ≤ 12V)** (p.1 Absolute Maximum Ratings): Keep |VGS| strictly within ±12V absolute maximum (lower than ±20V standard MOSFETs). If switching supply rails above 12V (up to -30V VDS), add a resistive divider or Zener clamp between Gate and Source.
- **[MUST] High-Side Orientation & Body Diode Blocking** (p.1 Circuit diagram): For high-side load/domain switches, connect Source (Pin 2, S) to the input power rail and Drain (Pin 3, D) to the load so the intrinsic body diode (Anode=D, Cathode=S) blocks when OFF. Remember a single P-MOSFET body diode conducts whenever VD > VS + |VSD|; use back-to-back MOSFETs or a dedicated OR-ing topology if reverse blocking is required.
- **[MUST] Sufficient Gate Drive & Defined OFF State** (p.2 Electrical Characteristics & p.4 Fig.9): VGS(th) is -0.7V to -1.3V and RDS(ON) increases steeply below |VGS| ≈ 2.5V (p.4 Fig.9). Drive |VGS| ≥ 2.5V (ideally 3.3V–10V, ≤ 12V) for low RDS(ON) and include a G-to-S pull-up resistor so VGS = 0V keeps the switch OFF during MCU reset or Hi-Z states.
- **[RECOMMENDED] Inrush Limiting & SOA Compliance** (p.5 Figure 13 Safe Operation Area): When switching rails with heavy bulk capacitance, add a series gate resistor or RC soft-start network so turn-on inrush current and VDS stay within the p.5 Fig.13 Safe Operation Area (IDM = -30A pulsed, PD = 1.2W continuous at TA = 25°C).

## 8. Reference Figures

### fig_01: SOT-23 Pin Configuration and P-MOSFET Circuit Diagram (`pinout_diagram`)
![SOT-23 Pin Configuration and P-MOSFET Circuit Diagram](../figures/fig_01_p01.png)
- **Summary**: Top-perspective 3D SOT-23 package pinout (bottom-left G, bottom-right S, top-center D) paired with the P-channel enhancement MOSFET schematic symbol showing intrinsic body diode orientation.
  - SOT-23 top-view terminal assignment: bottom-left = G (Pin 1), bottom-right = S (Pin 2), top-center = D (Pin 3); datasheet prints letter symbols only without numeric pin labels.
  - Circuit diagram confirms P-channel enhancement MOSFET symbol with intrinsic body diode Anode at Drain (D) and Cathode at Source (S).

### fig_03: Safe Operation Area and Normalized Transient Thermal Impedance (`other`)
![Safe Operation Area and Normalized Transient Thermal Impedance](../figures/fig_03_p05.png)
- **Summary**: Figure 13 (Safe Operation Area at TJ(Max)=150°C, TA=25°C for 10µs to DC) and Figure 14 (Normalized Maximum Transient Thermal Impedance r(t) vs square-wave pulse duration).
  - Figure 13 defines RDS(ON)-limited and thermal-limited operating boundaries across pulse widths from 10µs up to DC for inrush and surge validation.
  - Figure 14 legend annotates RθJA = 100 °C/W, conflicting with p.1 Thermal Characteristic table (RθJA = 104 °C/W); use conservative 104 °C/W.


