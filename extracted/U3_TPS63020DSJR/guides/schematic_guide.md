# TPS63020DSJR — Schematic Design Guide

Designator: `U3` | LCSC: `C15483` | Variant: `TPS63020DSJR`

> [!WARNING]
> - **[datasheet_internal] Maximum recommended output voltage (VOUT) text error on p.18 vs p.2-p.3 tables**: p.18 Setting the Output Voltage: text states 'The maximum recommended value for the output voltage is 8V.' vs p.2 Absolute Maximum Ratings (VOUT max = 7 V) and p.3 Electrical Characteristics (TPS63020 VOUT range = 1.2 V to 5.5 V; Output OVP = 5.5 V to 7 V) → Follow p.2-p.3 authoritative tables: maximum recommended operating VOUT is 5.5 V (OVP triggers between 5.5 V and 7 V; absolute maximum rating is 7 V). Treat '8V' on p.18 as a datasheet typographical error.

## 1. Pinout & ERC Summary

- **Package**: `VSON-14 (DSJ, 3.0 x 4.0 mm, 0.50 mm pitch, 14-Pin QFN PowerPAD)` | **Pin Count**: `15` | **Exposed Pad**: `True`
- **ERC Unused Pin Actions**:
  - `mark_nc_x`: 14(PG)
  - `see_note`: 1(VINA), 12(EN), 13(PS/SYNC)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Voltage range on VIN, VINA, L1, L2, VOUT, PS/SYNC, EN, FB, PG | V_MAX | -0.3 | 7 | V | With respect to network ground terminal | p.2 Absolute Maximum Ratings |
| Operating junction temperature range | TJ | -40 | 150 | °C | Absolute maximum stress rating | p.2 Absolute Maximum Ratings |
| Storage temperature range | Tstg | -65 | 150 | °C |  | p.2 Absolute Maximum Ratings |
| ESD rating - Human Body Model (HBM) | ESD_HBM |  | 3 | kV | JESD22 JEDEC standard | p.2 Absolute Maximum Ratings |
| ESD rating - Machine Model (MM) | ESD_MM |  | 200 | V | JESD22 JEDEC standard | p.2 Absolute Maximum Ratings |
| ESD rating - Charge Device Model (CDM) | ESD_CDM |  | 1.5 | kV | JESD22 JEDEC standard | p.2 Absolute Maximum Ratings |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VIN / VINA (Input Supply) | 1.8 V | 3.6 V | 5.5 V | 7 V | 4000 mA | At least 10 µF ceramic input capacitor (typically 2 x 10 µF 6.3 V X5R) close to VIN and PGND; plus 0.1 µF (max 0.22 µF) ceramic bypass capacitor from VINA to GND. | p.3 Recommended Operating Conditions & Electrical Characteristics |
| VOUT (Adjustable Buck-Boost Output) | 1.2 V | 3.3 V | 5.5 V | 7 V | 3500 mA | Typical 30 µF effective ceramic output capacitance close to VOUT and PGND (TI reference uses 3 x 22 µF 6.3 V X5R for 1.5 A or 4 x 22 µF 6.3 V X5R for 2 A to account for DC bias derating). | p.3 Electrical Characteristics (DC/DC Stage) |

**Power Sequence:**
- Enable & Softstart: When EN goes HIGH (>= 1.2 V) and VINA exceeds startup threshold (1.8 V typ, 2.0 V max), converter starts with average current limit ramping from an initial 400 mA as VOUT rises. At VOUT ≈ 1.2 V, current limit reaches nominal 4 A. No fixed softstart timer is used; if VOUT fails to rise above 1.2 V (output short), current limit stays low (~400 mA). (p.15 Device Enable; p.16 Softstart and Short Circuit Protection)
- Shutdown & True Load Disconnect: Pulling EN LOW (<= 0.4 V) stops switching, turns off internal control circuitry (IS <= 1 µA), and disconnects the load from VIN via the 4-switch topology so VOUT can drop to 0 V even when VIN > VOUT. (p.15 Device Enable)
- UVLO & OTP Auto-Recovery: If VINA falls below UVLO (1.5 V typ decreasing, 200 mV hysteresis) or junction exceeds OTP (140°C typ, 20°C hysteresis), converter enters shutdown and automatically restarts once VINA or temperature recovers. (p.16 Undervoltage Lockout & Overtemperature Protection)

