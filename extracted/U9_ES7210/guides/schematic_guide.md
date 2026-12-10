# ES7210 — Schematic Design Guide

Designator: `U9` | LCSC: `C365743` | Variant: `ES7210 (QFN-32)`

> [!WARNING]
> - **[datasheet_internal] Pin 3 / Pin 4 assignment (CDATA vs CCLK)**: p.2 §1 Pin Description Table lists 'CCLK, CDATA' paired with '3, 4' (implying CCLK=3, CDATA=4) vs p.2 §1 Pinout Diagram AND p.3 §2 Typical Application Circuit both explicitly assign Pin 3 = CDATA and Pin 4 = CCLK → Follow p.2 Pinout Diagram and p.3 Typical Application Circuit (2-to-1 agreement): Pin 3 = CDATA, Pin 4 = CCLK. Double-check against EasyEDA Pro symbol before routing I2C.
> - **[datasheet_internal] Pin 33 Exposed Thermal Pad (PGND) omitted from §1 Pinout**: p.2 §1 Pinout Diagram and Pin Description Table list only pins 1-32 and omit the exposed pad vs p.3 §2 Typical Application Circuit explicitly shows Pin 33 (PGND) connected to AGND, and p.10 §7 Package Outline specifies a 2.8 × 2.8 mm Exposed Die Attach Pad → Include Pin 33 (PGND, io_type='ThermalPad') tied to AGND and verify the EasyEDA Pro QFN-32 footprint includes the 2.8 × 2.8 mm exposed pad.
> - **Missing Source (`thermal_parameters`)**: Datasheet Rev 9.1 does not specify junction-to-ambient (RθJA) or junction-to-case (RθJC) thermal resistance or max junction temperature.
> - **Missing Source (`power_sequence`)**: Datasheet Rev 9.1 does not specify power-up/power-down sequencing requirements between VDDA, VDDM, VDDD, and VDDP.

## 1. Pinout & ERC Summary

- **Package**: `QFN-32 (4.0 × 4.0 mm, 0.4 mm pitch, 2.8 × 2.8 mm EP)` | **Pin Count**: `33` | **Exposed Pad**: `True`
- **ERC Unused Pin Actions**:
  - `tie_to_gnd`: 33(PGND)
  - `mark_nc_x`: 11(SDOUT1/TDMOUT), 13(INT), 14(DMIC_CLK)
  - `see_note`: 1(AD0), 2(AD1), 12(SDOUT2/TDMIN), 15(MIC1N), 16(MIC1P), 19(MIC2P), 20(MIC2N), 24(MICBIAS12), 26(MICBIAS34), 27(MIC4N), 28(MIC4P), 31(MIC3P), 32(MIC3N)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Analog Supply Voltage Level | VDDA/VDDM | -0.3 | +3.6 | V | Continuous operation at or beyond may permanently damage device | p.7 §6 Absolute Maximum Ratings |
