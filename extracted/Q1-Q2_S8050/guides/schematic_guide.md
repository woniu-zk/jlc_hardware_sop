# S8050 — Schematic Design Guide

Designator: `Q1, Q2` | LCSC: `C2146` | Variant: `S8050 (SOT-23, Marking: J3Y, LCSC C2146)`

> [!WARNING]
> - **Missing Source (`typical_application_circuit`)**: Discrete SOT-23 NPN transistor datasheet does not include a typical application schematic or external component sizing table.

## 1. Pinout & ERC Summary

- **Package**: `SOT-23` | **Pin Count**: `3` | **Exposed Pad**: `False`

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Collector-Base Voltage | VCBO |  | 40 | V | Ta = 25 °C unless otherwise noted | p.1 MAXIMUM RATINGS Table |
| Collector-Emitter Voltage | VCEO |  | 25 | V | Ta = 25 °C unless otherwise noted | p.1 MAXIMUM RATINGS Table |
| Emitter-Base Voltage | VEBO |  | 5 | V | Ta = 25 °C unless otherwise noted | p.1 MAXIMUM RATINGS Table |
| Collector Current | IC |  | 500 | mA | Ta = 25 °C (0.5 A per FEATURES) | p.1 MAXIMUM RATINGS Table |
| Collector Power Dissipation | PC |  | 300 | mW | Ta = 25 °C (derates linearly to 0 mW at Ta = 150 °C per p.2 PC-Ta curve) | p.1 MAXIMUM RATINGS Table |
| Operation Junction and Storage Temperature Range | TJ, Tstg | -55 | +150 | °C |  | p.1 MAXIMUM RATINGS Table |

## 3. Thermal Parameters

| Parameter | Symbol | Min | Typ | Max | Unit | Notes | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Thermal Resistance From Junction To Ambient | RθJA |  |  | 417 | °C/W | Consistent with PC = 300 mW at Ta = 25 °C and TJ(max) = 150 °C ((150 - 25) / 0.3 = 416.7 °C/W) | p.1 MAXIMUM RATINGS Table |

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Collector-base breakdown voltage | V(BR)CBO | IC = 100 μA, IE = 0 | 40 |  |  | V | p.1 ELECTRICAL CHARACTERISTICS Table |
| Collector-emitter breakdown voltage | V(BR)CEO | IC = 1 mA, IB = 0 | 25 |  |  | V | p.1 ELECTRICAL CHARACTERISTICS Table |
| Emitter-base breakdown voltage | V(BR)EBO | IE = 100 μA, IC = 0 | 5 |  |  | V | p.1 ELECTRICAL CHARACTERISTICS Table |
| Collector cut-off current (CBO) | ICBO | VCB = 40 V, IE = 0 |  |  | 0.1 | μA | p.1 ELECTRICAL CHARACTERISTICS Table |
| Collector cut-off current (CEO) | ICEO | VCE = 20 V, IB = 0 |  |  | 0.1 | μA | p.1 ELECTRICAL CHARACTERISTICS Table |
| Emitter cut-off current | IEBO | VEB = 5 V, IC = 0 |  |  | 0.1 | μA | p.1 ELECTRICAL CHARACTERISTICS Table |
| DC current gain (1) | hFE(1) | VCE = 1 V, IC = 50 mA | 120 |  | 400 | dimensionless | p.1 ELECTRICAL CHARACTERISTICS & CLASSIFICATION OF hFE(1) Tables |
| DC current gain (2) | hFE(2) | VCE = 1 V, IC = 500 mA | 50 |  |  | dimensionless | p.1 ELECTRICAL CHARACTERISTICS Table |
| Collector-emitter saturation voltage | VCE(sat) | IC = 500 mA, IB = 50 mA |  |  | 0.6 | V | p.1 ELECTRICAL CHARACTERISTICS Table |
| Base-emitter saturation voltage | VBE(sat) | IC = 500 mA, IB = 50 mA |  |  | 1.2 | V | p.1 ELECTRICAL CHARACTERISTICS Table |
| Transition frequency | fT | VCE = 6 V, IC = 20 mA, f = 30 MHz | 150 |  |  | MHz | p.1 ELECTRICAL CHARACTERISTICS Table |