## 4. Thermal Parameters

| Parameter | Symbol | Min | Typ | Max | Unit | Notes | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Junction-to-ambient thermal resistance | θJA |  | 41.8 |  | °C/W |  | p.2 Thermal Information (DSJ 14 Pins) |
| Junction-to-case(top) thermal resistance | θJC(TOP) |  | 47 |  | °C/W |  | p.2 Thermal Information (DSJ 14 Pins) |
| Junction-to-board thermal resistance | θJB |  | 17 |  | °C/W |  | p.2 Thermal Information (DSJ 14 Pins) |
| Junction-to-top characterization parameter | ψJT |  | 0.9 |  | °C/W |  | p.2 Thermal Information (DSJ 14 Pins) |
| Junction-to-board characterization parameter | ψJB |  | 16.8 |  | °C/W |  | p.2 Thermal Information (DSJ 14 Pins) |
| Junction-to-case(bottom) thermal resistance | θJC(BOTTOM) |  | 3.6 |  | °C/W | Low thermal impedance via PowerPAD | p.2 Thermal Information (DSJ 14 Pins) |

## 5. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Operating free air temperature range | TA | Recommended operating | -40 |  | 85 | °C | p.3 Recommended Operating Conditions |
| Operating junction temperature range | TJ | Recommended operating | -40 |  | 125 | °C | p.3 Recommended Operating Conditions |
| Input voltage range | VIN |  | 1.8 |  | 5.5 | V | p.3 Electrical Characteristics |
| Minimum input voltage for startup (0°C to 85°C) | VIN_START | 0°C <= TA <= 85°C | 1.5 | 1.8 | 1.9 | V | p.3 Electrical Characteristics |
| Minimum input voltage for startup (full TA range) | VIN_START | -40°C <= TA <= 85°C | 1.5 | 1.8 | 2.0 | V | p.3 Electrical Characteristics |
| TPS63020 output voltage range | VOUT | Adjustable via external FB divider | 1.2 |  | 5.5 | V | p.3 Electrical Characteristics |
| Duty cycle in step down conversion | D_MIN | Buck mode minimum | 20 |  |  | % | p.3 Electrical Characteristics |
| TPS63020 feedback voltage (PWM mode) | VFB | PS/SYNC = VIN | 495 | 500 | 505 | mV | p.3 Electrical Characteristics |
| TPS63020 feedback voltage regulation (Power Save Mode) | VFB | PS/SYNC = GND, referenced to 500 mV | 0.6 |  | 5 | % | p.3 Electrical Characteristics |
| Maximum line regulation |  |  |  | 0.5 |  | % | p.3 Electrical Characteristics |
| Maximum load regulation |  |  |  | 0.5 |  | % | p.3 Electrical Characteristics |
| Oscillator frequency | f |  | 2200 | 2400 | 2600 | kHz | p.3 Electrical Characteristics |
| Frequency range for synchronization | f_SYNC | Clock applied to PS/SYNC | 2200 | 2400 | 2600 | kHz | p.3 Electrical Characteristics |
| Average switch current limit | ISW | VIN = VINA = 3.6 V, TA = 25°C | 3500 | 4000 | 4500 | mA | p.3 Electrical Characteristics |
| High side switch on resistance | RDS(on)_HS | VIN = VINA = 3.6 V |  | 50 |  | mΩ | p.3 Electrical Characteristics |
| Low side switch on resistance | RDS(on)_LS | VIN = VINA = 3.6 V |  | 50 |  | mΩ | p.3 Electrical Characteristics |
| Quiescent current (VIN and VINA) | Iq | IO = 0 mA, VEN = VIN = VINA = 3.6 V, VOUT = 3.3 V |  | 25 | 50 | µA | p.3 Electrical Characteristics |
| Quiescent current (VOUT) | Iq | IO = 0 mA, VEN = VIN = VINA = 3.6 V, VOUT = 3.3 V |  | 5 | 10 | µA | p.3 Electrical Characteristics |
| Shutdown current | IS | VEN = 0 V, VIN = VINA = 3.6 V |  | 0.1 | 1 | µA | p.3 Electrical Characteristics |
| Under voltage lockout threshold | UVLO | VINA voltage decreasing | 1.4 | 1.5 | 1.6 | V | p.3 Electrical Characteristics (Control Stage) |
| Under voltage lockout hysteresis | UVLO_HYS |  |  | 200 |  | mV | p.3 Electrical Characteristics (Control Stage) |
| EN, PS/SYNC input low voltage | VIL |  |  |  | 0.4 | V | p.3 Electrical Characteristics (Control Stage) |
| EN, PS/SYNC input high voltage | VIH |  | 1.2 |  |  | V | p.3 Electrical Characteristics (Control Stage) |
| EN, PS/SYNC input current | I_IN | Clamped to GND or VINA |  | 0.01 | 0.1 | µA | p.3 Electrical Characteristics (Control Stage) |
| PG output low voltage | V_PGL | VOUT = 3.3 V, IPGL = 10 µA |  | 0.04 | 0.4 | V | p.3 Electrical Characteristics (Control Stage) |
| PG output leakage current | I_PGLK |  |  | 0.01 | 0.1 | µA | p.3 Electrical Characteristics (Control Stage) |
| Output overvoltage protection threshold | V_OVP |  | 5.5 |  | 7 | V | p.3 Electrical Characteristics (Control Stage) |
| Overtemperature protection threshold | OTP |  |  | 140 |  | °C | p.3 Electrical Characteristics (Control Stage) |
| Overtemperature hysteresis | OTP_HYS |  |  | 20 |  | °C | p.3 Electrical Characteristics (Control Stage) |

