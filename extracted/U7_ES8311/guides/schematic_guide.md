# ES8311 — Schematic Design Guide

Designator: `U7` | LCSC: `C962342` | Variant: `ES8311 (QFN-20)`

> [!WARNING]
> - **[datasheet_internal] Exposed Thermal Pad (Pin 21 PGND) omitted in Section 2 Pinout**: p.3 §2 Pin Out and Description (lists only Pins 1–20 with no exposed pad) vs p.4 §3 Typical Application Circuit (explicitly shows Pin 21 PGND tied to AGND) & p.11 §8 Package Bottom View (shows 1.7 x 1.7 mm EXPOSED DIE ATTACH PAD) → Include Pin 21 (PGND, io_type='ThermalPad', has_exposed_pad=true) and connect directly to AGND per p.4 schematic and p.11 mechanical drawing.
> - **[datasheet_internal] I2C signal direction arrows on Block Diagram vs Pinout Table**: p.2 §1 Block Diagram (CCLK drawn bidirectional, CDATA drawn input-only) vs p.3 §2 Pin Out Table & p.5 §5 I2C Description (CCLK is Input 'I', CDATA is Bidirectional 'I/O') → Follow p.3 Pin Out Table and p.5 I2C specification: CCLK (Pin 1) is Input and CDATA (Pin 19) is Bidirectional.
> - **[bom_vs_datasheet] Package naming WQFN-20 vs datasheet QFN-20 (0.55 mm nominal thickness)**: BOM role_hint: 'WQFN-20' (LCSC C962342) vs p.1 Ordering Information ('QFN-20') & p.11 §8 Package Table (A = 0.50–0.60 mm, 0.55 mm nom) → Use datasheet QFN-20 mechanical outline (3.0 x 3.0 x 0.60 mm max, 0.4 mm pitch, 1.7 x 1.7 mm EP) for PCB footprint and 3D clearance checks.
> - **Missing Source (`marking_code`)**: Datasheet does not document top-side laser marking format or marking code.
> - **Missing Source (`internal_pull_resistors`)**: Datasheet does not specify internal pull-up or pull-down resistors on digital input pins (CE, MCLK, DSDIN, CCLK, CDATA).
> - **Missing Source (`thermal_parameters`)**: Datasheet does not publish thermal resistance values (RθJA, RθJC, RθJB) or maximum junction temperature TJ(max).
> - **Missing Source (`power_sequencing_timing`)**: Datasheet does not specify explicit power-on or power-off ramp order/delay requirements between AVDD, DVDD, and PVDD.
> - **Missing Source (`register_map`)**: This 12-page datasheet omits the detailed I2C register map (documented in a separate Everest Semiconductor ES8311 User Guide).

## 1. Pinout & ERC Summary

- **Package**: `QFN-20 (3.0 x 3.0 x 0.55 mm, 0.4 mm pitch, EP 1.7 x 1.7 mm)` | **Pin Count**: `21` | **Exposed Pad**: `True`
- **ERC Unused Pin Actions**:
  - `tie_to_gnd`: 9(DSDIN), 21(PGND)
  - `mark_nc_x`: 7(ASDOUT), 12(OUTP), 13(OUTN)
  - `see_note`: 14(DACVREF), 15(ADCVREF), 16(VMID), 17(MIC1N), 18(MIC1P/DMIC_SDA), 20(CE)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Analog Supply Voltage Level | AVDD | -0.3 | +3.6 | V | Continuous operation at or beyond these conditions may permanently damage the device | p.8 §7 Absolute Maximum Ratings |