## 5. Schematic Design Rules

- **[MUST] Safe Operating Envelope & Thermal Derating** (p.1 MAXIMUM RATINGS Table & p.2 PC-Ta curve): Keep VCEO <= 25 V, VCBO <= 40 V, VEBO <= 5 V, IC <= 500 mA, and PC <= 300 mW at Ta = 25 °C. Above 25 °C ambient, derate PC linearly at 2.4 mW/°C (1 / RθJA, RθJA = 417 °C/W) to 0 mW at 150 °C.
- **[MUST] Base Current Limiting & Saturation Drive** (p.1 ELECTRICAL CHARACTERISTICS & p.2 VCEsat/VBEsat curves): Always place a series resistor in the BASE (Pin 1) path to limit base current and protect against reverse VEB > 5 V (e.g., 10 kΩ series base resistors in standard 3.3 V ESP32 DTR/RTS cross-coupled auto-download circuits). For heavy-load switching up to 500 mA, drive at forced beta = 10 (IB = IC / 10) to guarantee VCE(sat) <= 0.6 V and VBE(sat) <= 1.2 V.
- **[MUST] Pinout Verification in EasyEDA Pro** (p.1 SOT-23 Pinout Diagram & Marking): Confirm EasyEDA Pro schematic symbol pin numbers match JSCJ S8050 SOT-23 physical pins: Pin 1 = BASE, Pin 2 = EMITTER, Pin 3 = COLLECTOR (marking J3Y). Complimentary PNP pair is S8550.
- **[RECOMMENDED] hFE Rank Tolerance Margin** (p.1 CLASSIFICATION OF hFE(1) Table): Design switching circuits assuming worst-case hFE(1) >= 120 (at IC = 50 mA) or hFE(2) >= 50 (at IC = 500 mA) across all ranks (L: 120-200, H: 200-350, J: 300-400) so circuit operation does not depend on a specific hFE bin.

## 6. Reference Figures

### fig_01: SOT-23 Pinout Diagram (`pinout_diagram`)
![SOT-23 Pinout Diagram](../figures/fig_01_p01.png)
- **Summary**: 3D top-perspective pinout diagram for JSCJ S8050 in SOT-23 package showing exact pin numbering and terminal assignment.
  - Pin 1 = BASE (bottom-left lead on two-lead edge in top view)
  - Pin 2 = EMITTER (bottom-right lead on two-lead edge in top view)
  - Pin 3 = COLLECTOR (single top-center lead in top view)
  - Package top marking specified on p.1 as 'J3Y'

### fig_04: Typical Characteristics Curves (`other`)
![Typical Characteristics Curves](../figures/fig_04_p02.png)
- **Summary**: Eight characteristic graphs for S8050 at Ta = 25 °C and 100 °C: Static IC-VCE, hFE-IC, VCEsat-IC, VBEsat-IC, IC-VBE, Cob/Cib-VCB/VEB, fT-IC, and PC-Ta thermal derating.
  - hFE-IC (VCE = 1 V): flat gain up to ~100 mA (~200 at 25 °C, ~300 at 100 °C), rolling off toward 500 mA
  - VCEsat-IC (beta = 10): ~18 mV typical at IC = 10 mA, ~60 mV at 100 mA, rising to ~200 mV typical at 500 mA
  - VBEsat-IC (beta = 10): ~0.72 V typical at IC = 10 mA (Ta = 25 °C), ~0.95 V at 500 mA
  - PC-Ta curve: flat 300 mW up to Ta = 25 °C, then linear derating to 0 mW at Ta = 150 °C


