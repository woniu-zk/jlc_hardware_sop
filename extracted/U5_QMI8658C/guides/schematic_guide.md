# QMI8658C — Schematic Design Guide

Designator: `U5` | LCSC: `C2842151` | Variant: `QMI8658C`

> [!WARNING]
> - **[datasheet_internal] Pin 10 and Pin 11 naming mismatch between pinout diagram and Table 3 / Application Diagrams**: p.11 Figure 7 & Figure 8: Pin 10 labeled CS-AUX, Pin 11 labeled SDO-AUX vs p.9-10 Figures 4–6, p.12 Table 3, p.88 Rev 1.0 History: Pin 10 named RESV, Pin 11 named RESV-NC → Use Rev 1.0 updated pin names RESV (Pin 10) and RESV-NC (Pin 11); CS-AUX/SDO-AUX in Figures 7–8 are legacy un-updated labels.
> - **[datasheet_internal] Pin 11 (RESV-NC) pin direction and termination guidance conflict**: p.10 §1.5 & Figures 4–6: Pin 11 (RESV-NC) is an output pin by default and should be left floating (Float); connecting High/Low requires Pin 10 (RESV) firmly tied to VDDIO first to disable Pin 11 output. vs p.12 Table 3: Lists Pin 11 Type as 'I' and states 'Connect to VDDIO or Logic High, GND or Logic Low. Refer to 1.5 Application Diagrams.' → Follow p.10 §1.5 and Figures 4–6: leave Pin 11 (RESV-NC) floating (must_leave_floating / EasyEDA Pro X) and connect Pin 10 (RESV) firmly to VDDIO to prevent output contention and leakage.
> - **[datasheet_internal] Pin 13 (SCL) function description typo in Table 3**: p.12 Table 3: Pin 13 (SCL) function prints 'I2C/I3C-UI Data (SDA) in I2C/I3C mode' vs p.10 Table 2, p.10 Figure 6, p.84 §16.3: Pin 13 is I2C/I3C Serial Clock (SCL) and SPI Serial Clock (SPC) → Table 3 contains a copy-paste typo; Pin 13 is definitively Serial Clock (SCL in I2C/I3C mode, SPC in SPI mode).
> - **Missing Source (`thermal_parameters`)**: Datasheet does not publish package thermal resistance (RθJA / RθJC) or maximum junction temperature TJmax.
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 20 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 21 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 22 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 26 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 27 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 28 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 31 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 32 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 34 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 35 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 36 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 38 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 43 was neither visually inspected nor cited in source_page
> - **[W01_UNINSPECTED_CAD_PAGE]** Vector CAD page 51 was neither visually inspected nor cited in source_page

## 1. Pinout & ERC Summary

- **Package**: `LGA-14 (2.5 x 3.0 x 0.86 mm, 0.5 mm pitch)` | **Pin Count**: `14` | **Exposed Pad**: `False`
- **ERC Unused Pin Actions**:
  - `tie_to_vdd`: 10(RESV), 12(CS)
  - `must_leave_floating`: 11(RESV-NC)
  - `mark_nc_x`: 4(INT1), 9(INT2)
  - `see_note`: 1(SDO/SA0), 2(SDx), 3(SCx)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Storage Temperature | TSTG | -40 | +125 | °C |  | p.15 §3.1 Table 5 |
| Lead Soldering Temperature, 10 Seconds | TPmax |  | +260 | °C | 10 seconds | p.15 §3.1 Table 5 |
| Supply Voltage | VDD | -0.3 | 3.6 | V |  | p.15 §3.1 Table 5 |
| I/O Pins Supply Voltage | VDDIO | -0.3 | 3.6 | V |  | p.15 §3.1 Table 5 |
| Acceleration g for 0.2 ms (Un-powered) | Sg |  | 10,000 | g | 0.2 ms, un-powered; mechanical shock sensitive | p.15 §3.1 Table 5 |
| ESD Protection Level (Human Body Model) | ESD (HBM) |  | ±2000 | V | per JES001-2014 | p.15 §3.1 Table 5 |
| ESD Protection Level (Charged Device Model) | ESD (CDM) |  | ±500 | V | per JESD22-C101 | p.15 §3.1 Table 5 |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VDD | 1.71 V | 1.8 V | 3.6 V | -0.3 V to 3.6 V |  | 100 nF ceramic capacitor (Cp2) to GND placed close to Pin 8 (p.13 Table 4 & Fig. 9); typ IDD up to 1031 µA in 6DOF High-Res 7174.4 Hz mode (p.24 Table 17). | p.15 §3.2 Table 6 |
| VDDIO | 1.71 V | 1.8 V | 3.6 V | -0.3 V to 3.6 V |  | 100 nF ceramic capacitor (Cp1) to GND placed close to Pin 5 (p.13 Table 4 & Fig. 9); must power up ahead of or simultaneously with VDD. | p.15 §3.2 Table 6 |