| Digital Supply Voltage Level | DVDD, PVDD | -0.3 | +3.6 | V |  | p.8 §7 Absolute Maximum Ratings |
| Analog Input Voltage Range | VIN_A | AGND-0.3 | AVDD+0.3 | V |  | p.8 §7 Absolute Maximum Ratings |
| Digital Input Voltage Range | VIN_D | DGND-0.3 | PVDD+0.3 | V |  | p.8 §7 Absolute Maximum Ratings |
| Operating Temperature Range | TA | -40 | +105 | °C |  | p.8 §7 Absolute Maximum Ratings |
| Storage Temperature | TSTG | -65 | +150 | °C |  | p.8 §7 Absolute Maximum Ratings |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AVDD | 1.7 V | 3.3 V | 3.6 V | -0.3V to +3.6V |  | 1 µF ceramic capacitor to AGND close to Pin 11 (p.4); optional parallel 0.1 µF and larger 10 µF bulk cap improve SNR/PSRR. Use a clean LDO or LC-filtered rail; note recommended max (3.6 V) equals abs max (+3.6 V), so regulate at 3.3 V typ. | p.8 §7 Recommended Operating Conditions |
| DVDD | 1.6 V | 3.3 V | 3.6 V | -0.3V to +3.6V |  | 0.1 µF ceramic capacitor to AGND close to Pin 4 (p.4); optional parallel 0.1 µF / 10 µF cap helps. | p.8 §7 Recommended Operating Conditions |
| PVDD | 1.6 V | 3.3 V | 3.6 V | -0.3V to +3.6V |  | 0.1 µF ceramic capacitor to AGND close to Pin 3 (p.4); match MCU/DSP I2C & I2S I/O voltage (e.g. 3.3 V for ESP32-S3). | p.8 §7 Recommended Operating Conditions |

**Power Sequence:**
- Datasheet specifies no strict power-on ramp order between AVDD, DVDD, and PVDD, but keep digital inputs within DGND-0.3V to PVDD+0.3V and analog inputs within AGND-0.3V to AVDD+0.3V at all times to prevent ESD clamp conduction. (p.8 §7 Absolute Maximum Ratings)

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ADC Signal to Noise Ratio (A-weighted) | SNR_ADC | AVDD=3.3V, DVDD=3.3V, TA=25°C, Fs=48 kHz, MCLK/LRCK=256 | 95 | 100 | 102 | dB | p.8 §7 ADC Analog and Filter Characteristics |
| ADC THD+N | THD+N_ADC | AVDD=3.3V, DVDD=3.3V, TA=25°C, Fs=48 kHz, MCLK/LRCK=256 | -95 | -93 | -85 | dB | p.8 §7 ADC Analog and Filter Characteristics |
| ADC Gain Error |  | AVDD=3.3V, DVDD=3.3V, TA=25°C, Fs=48 kHz |  |  | ±5 | % | p.8 §7 ADC Analog and Filter Characteristics |
| ADC Full Scale Input Level | VFS_IN | AVDD=3.3V, Fs=48 kHz |  | AVDD/3.3 |  | Vrms | p.8 §7 ADC Analog and Filter Characteristics |
| ADC Analog Input Impedance | RIN | AVDD=3.3V, TA=25°C |  | 6 |  | KΩ | p.8 §7 ADC Analog and Filter Characteristics |
| ADC Single Speed Passband |  | Single speed mode (Fs 8–48 kHz) | 0 |  | 0.4535 | Fs | p.8 §7 ADC Analog and Filter Characteristics |
| DAC Signal to Noise Ratio (A-weighted) | SNR_DAC | AVDD=3.3V, DVDD=3.3V, TA=25°C, Fs=48 kHz, MCLK/LRCK=256 | 100 | 110 | 115 | dB | p.9 §7 DAC Analog and Filter Characteristics |
| DAC THD+N | THD+N_DAC | AVDD=3.3V, DVDD=3.3V, TA=25°C, Fs=48 kHz, MCLK/LRCK=256 | -85 | -80 | -75 | dB | p.9 §7 DAC Analog and Filter Characteristics |
| DAC Full Scale Output Level | VFS_OUT | AVDD=3.3V, Fs=48 kHz |  | AVDD/3.3 |  | Vrms | p.9 §7 DAC Analog and Filter Characteristics |
| DAC Single Speed Stopband Attenuation |  | Single speed mode, stopband ≥ 0.5465 Fs | 53 |  |  | dB | p.9 §7 DAC Analog and Filter Characteristics |
| Normal Operation Supply Current | IDD_NORM | DVDD=1.8V, PVDD=1.8V, AVDD=3.3V |  | 8 |  | mA | p.9 §7 DC Characteristics |
| Power Down Supply Current | IDD_PD | DVDD=1.8V, PVDD=1.8V, AVDD=3.3V |  | 0 |  | uA | p.9 §7 DC Characteristics |
| Digital Input High-level Voltage | VIH | Digital I/O pins referenced to PVDD | 0.7*PVDD |  |  | V | p.9 §7 DC Characteristics |
| Digital Input Low-level Voltage | VIL | Digital I/O pins referenced to PVDD |  |  | 0.5 | V | p.9 §7 DC Characteristics |
| Digital Output High-level Voltage | VOH |  |  | PVDD |  | V | p.9 §7 DC Characteristics |
| Digital Output Low-level Voltage | VOL |  |  | 0 |  | V | p.9 §7 DC Characteristics |
| MCLK Frequency | FMCLK | Duty cycle 40%–60% |  |  | 51.2 | MHz | p.9 §7 Serial Audio Port Switching Specifications |
| LRCK Frequency | FLRCK | Duty cycle 40%–60% |  |  | 200 | KHz | p.9 §7 Serial Audio Port Switching Specifications |
| SCLK Frequency | FSCLK | TSCLKL ≥ 15 ns, TSCLKH ≥ 15 ns |  |  | 26 | MHz | p.9 §7 Serial Audio Port Switching Specifications |
| SCLK Falling to LRCK Edge | TSLR |  | -10 |  | 10 | ns | p.9 §7 Serial Audio Port Switching Specifications |
| SCLK Falling to SDOUT Valid | TSDO |  | 11 |  |  | ns | p.9 §7 Serial Audio Port Switching Specifications |
| I2C CCLK Clock Frequency | FCCLK | Standard & Fast-mode I2C |  |  | 400 | KHz | p.10 §7 I2C Switching Specifications |

