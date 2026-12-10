# SS34 — Schematic Design Guide

Designator: `D2` | LCSC: `C8678` | Variant: `SS34`

## 1. Pinout & ERC Summary

- **Package**: `DO-214AC / SMA` | **Pin Count**: `2` | **Exposed Pad**: `False`

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Maximum repetitive peak reverse voltage | VRRM |  | 40 | V |  | p.1 Maximum Ratings And Electrical Characteristics (SS34) |
| Maximum RMS voltage | VRMS |  | 28 | V |  | p.1 Maximum Ratings And Electrical Characteristics (SS34) |
| Maximum DC blocking voltage | VDC |  | 40 | V |  | p.1 Maximum Ratings And Electrical Characteristics (SS34) |
| Maximum average forward rectified current | I(AV) |  | 3.0 | A | At TL (see Fig.1; derate by 20% for capacitive load) | p.1 Maximum Ratings And Electrical Characteristics (SS34) |
| Peak forward surge current (8.3ms single half sine-wave) | IFSM |  | 80 | A | 8.3ms single half sine-wave superimposed on rated load (JEDEC Method) | p.1 Maximum Ratings And Electrical Characteristics (SS34) |
| Operating junction temperature range | TJ | -55 | +125 | °C |  | p.1 Maximum Ratings And Electrical Characteristics (SS34) |
| Storage temperature range | TSTG | -55 | +150 | °C |  | p.1 Maximum Ratings And Electrical Characteristics (SS34) |

## 3. Thermal Parameters

| Parameter | Symbol | Min | Typ | Max | Unit | Notes | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Typical thermal resistance (Junction to Ambient) | RθJA |  | 70 |  | °C/W |  | p.1 Maximum Ratings And Electrical Characteristics (Note 2) |

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Maximum instantaneous forward voltage | VF | IF=3.0A, TA=25°C |  |  | 0.55 | V | p.1 Maximum Ratings And Electrical Characteristics (SS34) |
| Maximum DC reverse current at TA=25°C | IR | At rated DC blocking voltage (40V), TA=25°C |  |  | 0.5 | mA | p.1 Maximum Ratings And Electrical Characteristics (SS34) |
| Maximum DC reverse current at TA=125°C | IR | At rated DC blocking voltage (40V), TA=125°C |  |  | 5 | mA | p.1 Maximum Ratings And Electrical Characteristics (SS34) |
| Typical junction capacitance | CJ | f=1MHz, VR=4.0V DC, TA=25°C |  | 250 |  | pF | p.1 Maximum Ratings And Electrical Characteristics (SS34, Note 1) |

## 5. Schematic Design Rules

- **[MUST] Capacitive Load Current Derating (20%)** (p.1 Maximum Ratings And Electrical Characteristics): For capacitive loads (such as USB VBUS bulk decoupling capacitors), derate maximum average forward current I(AV)=3.0 A by 20% (to 2.4 A max).
- **[RECOMMENDED] Forward Voltage Drop & Reverse Leakage Awareness** (p.1 Maximum Ratings And Electrical Characteristics): Account for VF <= 0.55 V at 3.0 A (lower at typical USB 0.5–1 A currents, see Fig.3) and Schottky reverse leakage IR up to 0.5 mA at 25°C / 5 mA at 125°C when used for USB power anti-backflow protection.