**Power Sequence:**
- Single power rail (VDD tied to VDDIO): Rail MUST ramp from POR threshold (~1.1 V) to minimum operating voltage (1.71 V) with slew rate > 95 V/s, otherwise internal initialization may fail. (p.16 §3.3.1-3.3.2 Fig. 11)
- Separate power rails (VDDIO and VDD): VDDIO MUST always power up ahead of or simultaneously with VDD (VDDdelay >= 0, measured from VDDIO crossing 1.1 V POR threshold to VDD crossing 1.1 V POR threshold). Both rails MUST ramp from 1.1 V to 1.71 V at slew rate > 95 V/s. (p.17 §3.3.3 Fig. 12)
- After VDD crosses POR threshold (~1.1 V), ~200 µs Startup Delay occurs followed by ~15 ms (max 15 ms, t0) internal Initialization. Power rails must be free of transients/spikes after Startup Delay, and host MUST NOT issue writes/configuration commands during the 15 ms Initialization window. (p.16 §3.3.1, p.51 §7.3)

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Digital Low Level Input Voltage | VIL | VDDIO = 1.71 V to 3.6 V |  |  | 0.3 *VDDIO | V | p.15 §3.2 Table 6 |
| Digital High Level Input Voltage | VIH | VDDIO = 1.71 V to 3.6 V | 0.7 *VDDIO |  | VDDIO + 0.3 | V | p.15 §3.2 Table 6 |
| Digital Low Level Output Voltage | VOL |  |  |  | 0.1 *VDDIO | V | p.15 §3.2 Table 6 |
| Digital High Level Output Voltage | VOH |  | 0.9 *VDDIO |  |  | V | p.15 §3.2 Table 6 |
| POR Threshold Voltage | VPOR_RLS |  |  | 1.1 |  | V | p.15 §3.2 Table 6 |
| Operating Temperature Range | TA | Extended operating range | -40 |  | 85 | °C | p.2 Features |
| Accelerometer Noise Density |  | High-Resolution Mode, VDD=VDDIO=1.8 V, T=25°C |  | 150 |  | µg/√Hz | p.18 §3.4 Table 7 |
| System Turn On Time | t0 | From Software Reset, No Power, or Power Down to Power-on Default state |  | 15 |  | ms | p.18 §3.4 Table 7 |
| Gyroscope Noise Density |  | High-Resolution Mode, VDD=VDDIO=1.8 V, T=25°C |  | 15 |  | mdps/√Hz | p.19 §3.4 Table 8 |
| Host SPI Interface Speed | fSPC | VDD = VDDIO = 1.8 V, T = 25°C |  |  | 15 | MHz | p.23 §3.7 Table 14 |
| Host I2C Interface Speed | fSCL | Standard Mode and Fast Mode, VDD = VDDIO = 1.8 V, T = 25°C |  |  | 400 | kHz | p.23 §3.7 Table 14 |
| Host I3C Interface Speed (SDR) | fSCL3 | Standard Data Rate (SDR), VDD = VDDIO = 1.8 V, T = 25°C |  |  | 12.5 | MHz | p.23 §3.7 Table 14 |
| 6DOF Operating Supply Current (Max ODR, Filters Enabled) | IDD | Accel + Gyro High-Res, ODR = 7174.4 Hz, aLPF=1, gLPF=1, VDD=VDDIO=1.8 V |  | 1031 |  | µA | p.24 §3.8 Table 17 |
| Accelerometer-Only Operating Supply Current | IDD | High-Res 1000 Hz (182 µA) / Low-Power 3 Hz (30 µA), VDD=VDDIO=1.8 V |  | 182 |  | µA | p.24 §3.8 Table 15 |
| Gyroscope-Only Operating Supply Current | IDD | High-Res 7174.4 Hz, gLPF=1, VDD=VDDIO=1.8 V |  | 916 |  | µA | p.24 §3.8 Table 16 |
| Power-On Default Mode Supply Current | IDD | All sensors off, high-speed clock on (default after POR/Reset) |  | 15 |  | µA | p.50 §7.1 Table 31 |
| Power-Down Mode Supply Current | IDD | sensorDisable=1, all functional blocks off, digital interface & registers retained |  | 6 |  | µA | p.50 §7.1 Table 31 |