## 5. Design Formulas

- **Full Scale Analog Input / Output RMS Voltage** (p.8–p.9 §7 ADC & DAC Characteristics): `V_FS (Vrms) = AVDD / 3.3`
  - Constraints: AVDD in Volts (1.7 V to 3.6 V recommended); applies to both ADC full-scale input level (p.8) and DAC full-scale output level (p.9).
  - Example: At AVDD = 3.3 V: V_FS = 1.0 Vrms; at AVDD = 1.8 V: V_FS ≈ 0.545 Vrms.
- **I2C 7-bit Slave Address Selection** (p.5 §5 Micro-controller Configuration Interface): `Addr_7bit = 0b001100x (where x = CE pin logic state)`
  - Constraints: CE = 0 (GND) -> 7-bit 0x18 (8-bit Write 0x30 / Read 0x31); CE = 1 (PVDD) -> 7-bit 0x19 (8-bit Write 0x32 / Read 0x33).
  - Example: With CE tied to GND, send 0x30 for register write and 0x31 for register read.
- **Analog Mic Input High-Pass Cutoff Frequency** (p.8 §7 ADC Input Impedance & p.4 Typical Application Circuit): `f_c = 1 / (2 * π * R_IN * C_AC)`
  - Constraints: R_IN = 6 kΩ typ (p.8); C_AC = 1 µF recommended AC-coupling capacitor on MIC1P/MIC1N (p.4).
  - Example: With R_IN = 6 kΩ and C_AC = 1 µF: f_c ≈ 26.5 Hz.

