# SPU0410LR5H-QB — Schematic Design Guide

Designator: `MK1, MK2` | LCSC: `C2918083` | Variant: `SPU0410LR5H-QB-7`

> [!WARNING]
> - **[bom_vs_datasheet] Acoustic port orientation (Top-Port vs Bottom-Port)**: BOM / role_hint: '模拟 MEMS 麦克风 (顶进音, ×2)' (claims Top-Port) vs Knowles SPU0410LR5H-QB Datasheet Rev H (p.1 description 'bottom port silicon microphone', p.1 product photo, p.5 §4 Bottom View 'AP', p.6 §5 PCB Land Pattern 'AP') → Follow manufacturer datasheet: SPU0410LR5H-QB is a BOTTOM-PORT MEMS microphone. PCB MUST include an acoustic port through-hole concentric with Pin 6 (inside Ø0.610 mm ID ring) and enclosure sound entry must route to the PCB bottom side — or replace the BOM part with a genuine top-port MEMS mic if top-side sound entry is required.

## 1. Pinout & ERC Summary

- **Package**: `LGA-6 Bottom-Port MEMS Microphone (3.76 × 3.00 × 1.10 mm)` | **Pin Count**: `6` | **Exposed Pad**: `False`
- **ERC Unused Pin Actions**:
  - `tie_to_gnd`: 2(GROUND), 3(GROUND), 5(GROUND), 6(GROUND)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| VDD to Ground | VDD | -0.5 | +5.0 | V | Stresses exceeding ratings may cause permanent damage | p.2 §1 Absolute Maximum Ratings |
| OUT to Ground | VOUT | -0.3 | VDD + 0.3 | V |  | p.2 §1 Absolute Maximum Ratings |
| Input Current to Any Pin | IIN |  | ±5 | mA |  | p.2 §1 Absolute Maximum Ratings |
| Temperature Range | T | -40 | +100 | °C | Storage/operating reliability tests on p.10 verify -40 °C to +105 °C storage/bias | p.2 §1 Absolute Maximum Ratings |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VDD | 1.5 V | 1.8 V | 3.6 V | -0.5 V to +5.0 V | 160 µA | Place 0.1 µF decoupling capacitor from VDD (Pin 4) to GND close to microphone; capacitors near the microphone should NOT contain Class 2 dielectrics (use Class 1 C0G/NP0) to avoid microphonic noise (p.4). | p.2 §2 Acoustic & Electrical Specifications; p.4 Interface Circuit |

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Supply Voltage | VDD | 100% tested | 1.5 |  | 3.6 | V | p.2 §2 Acoustic & Electrical Specifications |
| Supply Current | IDD | No load; Typ @ VDD = 1.8 V, Max @ VDD = 3.6 V; 100% tested |  | 120 | 160 | µA | p.2 §2 Acoustic & Electrical Specifications |
| Sensitivity | S | 94 dB SPL @ 1 kHz; 100% tested | -41 | -38 | -35 | dBV/Pa | p.2 §2 Acoustic & Electrical Specifications |
| Signal to Noise Ratio | SNR | 94 dB SPL @ 1 kHz, A-weighted |  | 63 |  | dB(A) | p.2 §2 Acoustic & Electrical Specifications |
| Total Harmonic Distortion | THD | 94 dB SPL @ 1 kHz, S = Typ, Rload > 3 kΩ |  | 0.15 | 0.2 | % | p.2 §2 Acoustic & Electrical Specifications |
| Acoustic Overload Point | AOP | 10% THD @ 1 kHz, S = Typ, VDD = 3.6 V, Rload > 3 kΩ | 116 | 118 |  | dB SPL | p.2 §2 Acoustic & Electrical Specifications |
| DC Output |  | VDD = 1.5 V |  | 0.73 |  | V | p.2 §2 Acoustic & Electrical Specifications |
| Output Impedance | ZOUT | @ 1 kHz |  |  | 400 | Ω | p.2 §2 Acoustic & Electrical Specifications |
| ESD Tolerance (HBM, I/O Pins) | ESD-HBM | 3 discharges direct contact to I/O pins (MIL 883E, Method 3015.7) |  |  | ±2 | kV | p.10 §11 Reliability Specifications |
| ESD Tolerance (Contact to Lid/GND) | ESD-LID/GND | 3 discharges direct contact to lid while unit is grounded (IEC 61000-4-2) |  |  | ±8 | kV | p.10 §11 Reliability Specifications |
| ESD Tolerance (MM, I/O Pins) | ESD-MM | 3 discharges direct contact to I/O pins (ESD STM5.2) |  |  | ±200 | V | p.10 §11 Reliability Specifications |

## 5. Design Formulas

- **External Inverting Amplifier Gain** (p.4 Interface Circuit): `External Gain = -RF / RS`
  - Constraints: RF = feedback resistor; RS = input series resistor after AC-coupling capacitor; op-amp non-inverting input biased at VREF. Keep total AC load impedance Rload > 3 kΩ per p.2 §2 THD and AOP test conditions.
  - Example: e.g., RS = 10 kΩ (> 3 kΩ), RF = 100 kΩ yields External Gain = -10 (20 dB).