| Digital Supply Voltage Level | VDDD/VDDP | -0.3 | +3.6 | V |  | p.7 §6 Absolute Maximum Ratings |
| Analog Input Voltage Range | VIN_A | GNDA-0.3 | VDDA+0.3 | V |  | p.7 §6 Absolute Maximum Ratings |
| Digital Input Voltage Range | VIN_D | GNDD-0.3 | VDDP+0.3 | V |  | p.7 §6 Absolute Maximum Ratings |
| Operating Temperature Range | TA | -40 | +85 | °C |  | p.7 §6 Absolute Maximum Ratings |
| Storage Temperature | TSTG | -65 | +150 | °C |  | p.7 §6 Absolute Maximum Ratings |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VDDA | 1.6 | 3.3 | 3.6 | +3.6 |  | 1 µF ceramic capacitor to AGND close to Pin 22 (optional parallel 0.1 µF / 10 µF per p.3). Note (p.7): if VDDA < 2 V, PGA gain must be set above 30 dB. | p.7 §6 Recommended Operating Conditions |
| VDDM | 1.6 | 3.3 | 3.6 | +3.6 |  | 1 µF ceramic capacitor to AGND close to Pin 23 (optional parallel 0.1 µF / 10 µF per p.3). | p.7 §6 Recommended Operating Conditions |
| VDDD | 1.6 | 3.3 | 3.6 | +3.6 |  | 100 nF ceramic capacitor to AGND close to Pin 7 (optional parallel 0.1 µF / 10 µF per p.3). | p.7 §6 Recommended Operating Conditions |
| VDDP | 1.6 | 3.3 | 3.6 | +3.6 |  | 100 nF ceramic capacitor to AGND close to Pin 6 (optional parallel 0.1 µF / 10 µF per p.3). Sets digital I/O logic level. | p.7 §6 Recommended Operating Conditions |

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Signal to Noise ratio (A-weigh) | SNR | VDDA=3.3V, VDDD=3.3V, Ta=25°C, Fs=48/96/192 KHz, MCLK/LRCK=256 | 95 | 102 | 104 | dB | p.7 §6 ADC Analog and Filter Characteristics |
| THD+N | THD+N | VDDA=3.3V, VDDD=3.3V, Ta=25°C | -88 | -85 | -75 | dB | p.7 §6 ADC Analog and Filter Characteristics |
| Channel Separation (1KHz) |  | 1 kHz | 95 | 100 | 105 | dB | p.7 §6 ADC Analog and Filter Characteristics |
| Interchannel Gain Mismatch |  |  |  | 0.1 |  | dB | p.7 §6 ADC Analog and Filter Characteristics |
| Gain Error |  |  |  |  | ±5 | % | p.7 §6 ADC Analog and Filter Characteristics |
| Filter Passband (Single Speed) |  | Single Speed mode (8-48 kHz) | 0 |  | 0.4535 | Fs | p.7 §6 ADC Filter Frequency Response |
| Full Scale Input Level | VFS | Analog microphone input |  | AVDD/3.3 |  | Vrms | p.8 §6 Analog Input |
| Input Impedance | RIN | Analog microphone input |  | 6 |  | kΩ | p.8 §6 Analog Input |
| Normal Operation Power Consumption (3.3V Analog) | PD | Fs=16 KHz, VDDD=1.8V, VDDP=1.8V, VDDA=3.3V |  | 63 |  | mW | p.8 §6 DC Characteristics |
| Normal Operation Power Consumption (1.8V Analog) | PD | Fs=16 KHz, VDDD=1.8V, VDDP=1.8V, VDDA=1.8V |  | 24 |  | mW | p.8 §6 DC Characteristics |
| Power Down Mode Current | IPD | VDDD=1.8V, VDDP=1.8V, VDDA=3.3V |  | 10 |  | µA | p.8 §6 DC Characteristics |
| Digital Input High-level Voltage | VIH |  | 0.7*VDDP |  |  | V | p.8 §6 DC Characteristics |
| Digital Input Low-level Voltage | VIL |  |  |  | 0.5 | V | p.8 §6 DC Characteristics |
| MCLK frequency | FMCLK | Duty cycle 40% to 60% |  |  | 51.2 | MHz | p.8 §6 Serial Audio Port Switching Specifications |
| SCLK frequency | FSCLK | T_SCLKL >= 15 ns, T_SCLKH >= 15 ns |  |  | 26 | MHz | p.8 §6 Serial Audio Port Switching Specifications |
| LRCK frequency | FLRCK | Duty cycle 40% to 60% |  |  | 200 | kHz | p.8 §6 Serial Audio Port Switching Specifications |
| I2C CCLK Clock Frequency | FCCLK |  |  |  | 400 | kHz | p.9 §6 I2C Switching Specifications |

## 5. Design Formulas

- **Analog Full-Scale Input Voltage** (p.8 §6 Analog Input): `V_FS = AVDD / 3.3 [Vrms]`
  - Constraints: AVDD = VDDA supply voltage (1.6 V to 3.6 V); if VDDA < 2 V, internal PGA gain must be set above 30 dB (p.7 Note).
  - Example: At VDDA = 3.3 V, full-scale input is 1.0 Vrms (2.83 Vpp).

## 6. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| Analog supply decoupling (VDDA, VDDM) | 1 µF each (optional parallel 0.1 µF and/or 10 µF) | 0402/0603 X5R/X7R, >=6.3V | VDDA, VDDM, GNDA | Analog power rail decoupling to AGND | p.3 §2 Typical Application Circuit |
| Digital supply decoupling (VDDP, VDDD) | 100 nF each (optional parallel 0.1 µF and/or 10 µF) | 0402/0603 X7R, >=6.3V | VDDP, VDDD, GNDD | Digital I/O and core power rail decoupling to AGND | p.3 §2 Typical Application Circuit |
| Reference filtering capacitors (5x) | 1 µF each (optional parallel 0.1 µF and/or 10 µF) | 0402/0603 X5R/X7R, >=6.3V | REFP12, REFQ12, REFP34, REFQ34, REFQM, GNDA | Internal ADC and MICBIAS reference noise filtering to AGND | p.3 §2 Typical Application Circuit |
| Microphone bias filtering capacitors (2x) | 1 µF each (optional parallel 0.1 µF and/or 10 µF) | 0402/0603 X5R/X7R, >=6.3V | MICBIAS12, MICBIAS34, GNDA | Filter microphone bias output rails to AGND | p.3 §2 Typical Application Circuit |
| Differential mic input AC coupling capacitors (8x) | 1 µF series per input pin | 0402/0603 X5R/X7R/NP0 | MIC1P, MIC1N, MIC2P, MIC2N, MIC3P, MIC3N, MIC4P, MIC4N | DC-blocking AC coupling for 4 differential analog mic/AEC channels | p.3 §2 Typical Application Circuit |
| Interrupt pull-up resistor | 100 kΩ | 0402/0603, 5% or 1% | INT, VDDP | Pull-up resistor on INT output to VDDP | p.3 §2 Typical Application Circuit |
| Single-point ground tie resistor (AGND to GND(SYS)) | 0 Ω (0R) | 0402/0603 0 Ω jumper or net-tie | GNDA, GNDD, PGND | Connect local analog ground island (AGND) to system ground GND(SYS) at a single point | p.3 §2 Typical Application Circuit |

