# AZ27170001 — Schematic Design Guide

Designator: `Y1` | LCSC: `C409397` | Variant: `AZ27170001`

> [!WARNING]
> - **Missing Source (`shunt_capacitance_and_motional_parameters`)**: Shunt capacitance (C0), motional capacitance (C1), and motional inductance (L1) are not listed in the TXC approval specification.
> - **Missing Source (`max_drive_level`)**: Electrical Specifications table (p.4 Row 8) lists Drive Level Typ. = 100 µW only; Min. and Max. columns are '-'.
> - **Missing Source (`typical_application_circuit`)**: Passive quartz crystal datasheet includes only the internal pin connection diagram (p.5) and no host oscillator schematic.

## 1. Pinout & ERC Summary

- **Package**: `SMD-2520-4P (2.50 × 2.00 × 0.55 mm Max Seam-Sealed Ceramic)` | **Pin Count**: `4` | **Exposed Pad**: `False`
- **ERC Unused Pin Actions**:
  - `tie_to_gnd`: 2(GND), 4(GND)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Storage Temperature Range |  | -40 | 125 | °C |  | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 11 |
| Operating Temperature Range |  | -40 | 125 | °C |  | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 6 |

## 3. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Nominal Frequency | FL | Fundamental, AT-cut |  | 27.120000 |  | MHz | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 1 |
| Oscillation Mode |  | AT CUT (thickness shear mode) |  | Fundamental |  | - | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 2 |
| Load Capacitance | CL |  |  | 10 |  | pF | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 3 |
| Frequency Tolerance |  | at 25 °C ± 3 °C |  |  | ±30 | ppm | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 4 |
| Frequency Stability |  | Over Operating Temp. Range (Reference 25 °C) |  |  | ±50 | ppm | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 5 |
| Operating Temperature |  |  | -40 |  | 125 | °C | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 6 |
| Aging |  | 1st Year |  |  | ±3 | ppm | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 7 |
| Drive Level | DL |  |  | 100 |  | µW | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 8 |
| Effective Resistance (ESR) | Rr |  |  |  | 60 | Ω | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 9 |
| Insulation Resistance |  | at DC 100V | 500 |  |  | MΩ | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 10 |
| Storage Temperature Range |  |  | -40 |  | 125 | °C | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 11 |

## 4. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| External Load Capacitors (C_L1, C_L2) | Sized to match CL = 10 pF total load capacitance (C0G/NP0) | 0402/0603 C0G (NP0), ±5% or ±0.25 pF, 25 V–50 V | 1, 3, 2, 4 | Provide required 10 pF parallel load capacitance from XTAL1 (Pin 1) and XTAL2 (Pin 3) to GND (Pins 2, 4). | p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Row 3 (CL = 10 pF) |

## 5. Strapping, Boot & Unused Pins

- **Unused Pin**: Pins 2 and 4 are GND/lid shield pads and must be connected to PCB GND rather than left floating. (p.5 (Doc PAGE 3) Connection)

## 6. Schematic Design Rules

- **[MUST] 4-Pad Crystal Pin Assignment** (p.5 (Doc PAGE 3) Connection): Connect Pins 1 and 3 to the oscillator XTAL terminals and tie Pins 2 and 4 directly to GND. Never swap adjacent pins (1-2 or 3-4).
- **[MUST] Load Capacitance, ESR, and Drive Level Matching** (p.4 (Doc PAGE 2) ELECTRICAL SPECIFICATIONS Rows 3, 8, 9): Size external C0G/NP0 load capacitors for CL = 10 pF, verify host oscillator drive level stays around 100 µW typical (avoid overdriving the quartz blank), and confirm oscillator negative resistance margin exceeds ESR Rr ≤ 60 Ω.

## 7. Reference Figures

### fig_01: Pin Connection and Internal Circuit Diagram (`pinout_diagram`)
![Pin Connection and Internal Circuit Diagram](../figures/fig_01_p05.png)
- **Summary**: Top-view internal connection diagram showing diagonal quartz resonator terminals at Pins 1 and 3 and GND shield terminals at Pins 2 and 4.
  - Top View orientation: Pin 1 bottom-left, Pin 2 bottom-right (GND), Pin 3 top-right (chamfered pad), Pin 4 top-left (GND).
  - Quartz crystal element connects diagonally between Pin 1 and Pin 3; Pins 2 and 4 connect to GND.

### fig_04: Top Marking and Pin 1 Index Specification (`other`)
![Top Marking and Pin 1 Index Specification](../figures/fig_04_p05.png)
- **Summary**: Top-lid laser marking format showing TXC symbol, 3-digit frequency code (271 for 27.120000 MHz), Pin 1 Index square dot, production control, date, and lot codes.
  - Pin 1 Index is a solid square mark (■) at the bottom-left corner of the top lid.
  - 27.120000 MHz frequency code is marked as '271' following TXC symbol 'T'.


