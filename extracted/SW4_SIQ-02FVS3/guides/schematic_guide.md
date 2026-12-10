# SIQ-02FVS3 — Schematic Design Guide

Designator: `SW4` | LCSC: `C2925423` | Variant: `SIQ-02FVS3`

> [!WARNING]
> - **Missing Source (`operating_temperature_range`)**: Datasheet SPECIFICATIONS table (p.2) lists electrical rating, contact/insulation resistance, withstand voltage, operating force/torque, and life, but omits operating/storage temperature and reflow profile.

## 1. Pinout & ERC Summary

- **Package**: `SMT Reflow Side/Dial Rotary Encoder + Slide/Push Switch (11.1×10.3 mm frame, ø14.5 mm black dial knob, 4 mm height)` | **Pin Count**: `10` | **Exposed Pad**: `False`
- **ERC Unused Pin Actions**:
  - `mark_nc_x`: A(ENCODER_A), S(SLIDE_SW), B(ENCODER_B)
  - `see_note`: MT1(MOUNT_TOP_L), MT2(MOUNT_TOP_R), MT3(MOUNT_MID_L), MT4(MOUNT_MID_R), MT5(MOUNT_BOT_L), MT6(MOUNT_BOT_R)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Contact Voltage Rating | Vmax |  | 5 | V DC |  | p.2 SPECIFICATIONS |
| Contact Current Rating | Imax |  | 0.5 | mA | 5V DC | p.2 SPECIFICATIONS |
| Withstand Voltage | Vwithstand |  | 50 | V AC | 1 minute | p.2 SPECIFICATIONS |

## 3. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Electrical Rating | Rating | DC resistive load |  |  | 0.5 | mA | p.2 SPECIFICATIONS |
| Contact Resistance | Rc |  |  |  | 1 | Ω | p.2 SPECIFICATIONS |
| Insulation Resistance | Rins |  | 10 |  |  | MΩ | p.2 SPECIFICATIONS |
| Withstand Voltage | Vdwv | 1 minute | 50 |  |  | V AC | p.2 SPECIFICATIONS |
| Operating Force (Slide Switch) | Fop | Part Slide | 3 |  | 6 | N | p.2 SPECIFICATIONS |
| Rotational Torque (Rotary Encoder) | Trot | Part Rotary encoder |  |  | 5 | mN·m | p.2 SPECIFICATIONS |
| Operating Life (Slide & Rotary Encoder) | Life | Part Slide / Part Rotary encoder | 50,000 |  |  | cycles | p.2 SPECIFICATIONS |
| Detent Angle (15 Detents) | θdetent | 15 detents per revolution (360°/15) |  | 24 |  | ° | p.3 OUTPUT WAVE |

## 4. Interfaces & Bus Configuration

### 2-Bit Quadrature Rotary Encoder + SPST Slide Switch (p.3 CIRCUIT & OUTPUT WAVE)
- **Signals**: `A (ENCODER_A), B (ENCODER_B), S (SLIDE_SW), C (COM)`
- **Logic Voltage**: <=5V DC (<=0.5 mA contact current)
- **Pull-up / Termination**: External pull-up resistors required on A, B, and S (with C tied to GND); choose >=10 kΩ at 3.3 V / 5 V to stay safely within the 0.5 mA contact current limit.
- **Timing**: 15 detents (24° ±3° per detent); both Terminal-A and Terminal-B rest OFF at each detent position (delivery position).
- **Timing**: During CW rotation from a detent, Terminal-A transitions ON before Terminal-B (one full A/B pulse cycle per detent).


## 5. Schematic Design Rules

- **[MUST] Contact Current Limit (0.5 mA Max)** (p.2 SPECIFICATIONS): Keep switching current through A, B, and S contacts strictly <=0.5 mA at <=5 V DC (e.g., use >=10 kΩ pull-ups at 3.3 V or >=15 kΩ at 5 V, and avoid large bare shunt capacitors directly across contacts without series current-limiting resistance).
- **[MUST] Shared Common Terminal & Pin Ordering** (p.3 SIQ-02FVS3 CIRCUIT): Verify terminal order left-to-right in Top View is A (Encoder A), S (Slide SW), C (COM), B (Encoder B); do not confuse with standard 3-pin encoders where COM is on the outside.

## 6. Reference Figures

### fig_03: SIQ Series Rotary Encoder Quadrature Output Waveform (15 Detents) (`timing_diagram`)
![SIQ Series Rotary Encoder Quadrature Output Waveform (15 Detents)](../figures/fig_03_p03.png)
- **Summary**: Quadrature ON/OFF switching waveform for Terminal-A and Terminal-B across 15 detents (24°±3° per detent) for CW and CCW rotation.
  - 15 detents per revolution (24°±3° spacing); both Terminal-A and Terminal-B are OFF at the detent/delivery position.
  - In CW rotation, Terminal-A transitions ON before Terminal-B; in CCW rotation, Terminal-B transitions ON before Terminal-A.


