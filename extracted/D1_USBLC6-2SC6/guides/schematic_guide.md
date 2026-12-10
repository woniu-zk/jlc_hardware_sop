# USBLC6-2SC6 — Schematic Design Guide

Designator: `D1` | LCSC: `C2687116`

> [!WARNING]
> - **Missing Source (`thermal_parameters`)**: Datasheet specifies TJ (-55 to 125°C) and Figure 3 Power Derating Curve (p.4), but does not publish RθJA/RθJC thermal resistance values.

## 1. Pinout & ERC Summary

- **Package**: `SOT-23-6 (SOT23-6)` | **Pin Count**: `6` | **Exposed Pad**: `False`
- **ERC Unused Pin Actions**:
  - `mark_nc_x`: 1(I/O1), 3(I/O2), 4(I/O2), 6(I/O1)
  - `see_note`: 5(VBUS)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Peak Pulse Power (8/20µs) | Ppk |  | 150 | W | TA=25°C, tp=8/20µs | p.2 §5 Absolute Maximum Ratings |
| Peak Pulse Current (8/20µs) | Ipp |  | 6 | A | TA=25°C, tp=8/20µs | p.2 §5 Absolute Maximum Ratings |
| ESD per IEC 61000-4-2 (Air) | VESD |  | ±30 | kV | TA=25°C, Air discharge | p.2 §5 Absolute Maximum Ratings |
| ESD per IEC 61000-4-2 (Contact) | VESD |  | ±30 | kV | TA=25°C, Contact discharge | p.2 §5 Absolute Maximum Ratings |
| Junction Temperature | TJ | -55 | 125 | °C |  | p.2 §5 Absolute Maximum Ratings |
| Storage Temperature Range | TSTG | -55 | 150 | °C |  | p.2 §5 Absolute Maximum Ratings |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VBUS (Pin 5) |  | 5 | 5 | VBR min 6 V (IBR=1 mA); VC max 15 V (IPP=6 A) |  | Connect Pin 5 to USB 5V VBUS rail and Pin 2 to GND; datasheet does not specify a dedicated external decoupling capacitor value. | p.3 §6 Electrical Characteristic (VRWM) |

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reverse stand-off voltage | VRWM | TA=25°C |  |  | 5 | V | p.3 §6 Electrical Characteristic |
| Reverse breakdown voltage | VBR | IBR=1mA, TA=25°C | 6 |  | 9 | V | p.3 §6 Electrical Characteristic |
| Reverse leakage current | IR | VR=5V, TA=25°C |  |  | 0.1 | µA | p.3 §6 Electrical Characteristic |
| Clamping voltage (tp=8/20µs, 1A) | VC | IPP=1A, tp=8/20µs, TA=25°C |  |  | 10 | V | p.3 §6 Electrical Characteristic |
| Clamping voltage (tp=8/20µs, 6A) | VC | IPP=6A, tp=8/20µs, TA=25°C |  |  | 15 | V | p.3 §6 Electrical Characteristic |
| Junction capacitance (I/O to GND) | CJ | 0Vdc, f=1MHz, Between I/O pins and GND |  | 0.8 | 1 | pF | p.3 §6 Electrical Characteristic |
| Junction capacitance (I/O to I/O) | CJ | 0Vdc, f=1MHz, I/O to I/O |  | 0.35 | 0.4 | pF | p.3 §6 Electrical Characteristic |
| IEC 61000-4-4 (EFT) immunity | EFT | 5/50ns |  |  | 40 | A | p.1 §1 Features |

## 5. Interfaces & Bus Configuration

### USB 2.0 Differential Data & VBUS Protection (p.1 §2 Applications & §4 Pinning information)
- **Signals**: `I/O1 (Pin 1 / Pin 6), I/O2 (Pin 3 / Pin 4), VBUS (Pin 5), GND (Pin 2)`
- **Logic Voltage**: 5V max stand-off (VRWM=5V)
- **Max Rate**: USB 2.0 (low junction capacitance: 0.8 pF typ I/O-GND, 0.35 pF typ I/O-I/O)


## 6. Strapping, Boot & Unused Pins

- **Unused Pin**: Pins 1 & 6 are internally tied (I/O1) and Pins 3 & 4 are internally tied (I/O2); for flow-through routing connect both opposing pins inline, or if using single-side connection mark the unused duplicate pin appropriately. (p.1 §4 Pinning information)

## 7. Schematic Design Rules

- **[MUST] Polarity & Power Rail Connection** (p.1 §4 Pinning information): Verify Pin 2 = GND and Pin 5 = VBUS (5V max stand-off); reversing Pin 2 and Pin 5 forward-biases the internal TVS zener diode and shorts VBUS to GND.
- **[MUST] Operating Voltage Limit** (p.3 §6 Electrical Characteristic): Do not exceed VRWM = 5 V on VBUS or I/O pins (VBR min = 6 V at 1 mA). Not suitable for >5 V USB PD VBUS lines without a higher-VRWM TVS.
- **[RECOMMENDED] Ambient Temperature Power Derating** (p.4 §7 Figure 3 Power Derating Curve): Rated pulse power (150 W at 25°C) derates linearly from 100% at TA=25°C to 20% at TA=125°C.

## 8. Reference Figures

### fig_01: SOT23-6 Pinning Information and Internal Equivalent Circuit (`pinout_diagram`)
![SOT23-6 Pinning Information and Internal Equivalent Circuit](../figures/fig_01_p01.png)
- **Summary**: Top-view SOT-23-6 pinout and internal steering-diode/TVS zener schematic showing Pin 1/6 (I/O1), Pin 2 (GND), Pin 3/4 (I/O2), and Pin 5 (VBUS) with Pin 1 dot at bottom-left.
  - Pin 1 and Pin 6 are internally connected together (I/O1); Pin 3 and Pin 4 are internally connected together (I/O2).
  - Internal TVS zener diode cathode connects to Pin 5 (VBUS) and anode connects to Pin 2 (GND), making the package strictly polarized.
  - Pin 1 index dot is located at bottom-left corner next to Pin 1.

### fig_03: SOT23-6 Top Marking Diagram (UL26) (`other`)
![SOT23-6 Top Marking Diagram (UL26)](../figures/fig_03_p06.png)
- **Summary**: Top-view package marking illustration confirming 'UL26' / 'UMW yww' (batch code) and Pin 1 dot position at bottom-left.
  - Top marking reads 'UL26' above 'UMW yww' (yww = Batch Code).
  - Pin 1 dot sits at the bottom-left corner, consistent with the p.1 top-view pinning diagram.