## 6. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| C_AVDD (AVDD decoupling) | 1 µF (optional parallel 0.1 µF and/or 10 µF) | 0402/0603 X5R/X7R, ≥ 6.3 V | AVDD, AGND | Analog supply local decoupling | p.4 §3 Typical Application Circuit |
| C_DVDD (DVDD decoupling) | 0.1 µF (optional parallel 10 µF bulk) | 0402/0603 X5R/X7R, ≥ 6.3 V | DVDD, AGND | Digital core supply decoupling | p.4 §3 Typical Application Circuit |
| C_PVDD (PVDD decoupling) | 0.1 µF (optional parallel 10 µF bulk) | 0402/0603 X5R/X7R, ≥ 6.3 V | PVDD, AGND | Digital I/O supply decoupling | p.4 §3 Typical Application Circuit |
| C_DACVREF (DAC reference filter) | 1 µF (optional parallel 0.1 µF / 10 µF) | 0402/0603 X5R/X7R, ≥ 6.3 V | DACVREF, AGND | Internal DAC voltage reference noise filtering | p.4 §3 Typical Application Circuit |
| C_ADCVREF (ADC reference filter) | 1 µF (optional parallel 0.1 µF / 10 µF) | 0402/0603 X5R/X7R, ≥ 6.3 V | ADCVREF, AGND | Internal ADC voltage reference noise filtering | p.4 §3 Typical Application Circuit |
| C_VMID (VMID mid-rail bias filter) | 1 µF (optional parallel 0.1 µF / 10 µF) | 0402/0603 X5R/X7R, ≥ 6.3 V | VMID, AGND | Internal mid-rail analog bias filtering and pop/click suppression | p.4 §3 Typical Application Circuit |
| C_MIC1P (MIC1P AC coupling) | 1 µF | 0402/0603 X5R/X7R or C0G/NP0, ≥ 6.3 V | MIC1P/DMIC_SDA | DC blocking / AC coupling for analog microphone positive input | p.4 §3 Typical Application Circuit |
| C_MIC1N (MIC1N AC coupling) | 1 µF | 0402/0603 X5R/X7R or C0G/NP0, ≥ 6.3 V | MIC1N | DC blocking / AC coupling for analog microphone negative input | p.4 §3 Typical Application Circuit |
| C_OUTP (OUTP AC coupling) | 1 µF | 0402/0603 X5R/X7R, ≥ 6.3 V | OUTP | DC blocking for positive differential analog output | p.4 §3 Typical Application Circuit |
| C_OUTN (OUTN AC coupling) | 1 µF | 0402/0603 X5R/X7R, ≥ 6.3 V | OUTN | DC blocking for negative differential analog output | p.4 §3 Typical Application Circuit |
| R_AGND_BRIDGE (AGND to GND(SYS) star tie) | 0 Ω | 0603/0805 0 Ω jumper resistor | AGND, DGND, PGND | Single-point ground connection between codec local AGND island and system GND(SYS) | p.4 §3 Typical Application Circuit |
| R_I2C_PU (I2C pull-up resistors) | 2.2 kΩ – 4.7 kΩ (per I2C bus capacitance & 400 kHz rise time ≤ 300 ns) | 0402/0603 ±5% 1/16W | CCLK, CDATA, PVDD | Open-drain I2C bus pull-up to PVDD rail | p.5 §5 & p.10 §7 I2C Switching Specifications |

## 7. Interfaces & Bus Configuration

### I2C Configuration Interface (p.5 §5, p.6 Fig. 1a/1b & Table 2, p.10 I2C Switching Specs)
- **Signals**: `CCLK, CDATA, CE`
- **Logic Voltage**: PVDD (1.6 V – 3.6 V, typ 3.3 V; VIH ≥ 0.7*PVDD, VIL ≤ 0.5 V)
- **Max Rate**: 400 kHz (400 kbps)
- **Address / ID**: 7-bit chip address = 0011 00x (x = CE): CE=0 -> 0x18 (8-bit Write 0x30 / Read 0x31); CE=1 -> 0x19 (8-bit Write 0x32 / Read 0x33). Register read requires Write of register address (R/W=0) followed by Repeated Start + Read (R/W=1).
- **Pull-up / Termination**: External pull-up resistors to PVDD required on CCLK and CDATA; CE must be hard-tied to GND or PVDD (or driven by MCU GPIO).
- **Timing**: FCCLK ≤ 400 kHz
- **Timing**: TTWID (bus free time) ≥ 1.3 µs
- **Timing**: TTWSTH (START hold) ≥ 0.6 µs, TTWSTS (Repeated START setup) ≥ 0.6 µs
- **Timing**: TTWCL (clock low) ≥ 1.3 µs, TTWCH (clock high) ≥ 0.4 µs
- **Timing**: TTWDS (CDATA setup) ≥ 100 ns, TTWDH (CDATA hold) ≤ 900 ns
- **Timing**: TTWR / TTWF (CCLK rise / fall) ≤ 300 ns