## 7. Interfaces & Bus Configuration

### I2C Control Interface (p.4 p.3-4 §4 Micro-Controller Configuration Interface & p.9 §6 I2C Switching)
- **Signals**: `CCLK, CDATA, AD0, AD1`
- **Logic Voltage**: VDDP (1.6 V to 3.6 V; VIH >= 0.7*VDDP, VIL <= 0.5 V)
- **Max Rate**: 400 kHz (400 kbps)
- **Address / ID**: 7-bit slave address = 0b10000[AD1][AD0]: AD1=0,AD0=0 -> 0x40 (8-bit W/R 0x80/0x81); AD1=0,AD0=1 -> 0x41 (0x82/0x83); AD1=1,AD0=0 -> 0x42 (0x84/0x85); AD1=1,AD0=1 -> 0x43 (0x86/0x87)
- **Pull-up / Termination**: External pull-up resistors to VDDP required on CCLK and CDATA (standard I2C bus)
- **Timing**: F_CCLK <= 400 kHz
- **Timing**: T_TWID >= 1.3 µs, T_TWCL >= 1.3 µs, T_TWCH >= 0.4 µs
- **Timing**: T_TWDS >= 100 ns, T_TWDH <= 900 ns, T_TWR/T_TWF <= 300 ns
- **Timing**: Register read requires write of register address (R/W=0) followed by repeated START with R/W=1

### Serial Audio Data Interface (I2S / Left Justified / DSP-PCM / TDM) (p.5 p.3 §3, p.5-6 §5 Digital Audio Interface, p.8 §6 Serial Audio Port Switching)
- **Signals**: `MCLK, SCLK, LRCK, SDOUT1/TDMOUT, SDOUT2/TDMIN`
- **Logic Voltage**: VDDP (1.6 V to 3.6 V)
- **Max Rate**: MCLK <= 51.2 MHz, SCLK <= 26 MHz, LRCK <= 200 kHz (single speed 8-48 kHz, double speed 64-96 kHz; quad speed filter specified on p.7)
- **Address / ID**: Master or Slave clock mode; supports standard 2-ch I2S/LJ/DSP-PCM and 4-ch TDM (cascadable up to 16-ch via SDOUT2/TDMIN -> SDOUT1/TDMOUT)
- **Pull-up / Termination**: Series damping resistors (e.g. 22-33 Ω) recommended near clock/data drivers for EMI control (optional)
- **Timing**: ADC data changes on SCLK falling edge (T_SDO >= 11 ns)
- **Timing**: T_SCLKL >= 15 ns, T_SCLKH >= 15 ns
- **Timing**: SCLK falling to LRCK edge T_SLR = -10 ns to +10 ns
- **Timing**: In slave mode, LRCK and SCLK must be synchronously derived from MCLK

### Digital Microphone Clock Output (p.2 §1 Pinout Table)
- **Signals**: `DMIC_CLK`
- **Logic Voltage**: VDDP (1.6 V to 3.6 V)
- **Address / ID**: Optional digital microphone clock output
- **Pull-up / Termination**: Leave unconnected if using analog microphones only


## 8. Strapping, Boot & Unused Pins

- **Strapping/Boot**: AD1 (Pin 2) and AD0 (Pin 1) set the lowest 2 bits of the 7-bit I2C chip address: 0b10000[AD1][AD0] (0x40, 0x41, 0x42, or 0x43). Tie directly to VDDP or GNDD/AGND so up to 4 ES7210 devices can share one I2C bus. (p.4 §4 Table 1 & Table 2)
- **Unused Pin**: Unused DMIC_CLK (Pin 14) is left unconnected (mark NC X in EasyEDA Pro). Unused INT (Pin 13) can be left NC or pulled up to VDDP via 100 kΩ as shown on p.3. Unused analog mic channels should be disabled in registers; if left unpopulated, verify termination in Everest user guide (not explicitly stated in this 11-page datasheet). (p.3 §2 Typical Application Circuit)