## 6. Design Formulas

- **Output Voltage Feedback Divider (TPS63020 Adjustable)** (p.18 Setting the Output Voltage, Equation (4)): `R1 = R2 × ((VOUT / VFB) - 1)`
  - Constraints: VFB = 500 mV (0.5 V) typ; FB input bias current = 0.01 µA typ; keep R2 < 500 kΩ (recommended around 200 kΩ, or 53 kΩ–180 kΩ in 3.3 V reference circuits) so divider current >= 1 µA. Recommended VOUT range: 1.2 V to 5.5 V.
  - Example: For VOUT = 3.3 V: with R2 = 180 kΩ, R1 = 180 kΩ × (3.3 / 0.5 - 1) = 1.008 MΩ -> use standard 1 MΩ (gives 3.28 V) or for 2 A circuit (Fig. 24): R2 = 53 kΩ, R1 = 300 kΩ (gives 3.33 V) with parallel feedforward 68 kΩ + 4.7 pF.
- **Boost Mode Duty Cycle & Peak Inductor Current** (p.17 Inductor Selection, Equations (1) & (2)): `D = (VOUT - VIN) / VOUT; IPEAK = IOUT / (η × (1 - D)) + (VIN × D) / (2 × f × L)`
  - Constraints: f = 2.4 MHz typ; L >= 1.0 µH minimum (1.0 µH or 1.5 µH recommended for 1.5 A–2 A; 2.2 µH allowed for lower load current); η = estimated efficiency (from curves or 0.80 conservative). Evaluate at worst-case boost VIN; select inductor saturation current > IPEAK plus transient margin.
  - Example: At VIN = 2.5 V, VOUT = 3.3 V, IOUT = 2 A, L = 1.0 µH, η = 0.85: D = 0.242, IPEAK ≈ 3.11 A + 0.126 A ≈ 3.24 A (use inductor rated >= 4 A Isat).