### I2S / PCM Digital Audio Interface (p.7 p.5 §4, p.7 §6 Fig. 2a–2d, p.9 Serial Audio Port Switching Specs, p.10 Fig. 3)
- **Signals**: `MCLK, SCLK/DMIC_SCL, LRCK, ASDOUT, DSDIN`
- **Logic Voltage**: PVDD (1.6 V – 3.6 V, typ 3.3 V; VIH ≥ 0.7*PVDD, VIL ≤ 0.5 V)
- **Max Rate**: Fs = 8–48 kHz (Single Speed), 64–96 kHz (Double Speed); MCLK ≤ 51.2 MHz, SCLK ≤ 26 MHz, LRCK ≤ 200 kHz
- **Address / ID**: Supports Master or Slave clock mode; formats: I2S, Left Justified, Right Justified, DSP/PCM Mode A and Mode B. Supports standard 64Fs/128Fs/256Fs/384Fs/512Fs, USB 12/24 MHz, and non-standard 16/25/26 MHz clocks.
- **Pull-up / Termination**: Optional 22–33 Ω series damping resistors on MCLK, SCLK, LRCK, ASDOUT for SI/EMI control.
- **Timing**: DSDIN sampled on rising edge of SCLK; ASDOUT driven on falling edge of SCLK (p.7 §6)
- **Timing**: MCLK & LRCK duty cycle: 40% to 60%
- **Timing**: TSCLKL ≥ 15 ns, TSCLKH ≥ 15 ns
- **Timing**: TSLR (SCLK falling to LRCK edge): -10 ns to +10 ns
- **Timing**: TSDO (SCLK falling to SDOUT valid): ≥ 11 ns

### Digital Microphone (DMIC) Interface (Multiplexed) (p.3 p.1 Features & p.3 §2 Pin Out)
- **Signals**: `SCLK/DMIC_SCL, MIC1P/DMIC_SDA`
- **Logic Voltage**: PVDD
- **Max Rate**: Clocked via DMIC_SCL (multiplexed on Pin 6)
- **Address / ID**: Software-selectable via I2C registers; shares Pin 6 (SCLK/DMIC_SCL) and Pin 18 (MIC1P/DMIC_SDA).
- **Pull-up / Termination**: Do not place 1 µF series AC-coupling capacitor on Pin 18 if used in digital microphone mode.


## 8. Strapping, Boot & Unused Pins

- **Strapping/Boot**: CE (Pin 20) selects the LSB of the 7-bit I2C slave address (0011 00x): tie CE to GND for 0x18 (8-bit W=0x30/R=0x31) or to PVDD for 0x19 (8-bit W=0x32/R=0x33). Never leave CE floating. (p.5 §5 Micro-controller Configuration Interface)
- **Unused Pin**: If DAC playback is unused, tie DSDIN (Pin 9) to GND and mark OUTP/OUTN (Pins 12, 13) as No Connect (X). If ADC recording is unused, mark ASDOUT (Pin 7) as No Connect (X) and AC-couple MIC1P/MIC1N to AGND. Always populate VMID, ADCVREF, and DACVREF 1 µF filtering capacitors even when only one audio direction is active. (p.3 §2 Pin Out & p.4 §3 Typical Application Circuit)

## 9. Schematic Design Rules

- **[MUST] Supply Voltage Upper Limit Margin** (p.8 §7 Absolute Maximum Ratings & Recommended Operating Conditions): AVDD, DVDD, and PVDD absolute maximum rating is +3.6 V (which equals the recommended max 3.6 V). Power all rails from a regulated 3.3 V (or 1.8 V) supply with tight tolerance and never allow 5 V signals on any digital or analog pin.
- **[MUST] Mandatory Reference & Supply Decoupling Capacitors** (p.4 §3 Typical Application Circuit): Connect 1 µF capacitors to AGND on DACVREF (Pin 14), ADCVREF (Pin 15), VMID (Pin 16), and AVDD (Pin 11), plus 0.1 µF capacitors to AGND on DVDD (Pin 4) and PVDD (Pin 3), placed as close to the IC package as possible. Optional parallel 0.1 µF and 10 µF capacitors further improve audio noise floor.
- **[MUST] Ground Strategy (Chip Treated as Analog Device)** (p.4 §3 Typical Application Circuit): Connect DGND (Pin 5), AGND (Pin 10), and Exposed Pad PGND (Pin 21) to the local AGND plane, and bridge AGND to system GND(SYS) at a single point via a 0 Ω resistor (or star net-tie).
- **[MUST] I2C Address Pin CE & Pull-Ups** (p.5 §5 Micro-controller Configuration Interface): Define CE (Pin 20) explicitly (GND -> 0x18 or PVDD -> 0x19) and provide external pull-up resistors to PVDD on CCLK (Pin 1) and CDATA (Pin 19).
- **[WARNING] No Internal MICBIAS Pin** (p.4 §3 Typical Application Circuit & p.3 §2 Pin Out): ES8311 does not provide an internal MICBIAS output pin. For analog electret or MEMS microphones, supply clean filtered microphone power/bias externally and AC-couple the signal into MIC1P/MIC1N through 1 µF capacitors.
- **[RECOMMENDED] Analog Supply Filtering** (p.8 §7 Recommended Operating Conditions): When sharing a 3.3 V system rail with switching loads (Wi-Fi/BLE MCU or buck-boost converter), isolate AVDD (Pin 11) via a dedicated low-noise LDO or ferrite-bead + 10 µF/1 µF/0.1 µF RC/LC filter to preserve the 100 dB ADC / 110 dB DAC SNR.