## 5. Design Formulas

- **Embedded Temperature Sensor Conversion** (p.25 §3.9): `T (°C) = TEMP_H + (TEMP_L / 256)`
  - Constraints: 16-bit signed output (256 LSB/°C, refresh rate 8 Hz, range -40°C to +85°C); follow Locking Mechanism (§13) when reading TEMP_L and TEMP_H.
- **I2C Fast Mode Min Rise/Fall Time** (p.84 §16.3.2 Table 43): `tR_min = tF_min = 20 + 0.1 * CB (ns); tR_max = tF_max = 300 ns`
  - Constraints: CB is I2C bus capacitance in pF; select external pull-up Rpu (2 kΩ–10 kΩ) per NXP UM10204 balancing rise time vs current consumption.

## 6. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| Cp1 (VDDIO Decoupling Capacitor) | 100 nF | 0402/0201 ceramic MLCC (X5R/X7R), >= 6.3 V | VDDIO, GND | Local high-frequency decoupling for I/O power rail (Pin 5) | p.13 §1.7 Table 4 & Fig. 9 |
| Cp2 (VDD Decoupling Capacitor) | 100 nF | 0402/0201 ceramic MLCC (X5R/X7R), >= 6.3 V | VDD, GND | Local high-frequency decoupling for core power rail (Pin 8) | p.13 §1.7 Table 4 & Fig. 9 |
| Rpu (I2C Pull-Up Resistors x2) | 2 kΩ ~ 10 kΩ (typical 4.7 kΩ) | 0402/0603 resistor, ±1% or ±5% | SCL, SDA, VDDIO | External I2C bus pull-up resistors (required ONLY in I2C mode; not required in SPI or I3C mode) | p.13 §1.7 Table 4 & Note 4, p.10 Fig. 6 |

## 7. Interfaces & Bus Configuration

### I2C Slave (I2C-UI Mode) (p.84 p.10 Fig. 6, p.23 Table 14, p.84 §16.3)
- **Signals**: `SCL (Pin 13), SDA (Pin 14), CS (Pin 12 = VDDIO), SDO/SA0 (Pin 1 = address select)`
- **Logic Voltage**: VDDIO (1.71 V to 3.6 V)
- **Max Rate**: 400 kHz (Standard Mode 100 kHz & Fast Mode 400 kHz)
- **Address / ID**: 7-bit address: 0x6A (0b1101010) when SDO/SA0 = VDDIO (or floating via POR pull-up); 0x6B (0b1101011) when SDO/SA0 = GND
- **Pull-up / Termination**: External 2 kΩ–10 kΩ pull-up resistors to VDDIO required on SCL and SDA (internal 2 MΩ pull-ups are too weak for I2C bus speed); tie CS (Pin 12) directly to VDDIO
- **Timing**: tBUF >= 1300 ns, tLOW >= 1300 ns, tHIGH >= 600 ns, tSU;DAT >= 100 ns
- **Timing**: Fast Mode tRCL/tFCL/tRDA/tFDA: (20 + 0.1*CB) ns to 300 ns; Standard Mode tR <= 1000 ns, tF <= 300 ns

### SPI Slave (4-Wire & 3-Wire SPI-UI Mode) (p.82 p.9 Fig. 4-5, p.23 Table 14, p.76-82 §16.2)
- **Signals**: `CS (Pin 12), SCL/SPC (Pin 13), SDA/SDI or SDIO (Pin 14), SDO/SA0 (Pin 1, 4-wire only; float in 3-wire)`
- **Logic Voltage**: VDDIO (1.71 V to 3.6 V)
- **Max Rate**: 15 MHz (tSPC >= 66.6 ns)
- **Address / ID**: 7-bit register address + 1 R/W MSB (1=Read, 0=Write), MSB first; Mode 0 (CPOL=0, CPHA=0) or Mode 3 (CPOL=1, CPHA=1) auto-detected; default 4-wire (CTRL1.bit7=0), 3-wire via CTRL1.bit7=1
- **Pull-up / Termination**: External pull-ups not required; CS active low selects SPI mode and disables I2C/I3C
- **Timing**: tsCS >= 6 ns, thCS >= 8 ns, tsSDI/tsSDIO >= 5 ns, thSDI/thSDIO >= 15 ns
- **Timing**: tvSDO/tvSDIO <= 50 ns, thSDO >= 9 ns, tdSDO/tczSDIO/tzSDIO <= 50 ns