- **Boost Right Half-Plane Zero (RHPZ) Frequency** (p.17 Inductor Selection, Equation (3)): `f_RHPZ = ((1 - D)^2 × VOUT) / (2 × π × IOUT × L)`
  - Constraints: Choose inductor value L such that f_RHPZ > 400 kHz to preserve feedback loop phase margin in boost mode.
  - Example: At VIN = 2.5 V, VOUT = 3.3 V, IOUT = 2 A, L = 1.0 µH: D = 0.242, f_RHPZ ≈ 151 kHz at 2 A / 2.5 V (confirms keeping L = 1.0 µH rather than larger inductance for 2 A boost loads).

## 7. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| L1 (Main Power Inductor) | 1.0 µH (for 2 A load, Fig. 24) or 1.5 µH (for 1.5 A load, Fig. 25 / Table 1); min 1.0 µH (2.2 µH optional for light loads) | 4 mm x 4 mm x 2 mm low-DCR shielded inductor, Isat >= 4 A (e.g., Coilcraft XFL4020-102ME / XFL4020-152ML or Toko FDV0530S) | L1, L2 | Single energy-transfer inductor for 2.4 MHz buck-boost stage | p.12 Table 1; p.17 Inductor Selection; p.18 Table 2; p.20 Fig. 24-25 |
| C1 (Input Decoupling Capacitors) | 2 x 10 µF (minimum 10 µF recommended) | 0603, 6.3 V (or 10 V for lower DC bias loss), X5R ceramic (e.g., Murata GRM188R60J106ME84D) | VIN, PGND | Input switching current bypass, transient stability, and EMI reduction | p.12 Table 1; p.18 Input Capacitor; p.20 Fig. 24-25 |
| C2 (Output Filter Capacitors) | 4 x 22 µF (for 2 A load, Fig. 24) or 3 x 22 µF (for 1.5 A load, Fig. 25); >= 30 µF effective recommended | 0603, 6.3 V (or 10 V for lower DC bias loss), X5R ceramic (e.g., Murata GRM188R60J226MEAOL) | VOUT, PGND | Output ripple filtering and load-transient hold-up | p.12 Table 1; p.18 Output Capacitor; p.20 Fig. 24-25 |
| C3 (VINA Control Stage Bypass Capacitor) | 0.1 µF (MUST NOT exceed 0.22 µF) | 0402/0603, >= 6.3 V, X5R or X7R ceramic | VINA, GND | Low-noise supply decoupling for internal control circuits on VINA | p.12 Table 1; p.18 Bypass Capacitor; p.20 Fig. 24-25 |
| R1 / R2 (Feedback Voltage Divider for TPS63020) | 3.3 V @ 1.5 A (Fig. 25): R1 = 1 MΩ, R2 = 180 kΩ; 3.3 V @ 2 A (Fig. 24): R1 = 300 kΩ, R2 = 53 kΩ | 0402/0603, 1% precision metal/thick-film resistors | VOUT, FB, GND | Sets adjustable output voltage VOUT = 0.5 V × (1 + R1 / R2) | p.18 Setting the Output Voltage; p.20 Fig. 24-25 |
| C4 + R_FF (Optional Feedforward RC Network for 2 A Load Transient) | C4 = 4.7 pF in series with R_FF = 68 kΩ (labeled second 'R1' in TI Fig. 24) | 0402/0603, C0G/NP0 capacitor + 1% resistor | VOUT, FB | Improves heavy-load transient response in 2 A applications (Fig. 24) | p.20 Figure 24 (2A Load Current) |
| R3 (Power Good Pull-Up Resistor) | 1 MΩ (or 100 kΩ–1 MΩ to host logic supply / VOUT) | 0402/0603 resistor (keep sink current low; VOL <= 0.4 V specified at IPGL = 10 µA) | PG, VOUT | Pull-up for open-drain PG status output | p.12 Table 1; p.16 Power Good; p.20 Fig. 24-25 |

## 8. Interfaces & Bus Configuration