## 9. Schematic Design Rules

- **[MUST] Verify Pin 3 (CDATA) and Pin 4 (CCLK) mapping** (p.2 §1 Pinout Diagram & p.3 §2 Typical Application Circuit): Connect I2C SDA to Pin 3 (CDATA) and I2C SCL to Pin 4 (CCLK) per the p.2 Pinout Diagram and p.3 Typical Application Circuit — do NOT follow the reversed 'CCLK, CDATA = 3, 4' listing in the p.2 Pin Description table.
- **[MUST] Connect all three ground pins including Exposed Pad (Pin 33) to AGND** (p.3 §2 Typical Application Circuit): Tie GNDA (Pin 21), GNDD (Pin 8), and Exposed Pad PGND (Pin 33) together to local AGND, and join AGND to system ground GND(SYS) through a single-point 0 Ω resistor or net-tie.
- **[MUST] Populate all 5 reference filtering capacitors and MICBIAS capacitors** (p.3 §2 Typical Application Circuit): Connect 1 µF capacitors to AGND on REFP12 (Pin 17), REFQ12 (Pin 18), REFQM (Pin 25), REFP34 (Pin 29), REFQ34 (Pin 30), MICBIAS12 (Pin 24), and MICBIAS34 (Pin 26).
- **[WARNING] Low-voltage VDDA PGA gain restriction** (p.7 §6 Recommended Operating Conditions Note): If VDDA is operated below 2.0 V (down to 1.6 V min), internal PGA gain must be configured above 30 dB; 3.3 V typical supply avoids this restriction and gives 1.0 Vrms full-scale input.
- **[MUST] Synchronous MCLK/SCLK/LRCK in slave mode** (p.3 §3 Clock Modes): In slave clock mode, LRCK and SCLK supplied by the host SoC must be synchronously derived from MCLK.

## 10. Reference Figures

### fig_01: ES7210 Block Diagram (`block_diagram`)
![ES7210 Block Diagram](../figures/fig_01_p01.png)
- **Summary**: Functional block diagram showing 4 differential mic inputs (MIC1P/N-MIC4P/N), multi-bit delta-sigma modulator, DSP, Audio Data Interface (SDOUT1/TDMOUT, SDOUT2/TDMIN, SCLK, LRCK), Clock Manager/Sample Rate Detector (MCLK), and I2C Interface (CCLK, CDATA, AD0, AD1).
  - Confirms CCLK is an input arrow and CDATA is bidirectional.
  - Confirms SDOUT1/TDMOUT is output-only while SDOUT2/TDMIN, SCLK, and LRCK are bidirectional.

### fig_02: ES7210 QFN-32 Pinout Diagram (`pinout_diagram`)
![ES7210 QFN-32 Pinout Diagram](../figures/fig_02_p02.png)
- **Summary**: Top-view QFN-32 pinout showing counter-clockwise pins 1-32 around the perimeter (omits center exposed pad Pin 33).
  - Explicitly assigns Pin 3 = CDATA and Pin 4 = CCLK (contradicting p.2 Pin Description table ordering 'CCLK, CDATA = 3, 4').
  - Digital pins (AD0, AD1, CDATA, CCLK, MCLK, VDDP, VDDD, GNDD, SCLK, LRCK, SDOUT1/2, INT, DMIC_CLK) are grouped on left/bottom edges (Pins 1-14); analog inputs, references, bias, and analog supplies occupy Pins 15-32.

### fig_03: ES7210 Typical Application Circuit (`typical_application`)
![ES7210 Typical Application Circuit](../figures/fig_03_p03.png)
- **Summary**: Reference schematic showing all power decoupling, reference/MICBIAS filtering capacitors, 1 µF differential mic input coupling, 100 kΩ INT pull-up, Pin 33 PGND tied to AGND, and single-point 0 Ω tie from AGND to GND(SYS).
  - Explicitly shows Pin 33 (PGND) tied to AGND alongside GNDA (Pin 21) and GNDD (Pin 8).
  - Confirms Pin 3 = CDATA and Pin 4 = CCLK.
  - Layout note: 'In the layout, chip is treated as an analog device'; 0R connects AGND to GND(SYS).
  - Requires 1 µF capacitors on REFP12, REFQ12, REFP34, REFQ34, REFQM, VDDA, VDDM, MICBIAS12, MICBIAS34, and 100 nF on VDDP and VDDD (labeled VDDC net); optional parallel 0.1 µF and 10 µF bulk caps recommended.