### MIPI I3C Slave (v1.0 SDR) (p.85 p.23 Table 14, p.85 §16.4)
- **Signals**: `SCL (Pin 13), SDA (Pin 14), CS (Pin 12 = VDDIO), SDO/SA0 (Pin 1 = static address select)`
- **Logic Voltage**: VDDIO (1.71 V to 3.6 V)
- **Max Rate**: 12.5 MHz (Standard Data Rate, SDR)
- **Address / ID**: Static address matches I2C (0x6A if SA0=1, 0x6B if SA0=0); PID = 0x086E00051000; MIPI VID = 0x0437; HDR and IBI not supported
- **Pull-up / Termination**: External pull-up resistors not needed for I3C; tie CS (Pin 12) to VDDIO
- **Timing**: Compliant with MIPI Alliance Basic Specification for I3C v1.0 (SDR only)


## 8. Strapping, Boot & Unused Pins

- **Strapping/Boot**: CS (Pin 12): Interface select pin — tie HIGH (VDDIO) to enable I2C/I3C-UI mode (SPI idle); drive LOW (active-low chip select) to enable SPI-UI mode (I2C/I3C disabled). (p.12 p.10 Fig. 6, p.12 Table 3)
- **Strapping/Boot**: SDO/SA0 (Pin 1): Sampled during POR/Soft-Reset in I2C/I3C mode to latch 7-bit address — HIGH (VDDIO or float via internal 2 MΩ pull-up) = 0x6A; LOW (GND) = 0x6B. Internal 2 MΩ pull-up auto-disables after address detection. (p.84 p.10 §1.5 & Fig. 6, p.84 §16.3.1)
- **Strapping/Boot**: RESV (Pin 10): Must be tied to VDDIO (Logic High) to prevent leakage current and keep Pin 11 (RESV-NC) output disabled. NEVER tie Pin 10 to GND. (p.10 §1.5 & Fig. 4–6)
- **Unused Pin**: RESV (Pin 10): MUST tie to VDDIO (Logic High); NEVER tie to GND or leave floating (leakage risk). (p.10 §1.5 & Fig. 4–6)
- **Unused Pin**: RESV-NC (Pin 11): MUST leave floating (No Connection, EasyEDA Pro X marker) because it is an output pin by default. (p.10 §1.5 & Fig. 4–6)
- **Unused Pin**: SDx (Pin 2) and SCx (Pin 3): Connect to VDDIO, connect to GND, or leave floating only if default internal 2 MΩ pull-up resistors remain enabled. (p.10 §1.5 & p.12 Table 3)
- **Unused Pin**: INT1 (Pin 4) and INT2 (Pin 9): Digital outputs — leave unconnected with EasyEDA Pro X marker when unused. (p.12 Table 3)
- **Unused Pin**: SDO/SA0 (Pin 1): Leave floating (EasyEDA Pro X marker) when operating in 3-wire SPI mode. (p.10 §1.5 & Fig. 5)

## 9. Schematic Design Rules

- **[MUST] RESV (Pin 10) and RESV-NC (Pin 11) Safe Termination** (p.10 §1.5 & Fig. 4–6): Connect Pin 10 (RESV) directly to VDDIO (never GND) and leave Pin 11 (RESV-NC) completely floating (EasyEDA Pro X marker) to prevent default output contention and leakage current.
- **[MUST] Power-On Sequence & Slew Rate** (p.17 p.16-17 §3.3.2-3.3.3): Ensure VDDIO powers up ahead of or simultaneously with VDD (VDDdelay >= 0), and ramp both rails from 1.1 V to 1.71 V faster than 95 V/s with no supply spikes after the 200 µs Startup Delay. Do not write registers during the 15 ms Initialization window.
- **[MUST] Local Decoupling Capacitors** (p.13 §1.7 Table 4 & Fig. 9): Place dedicated 100 nF ceramic decoupling capacitors on both VDD (Pin 8, Cp2) and VDDIO (Pin 5, Cp1) to GND.
- **[WARNING] No 5 V Tolerance** (p.15 §3.1-3.2 Tables 5–6): Absolute maximum voltage on VDD and VDDIO is 3.6 V, and VIH max is VDDIO + 0.3 V. Never connect 5 V logic or rails directly to QMI8658C.
- **[MUST] I2C Pull-Up Resistors & CS Strap** (p.13 §1.7 Table 4 Note 4 & p.10 Fig. 6): When using I2C mode, tie CS (Pin 12) directly to VDDIO, strap SDO/SA0 (Pin 1) to VDDIO (0x6A) or GND (0x6B), and add external 2 kΩ–10 kΩ pull-up resistors to VDDIO on SCL and SDA.