### External Clock Synchronization (PS/SYNC) (p.14 p.3 Electrical Characteristics; p.14 Power Save Mode and Synchronization)
- **Signals**: `PS/SYNC`
- **Logic Voltage**: VIH >= 1.2 V, VIL <= 0.4 V (abs max 7 V)
- **Max Rate**: 2200 kHz to 2600 kHz (2400 kHz typ)
- **Address / ID**: LOW = Power Save Mode; HIGH = Forced PWM (2.4 MHz internal); Clock = PLL Sync
- **Pull-up / Termination**: Must not be left floating; drive directly or tie to VINA/GND
- **Timing**: PLL tolerates missing clock pulses without converter malfunction (p.14).

### Power Good Status Output (PG) (p.16 p.3 Electrical Characteristics; p.16 Power Good)
- **Signals**: `PG`
- **Logic Voltage**: Open-drain up to 5.5 V operating (7 V abs max); VOL = 0.04 V typ / 0.4 V max at IPGL = 10 µA
- **Address / ID**: HIGH (Hi-Z) = output regulated; LOW = current-loop limited / output breakdown warning
- **Pull-up / Termination**: External pull-up resistor required (1 MΩ typical in TI schematics)


## 9. Strapping, Boot & Unused Pins

- **Strapping/Boot**: PS/SYNC (Pin 13): Tie HIGH (to VINA/VIN) for forced fixed-frequency 2.4 MHz PWM (+/-1% VFB accuracy, lowest ripple); tie LOW (to GND) for Power Save Mode (PFM below ~100 mA inductor current; light-load VOUT rises ~3% typ via dynamic voltage positioning, +0.6% to +5% spec). Must not float. (p.14 p.4 Pin Functions; p.14 Power Save Mode and Synchronization; p.15 Dynamic Voltage Positioning)
- **Strapping/Boot**: EN (Pin 12): Tie HIGH (to VINA/VIN, VIH >= 1.2 V) to enable or LOW (GND, VIL <= 0.4 V) for shutdown with load disconnect. Must not float. (p.15 p.4 Pin Functions; p.15 Device Enable)
- **Unused Pin**: PG (Pin 14, Open-Drain Output): May be left unconnected (place EasyEDA 'X' No-Connect marker) if Power Good monitoring is not required. (p.4 Pin Functions)
- **Unused Pin**: EN (Pin 12) and PS/SYNC (Pin 13): NEVER leave open/floating; always tie to defined HIGH (VINA/VIN) or LOW (GND) logic level. (p.4 Pin Functions)

## 10. Schematic Design Rules

- **[MUST] Output Current Capability vs Input Voltage at 3.3 V** (p.1 Features; p.6 Figure 2): At VOUT = 3.3 V, TPS63020 delivers up to 3 A in step-down mode (VIN = 3.6 V to 5.5 V) and >2 A in boost mode (VIN > 2.5 V). Below VIN = 2.3 V, dynamic current limit reduces available output current (drops to ~0.6 A at VIN = 1.8 V per p.6 Fig. 2).
- **[MUST] Separate Control GND (Pin 2) and Power PGND (EP) Star Connection** (p.13 Detailed Description; p.19 Layout Considerations): Return C3 (VINA bypass) and R2 (FB lower divider) to control GND (Pin 2), and return C1/C2 power capacitors to PGND (PowerPAD). Join GND and PGND at a single star-ground point right next to Pin 2.
- **[MUST] VINA Bypass Capacitor Upper Limit** (p.18 Bypass Capacitor): Decouple VINA (Pin 1) to GND (Pin 2) with a 0.1 µF ceramic capacitor; do NOT exceed 0.22 µF.
- **[MUST] Minimum Inductance Limit for Internal Loop Compensation** (p.17 Design Procedure): Because TPS63020 uses internal loop compensation, keep L1 >= 1.0 µH minimum to prevent subharmonic oscillation (use 1.0 µH for 2 A or 1.5 µH for 1.5 A).
- **[RECOMMENDED] MLCC DC Bias Derating on Input/Output Capacitors** (p.18 Output Capacitor): Small SMD ceramic capacitors (0603 6.3 V X5R) can lose >50% of rated capacitance at 3.3 V–5 V DC bias. Use 2 x 10 µF on VIN and 3–4 x 22 µF on VOUT (or higher voltage rating 10 V / 0805) to maintain >=10 µF input and >=30 µF effective output capacitance.
- **[WARNING] Duplicate R1 Label in TI Figure 24 (2 A Circuit)** (p.20 Figure 24): TI Figure 24 labels both the 300 kΩ upper FB resistor and the 68 kΩ feedforward series resistor (in series with C4 = 4.7 pF) as 'R1'. Assign distinct designators (e.g., R1 = 300 kΩ, R_FF = 68 kΩ) in your EasyEDA schematic.
- **[WARNING] Do Not Exceed 5.5 V Output Voltage (p.18 '8V' Typo)** (p.18 Setting the Output Voltage vs p.2-p.3): Despite a typographical error on p.18 mentioning '8V', maximum recommended VOUT is 5.5 V (internal OVP clamps at 5.5 V–7 V; absolute maximum is 7 V).