## 6. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| VDD Decoupling Capacitor | 0.1 µF (printed as .1µf) | Non-Class 2 dielectric (e.g., C0G/NP0) rated ≥ 6.3 V | VDD, GROUND | Local power-supply bypass for VDD (Pin 4) to ground. | p.4 Interface Circuit |
| Output AC-Coupling (DC-Blocking) Capacitor | Application-dependent (blocks ~0.73 V DC bias) | Non-Class 2 dielectric (e.g., C0G/NP0 or film) if placed near microphone | OUTPUT | Blocks DC output voltage (typ 0.73 V @ VDD = 1.5 V) before downstream preamp or audio codec ADC input. | p.4 Interface Circuit |
| External Amplifier Gain Resistors (RS, RF) | User-selected (RS / Rload > 3 kΩ) | Precision low-noise thin-film resistors (0402/0603) | OUTPUT | Sets optional external op-amp inverting stage gain (-RF/RS) when interfacing to an ADC without sufficient internal PGA gain. | p.4 Interface Circuit; p.2 §2 |

## 7. Interfaces & Bus Configuration

### Single-Ended Analog Audio Output (p.2 §2 Acoustic & Electrical Specifications; p.3 §3 Frequency Response; p.4 Interface Circuit)
- **Signals**: `OUTPUT, GROUND`
- **Logic Voltage**: DC output typ 0.73 V (@ VDD = 1.5 V); Sensitivity -38 dBV/Pa typ @ 94 dB SPL, 1 kHz
- **Max Rate**: Flat audio response 100 Hz – 10 kHz; ultrasonic response characterized 10 kHz – 80 kHz (p.3)
- **Address / ID**: Analog output (no digital address)
- **Pull-up / Termination**: Series AC-coupling capacitor required; load impedance Rload > 3 kΩ (ZOUT ≤ 400 Ω @ 1 kHz)
- **Timing**: Positive acoustic polarity: increasing sound pressure causes increasing output voltage (p.2).


## 8. Strapping, Boot & Unused Pins

- **Unused Pin**: All four Ground pins (Pins 2, 3, 5, 6) MUST be connected to ground; none may be left unconnected. (p.4 Interface Circuit Note)

## 9. Schematic Design Rules

- **[MUST] Ground Pin Connections** (p.4 Interface Circuit Note): Connect all four Ground pins (Pins 2, 3, 5, and Pin 6 acoustic-port ring) directly to clean analog/system ground.
- **[MUST] Capacitor Dielectric Restriction** (p.4 Interface Circuit Note): Do NOT use Class 2 dielectric capacitors (such as X5R/X7R/Y5V) near the microphone; use Class 1 (C0G/NP0) for the 0.1 µF VDD bypass and nearby AC-coupling capacitors to prevent microphonic noise.
- **[MUST] Supply & Load Impedance Limits** (p.2 §2 Acoustic & Electrical Specifications): Power VDD within 1.5 V to 3.6 V (clean low-noise rail; abs max 5.0 V) and maintain downstream AC load impedance Rload > 3 kΩ on OUTPUT to meet THD (≤ 0.2%) and AOP (≥ 116 dB SPL) specs.
- **[RECOMMENDED] AC Coupling on Analog Output** (p.2 §2 Acoustic & Electrical Specifications; p.4 Interface Circuit): Insert a DC-blocking capacitor in series with OUTPUT (DC bias typ 0.73 V @ VDD = 1.5 V) before connecting to an external amplifier or audio codec (e.g., ES8311) analog mic input.
- **[WARNING] Bottom-Port BOM Discrepancy** (p.1 Product Overview; p.5 §4 Mechanical Specifications): BOM role_hint claims '顶进音' (Top-Port), whereas SPU0410LR5H-QB is strictly a BOTTOM-PORT microphone (p.1, p.5, p.6). Confirm mechanical enclosure orientation before finalizing schematic/BOM.

## 10. Reference Figures

### fig_01: Interface Circuit (`typical_application`)
![Interface Circuit](../figures/fig_01_p04.png)
- **Summary**: Recommended analog microphone interface circuit showing 0.1 µF VDD bypass capacitor, all four GROUND pins tied to ground, series AC-coupling capacitor on OUTPUT, and optional inverting op-amp gain stage (-RF/RS).
  - All 4 GROUND pins (Pins 2, 3, 5, 6) are shown tied to ground; explicit note requires all Ground pins to be connected.
  - VDD bypass capacitor is 0.1 µF ('.1µf') to ground.
  - Explicit note forbids Class 2 dielectrics (e.g., X5R/X7R/Y5V) in capacitors placed near the microphone.
  - External Gain = -RF / RS (set by user) with non-inverting reference VREF and series DC-blocking cap on OUTPUT.

### fig_05: Package Marking and Pin 1 Orientation (`pinout_diagram`)
![Package Marking and Pin 1 Orientation](../figures/fig_05_p07.png)
- **Summary**: Top-lid marking format (Alpha character A + unique JIN traceability number) and Pin 1 dot location inside EIA-481 carrier tape pocket.
  - Pin 1 is marked by a dot on the top metal lid corner next to the laser marking.
  - Alpha Character A: 'S' = SiSonic™ Production, 'E' = Engineering Samples, 'P' = Prototype Samples.
  - 'JIN NUMBER' is the unique Job Identification Number for traceability.


