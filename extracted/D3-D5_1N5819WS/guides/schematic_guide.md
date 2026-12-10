# 1N5819WS — Schematic Design Guide

Designator: `D3, D4, D5` | LCSC: `C191023` | Variant: `1N5819WS`

> [!WARNING]
> - **[datasheet_internal] RθJA (80 °C/W) vs Power Derating Curve (PD = 250 mW at 25°C to 0 mW at 125°C)**: p.1 MAXIMUM RATINGS table: Typical Thermal Resistance (Note 2: Junction to Ambient) = 80 °C/W vs p.2 Power Derating Curve: PD = 250 mW at Ta=25°C derating linearly to 0 mW at Ta=125°C (implies RθJA = (125-25)/0.25 = 400 °C/W) → Adopt the conservative p.2 Power Derating Curve (PD <= 250 mW at 25°C, ~400 °C/W effective RθJA, consistent with standard SOD-323 thermal capability) for thermal sign-off.
> - **Missing Source (`marking_code`)**: Datasheet specifies the cathode band polarity marking on p.1 and p.3 but does not list an alphanumeric top-marking code for 1N5819WS.

## 1. Pinout & ERC Summary

- **Package**: `SOD-323` | **Pin Count**: `2` | **Exposed Pad**: `False`

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Maximum Recurrent Peak Reverse Voltage | VRRM |  | 40 | V |  | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (1N5819WS) |
| Maximum RMS Voltage | VRMS |  | 28 | V |  | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (1N5819WS) |
| Maximum DC Blocking Voltage | VDC |  | 40 | V |  | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (1N5819WS) |
| Maximum Average Forward Rectified Current | I(AV) |  | 1.0 | A |  | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (1N5819WS) |
| Peak Forward Surge Current (8.3ms single half sine wave) | IFSM |  | 25 | A | 8.3ms single half sine wave superimposed on rated load (JEDEC method), TL=70°C | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (1N5819WS) |
| Power Dissipation | PD |  | 250 | mW | Ta<=25°C (derates linearly to 0 mW at Ta=125°C) | p.2 Power Derating Curve |
| Operating and Storage Temperature Range | TJ, TSTG | -50 | +125 | °C |  | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS |

## 3. Thermal Parameters

| Parameter | Symbol | Min | Typ | Max | Unit | Notes | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Typical Thermal Resistance (Junction to Ambient) | RθJA |  | 80 |  | °C/W |  | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (Note 2) |

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Maximum Forward Voltage at 1.0A DC | VF | IF=1.0A DC, TA=25°C |  |  | 0.60 | V | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (1N5819WS) |
| Maximum Forward Voltage at 3.0A DC | VF | IF=3.0A DC, TA=25°C |  |  | 0.90 | V | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (1N5819WS) |
| Maximum Average DC Reverse Current at TA=25°C | IR | At Rated Reverse Voltage (40V), TA=25°C |  |  | 0.5 | mA | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (1N5819WS) |
| Maximum Average DC Reverse Current at TA=100°C | IR | At Rated Reverse Voltage (40V), TA=100°C |  |  | 10 | mA | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (1N5819WS) |
| Typical Junction Capacitance | CJ | f=1MHz, VR=4.0VDC, TA=25°C |  | 110 |  | pF | p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS (Note 1) |

## 5. Schematic Design Rules

- **[MUST] Reverse Voltage Headroom for E-Paper Charge Pump** (p.1 MAXIMUM RATINGS AND ELECTRICAL CHARACTERISTICS): Keep peak reverse voltage across D3/D4/D5 below VRRM = 40 V (typical e-paper ±15 V to ±20 V gate boost rails have adequate margin, but verify peak switching ringing stays <40 V).
- **[WARNING] Conservative Power Dissipation Limit (250 mW)** (p.2 Power Derating Curve & p.1 Table): Design thermal budget conservatively to p.2 Power Derating Curve (PD <= 250 mW at 25°C, linear derating to 0 mW at 125°C, effective RθJA ~400 °C/W) rather than the p.1 table RθJA = 80 °C/W figure.

## 6. Reference Figures

### fig_01: SOD-323 Cathode/Anode Polarity & Package View (`pinout_diagram`)
![SOD-323 Cathode/Anode Polarity & Package View](../figures/fig_01_p01.png)
- **Summary**: 3D SOD-323 package illustration and schematic polarity diagram showing Cathode ('-', band end on left) and Anode ('+', unmarked end on right).
  - Cathode ('-') is identified by the band on the package body; Anode ('+') is the opposite unmarked terminal.
  - No numeric pin 1/2 numbering is assigned in the datasheet.