## 11. Reference Figures

### fig_01: DSJ-14 (VSON-14) Pin Assignments (Top View) (`pinout_diagram`)
![DSJ-14 (VSON-14) Pin Assignments (Top View)](../figures/fig_01_p04.png)
- **Summary**: Top-view pinout of the 14-pin DSJ PowerPAD package showing Pins 1-7 (VINA, GND, FB, VOUTx2, L2x2) on the left, Pins 8-14 (L1x2, VINx2, EN, PS/SYNC, PG) on the right, and the central PowerPAD with 8 PGND tie-bar extensions (4 top, 4 bottom).
  - Explicitly labeled TOP VIEW with Pin 1 dot at upper-left (VINA).
  - Parallel power/switch pin pairs: VOUT (4,5), L2 (6,7), L1 (8,9), VIN (10,11).
  - Central exposed PowerPAD is electrically PGND and connects out to 8 perimeter PGND tabs.

### fig_02: TPS63020 Functional Block Diagram (`block_diagram`)
![TPS63020 Functional Block Diagram](../figures/fig_02_p05.png)
- **Summary**: Internal architecture of the adjustable TPS63020 showing the 4-switch H-bridge buck-boost stage (VIN-L1-L2-VOUT), internal series filter resistor from VIN to VINA, average current sensor, VREF error amplifier connected to external FB pin, and PGND/GND separation.
  - Confirms internal resistor between VIN and VINA (explaining why reference schematics decouple VINA with C3 = 0.1 µF without externally shorting VINA to VIN).
  - Confirms TPS63020 has direct FB input to error amplifier (no internal divider, unlike TPS63021).
  - Shows two separate ground domains: power switches return to PGND, control/VREF return to GND.

### fig_03: TPS63020 Typical Application Circuits (3.3V 2A and 1.5A) (`typical_application`)
![TPS63020 Typical Application Circuits (3.3V 2A and 1.5A)](../figures/fig_03_p20.png)
- **Summary**: Two complete 3.3 V reference schematics for TPS63020 (VIN = 2.5 V to 5.5 V): Figure 24 for 2 A load (L1 = 1 µH, C2 = 4x22 µF, R1 = 300 kΩ, R2 = 53 kΩ + feedforward 68 kΩ/4.7 pF) and Figure 25 for 1.5 A load (L1 = 1.5 µH, C2 = 3x22 µF, R1 = 1 MΩ, R2 = 180 kΩ).
  - Both circuits tie EN and PS/SYNC to VINA (forced PWM, always enabled) and decouple VINA to GND via C3 = 0.1 µF.
  - Input capacitance C1 = 2 x 10 µF; Power Good pull-up R3 = 1 MΩ to VOUT.
  - Note label collision in TI Fig. 24: both the 300 kΩ feedback resistor and the 68 kΩ feedforward series resistor are printed as 'R1'.