## 10. Reference Figures

### fig_01: ES8311 Functional Block Diagram (`block_diagram`)
![ES8311 Functional Block Diagram](../figures/fig_01_p02.png)
- **Summary**: Internal signal flow of ES8311 showing Clock Mgr (MCLK), I2C control (CE, CCLK, CDATA), I2S/PCM serial port (LRCK, SCLK, ASDOUT, DSDIN), analog input PGA + Mono ADC, digital DSP block (ADC ALC, DAC DRC, Noise Filter), Mono DAC + HP Driver (OUTP/OUTN), Analog Reference (VMID, DACVREF, ADCVREF), and Power Supply (AGND, AVDD, DGND, PVDD, DVDD).
  - Mono signal chain: MIC1P/MIC1N differential input -> PGA -> Mono ADC -> ADC ALC / DAC DRC / Noise Filter -> Mono DAC -> HP Driver -> OUTP/OUTN differential output.
  - Note drawing error on I2C block arrows: CCLK is drawn bidirectional and CDATA input-only; p.3 pinout table and p.5 text confirm CCLK is Input and CDATA is Bidirectional.

### fig_02: ES8311 QFN-20 Pinout Diagram (Top View) (`pinout_diagram`)
![ES8311 QFN-20 Pinout Diagram (Top View)](../figures/fig_02_p03.png)
- **Summary**: Top-view 20-pin QFN pinout diagram showing counter-clockwise numbering: Left (1–5: CCLK, MCLK, PVDD, DVDD, DGND), Bottom (6–10: SCLK/DMIC_SCL, ASDOUT, LRCK, DSDIN, AGND), Right (11–15: AVDD, OUTP, OUTN, DACVREF, ADCVREF), Top (16–20: VMID, MIC1N, MIC1P/DMIC_SDA, CDATA, CE).
  - Digital I/O and clock pins are grouped along Left and Bottom edges; analog power, references, outputs, and mic inputs are grouped along Right and Top edges.
  - Exposed thermal pad (Pin 21 PGND) is omitted from this p.3 diagram but confirmed on p.4 Typical Application Circuit and p.11 Bottom View.

### fig_03: ES8311 Typical Application Circuit (`typical_application`)
![ES8311 Typical Application Circuit](../figures/fig_03_p04.png)
- **Summary**: Reference application schematic connecting ES8311 to an MCU/DSP, showing mandatory supply decoupling (0.1 µF on DVDD/PVDD, 1 µF on AVDD), reference filtering (1 µF each on DACVREF, ADCVREF, VMID), 1 µF AC coupling capacitors on MIC1P/MIC1N and OUTP/OUTN, Pin 21 PGND tied to AGND, and AGND bridged to GND(SYS) via a 0 Ω resistor.
  - Explicitly labels Pin 21 as PGND connected directly to AGND alongside Pin 10 (AGND) and Pin 5 (DGND).
  - Explicit layout note: 'In the layout, chip is treated as a analog device' with single-point 0 Ω bridge between AGND and GND(SYS).
  - Asterisk (*) note on decoupling/reference capacitors recommends placing caps as close to package as possible, with optional parallel 0.1 µF and larger 10 µF capacitors.