## 10. Reference Figures

### fig_01: QMI8658C LGA-14 Pinout (Figure 7 Top Through View & Figure 8 Bottom View) (`pinout_diagram`)
![QMI8658C LGA-14 Pinout (Figure 7 Top Through View & Figure 8 Bottom View)](../figures/fig_01_p11.png)
- **Summary**: Side-by-side Top Through View (Pins Face Down) and Bottom View (Pins Face Up) of the 14-pin LGA package showing Pin 1 identifier and all 14 pad positions.
  - Top Through View has Pin 1 at top-left, counter-clockwise numbering (1–4 left, 5–7 bottom, 8–11 right, 12–14 top); Bottom View has Pin 1 at top-right, clockwise numbering.
  - No center exposed thermal pad — 14 perimeter pads only.
  - Datasheet-internal mismatch: Figs. 7–8 still label Pin 10 as 'CS-AUX' and Pin 11 as 'SDO-AUX', whereas Rev 1.0 Table 3 and Figs. 4–6 rename them to 'RESV' and 'RESV-NC'.

### fig_02: QMI8658C Chip Orientation Coordinate System (Figure 10) (`other`)
![QMI8658C Chip Orientation Coordinate System (Figure 10)](../figures/fig_02_p14.png)
- **Summary**: Right-handed 3D sensing coordinate system showing positive acceleration (ax, ay, az) and counterclockwise positive angular rate (ωx, ωy, ωz) relative to the top-face Pin 1 dot.
  - With Pin 1 dot at the top-left corner on the package top face, +X points right (along 3.0 mm edge), +Y points backward/up (along 2.5 mm edge), and +Z points vertically up out of the top face.
  - Positive angular rates ωx, ωy, ωz follow the right-hand rule (counterclockwise around positive axes).

### fig_03: Typical Application Circuit: I3C/I2C-UI Mode (Figure 6) (`typical_application`)
![Typical Application Circuit: I3C/I2C-UI Mode (Figure 6)](../figures/fig_03_p10.png)
- **Summary**: Complete I2C/I3C host interface schematic including external pull-ups, decoupling capacitors, CS strapping, SA0 address selection, and reserved pin terminations.
  - CS (Pin 12) and RESV (Pin 10) are tied directly to VDDIO; RESV-NC (Pin 11) is explicitly left Float.
  - SDO/SA0 (Pin 1) selects 7-bit I2C/I3C address: VDDIO -> 0x6A, GND -> 0x6B.
  - External 2 kΩ–10 kΩ pull-up resistors to VDDIO on SCL (Pin 13) and SDA (Pin 14) for I2C; 100 nF decoupling capacitors on both VDD (Pin 8) and VDDIO (Pin 5) to GND (Pins 6 & 7).

### fig_04: Typical Application Circuits: 4-Wire & 3-Wire SPI-UI Modes (Figures 4 & 5) (`typical_application`)
![Typical Application Circuits: 4-Wire & 3-Wire SPI-UI Modes (Figures 4 & 5)](../figures/fig_04_p09.png)
- **Summary**: Reference host connections for 4-wire SPI (MISO/MOSI/SCK/CS) and 3-wire SPI (bidirectional SISO/SCK/CS) modes.
  - In 3-wire SPI mode (Fig. 5), SDO/SA0 (Pin 1) is explicitly left Float and SDA (Pin 14) operates as bidirectional SDIO.
  - Both SPI modes tie RESV (Pin 10) to VDDIO, leave RESV-NC (Pin 11) Float, and use 100 nF decoupling on VDD (Pin 8) and VDDIO (Pin 5).

### fig_05: Power-On Sequence When VDDIO and VDD Driven by Separate Power Lines (Figure 12) (`timing_diagram`)
![Power-On Sequence When VDDIO and VDD Driven by Separate Power Lines (Figure 12)](../figures/fig_05_p17.png)
- **Summary**: Power-up timing diagram showing mandatory VDDIO-before-VDD sequencing, minimum slew rate, startup delay, and initialization duration.
  - VDDdelay >= 0: VDDIO must cross the 1.1 V POR threshold before or simultaneously with VDD.
  - Both rails must ramp from 1.1 V to 1.71 V with slew rate > 95 V/s.
  - After VDD crosses 1.1 V, ~200 µs Startup Delay is followed by ~15 ms Initialization during which rails must be spike-free and no host writes may occur.


