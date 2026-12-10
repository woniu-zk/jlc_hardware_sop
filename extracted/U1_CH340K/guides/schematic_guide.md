# CH340K — Schematic Design Guide

Designator: `U1` | LCSC: `C968586` | Variant: `CH340K`

> [!WARNING]
> - **[bom_vs_datasheet] Package designation (ESOP-10 vs ESSOP-10)**: BOM role_hint: 'USB 转串口烧录/调试芯片 (ESOP-10)' vs Datasheet p.1 §2 & p.2 §3 Package Table: 'ESSOP-10' (body width 3.9mm / 150mil, pin pitch 1.00mm / 39mil, '带底板的窄距 10 脚贴片') → Follow datasheet package ESSOP-10 (1.00mm pitch, 3.9mm body width, exposed bottom pad 0# GND); verify EasyEDA Pro / LCSC C968586 footprint uses 1.00mm pitch (NOT 1.27mm standard ESOP pitch).
> - **Missing Source (`marking_code`)**: Datasheet CH340DS1 (v3D) does not specify top-side package laser marking code for CH340K.
> - **Missing Source (`thermal_parameters`)**: Datasheet CH340DS1 (v3D) does not publish thermal resistance parameters (RθJA, RθJC) or maximum junction temperature TJmax for CH340K.

## 1. Pinout & ERC Summary

- **Package**: `ESSOP-10` | **Pin Count**: `11` | **Exposed Pad**: `True`
- **ERC Unused Pin Actions**:
  - `mark_nc_x`: 4(DTR#), 5(CTS#), 6(RTS#), 8(TXD), 9(RXD)
  - `see_note`: 0(GND)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Operating ambient temperature | TA | -20 | 70 | °C | CH340C/N/K/E/X/B | p.5 §6.1 Absolute Maximum Ratings (CH340C/N/K/E/X/B) |
| Storage ambient temperature | TS | -55 | 125 | °C |  | p.5 §6.1 Absolute Maximum Ratings |
| Supply voltage | VCC | -0.5 | 6.0 | V | VCC to supply, GND to ground | p.5 §6.1 Absolute Maximum Ratings |
| Input or output pin voltage | VIO | -0.5 | VCC+0.5 | V |  | p.5 §6.1 Absolute Maximum Ratings |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VCC (5V Supply Mode) | 4.0 | 5 | 5.3 | 6.0 | 20 mA | Connect 0.1µF decoupling capacitor from VCC (Pin 7) to GND close to IC; V3 (Pin 10) MUST NOT connect to VCC and requires its own 0.1µF decoupling capacitor to GND (p.2 §4, p.5 §6.2, p.6 §7.1). | p.5 §6.2 5V Electrical Parameters; p.2 §4 |
| VCC = V3 (3.3V Supply Mode) | 3.1 | 3.3 | 3.6 | 6.0 | 12 mA | Short V3 (Pin 10) directly to VCC (Pin 7) and connect to external 3.3V supply with 0.1µF decoupling capacitor; connected external circuits must not exceed 3.3V (p.2 §4, p.3 §5.1, p.5 §6.3). | p.5 §6.3 3.3V Electrical Parameters (CH340C/N/K/E/X/B); p.3 §5.1 |

**Power Sequence:**
- Internal power-on reset (POR) circuit resets CH340K when VCC crosses VR (2.4-2.8V, typ 2.6V) with reset pulse duration TPR = 20-50ms (typ 35ms). (p.3 §5.1; p.6 §6.4)
- In dual-supply systems (CH340K on USB VBUS, MCU on separate VDD 1.8V-5V), CH340K built-in diodes on RXD/TXD/RTS# prevent inward current backflow when CH340K is unpowered and limit outward leakage to <=150µA when MCU is unpowered. (p.9 §7.8)

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Operating supply current (5V) | ICC | TA=25°C, VCC=5V, CH340G/C/N/K/E/X/T/R |  | 7 | 20 | mA | p.5 §6.2 5V Electrical Parameters |
| USB suspend supply current (5V) | ISLP | TA=25°C, VCC=5V, CH340G/K/T/R/B |  | 0.09 | 0.2 | mA | p.5 §6.2 5V Electrical Parameters |
| Input low voltage (5V) | VIL | TA=25°C, VCC=5V | 0 |  | 0.9 | V | p.5 §6.2 5V Electrical Parameters |
| Input high voltage (5V) | VIH | TA=25°C, VCC=5V | 2.3 |  | VCC | V | p.5 §6.2 5V Electrical Parameters |
| Output low voltage (5V) | VOL | TA=25°C, VCC=5V, 6mA sink current |  |  | 0.5 | V | p.5 §6.2 5V Electrical Parameters |
| Output high voltage (5V) | VOH | TA=25°C, VCC=5V, 2mA source (100µA during reset) | VCC-0.6 |  |  | V | p.5 §6.2 5V Electrical Parameters |
| Input current with internal pull-up (5V) | IUP | TA=25°C, VCC=5V | 3 | 150 | 300 | µA | p.5 §6.2 5V Electrical Parameters |
| Input current with internal pull-down (5V) | IDN | TA=25°C, VCC=5V | -40 | -100 | -300 | µA | p.5 §6.2 5V Electrical Parameters |
| Power-on reset threshold voltage (5V) | VR | TA=25°C, VCC=5V | 2.4 | 2.6 | 2.8 | V | p.5 §6.2 5V Electrical Parameters |
| Operating supply current (3.3V) | ICC | TA=25°C, VCC=V3=3.3V, CH340G/C/N/K/E/X/T/R |  | 4 | 12 | mA | p.5 §6.3 3.3V Electrical Parameters |
| USB suspend supply current (3.3V) | ISLP | TA=25°C, VCC=V3=3.3V, CH340G/K/T/R/B |  | 0.08 | 0.2 | mA | p.5 §6.3 3.3V Electrical Parameters |
| Input low voltage (3.3V) | VIL | TA=25°C, VCC=V3=3.3V | 0 |  | 0.8 | V | p.5 §6.3 3.3V Electrical Parameters |
| Input high voltage (3.3V) | VIH | TA=25°C, VCC=V3=3.3V | 1.9 |  | VCC | V | p.5 §6.3 3.3V Electrical Parameters |
| Output low voltage (3.3V) | VOL | TA=25°C, VCC=V3=3.3V, 4mA sink current |  |  | 0.5 | V | p.5 §6.3 3.3V Electrical Parameters |
| Output high voltage (3.3V) | VOH | TA=25°C, VCC=V3=3.3V, 2mA source (40µA during reset) | VCC-0.6 |  |  | V | p.5 §6.3 3.3V Electrical Parameters |
| Input current with internal pull-up (3.3V) | IUP | TA=25°C, VCC=V3=3.3V | 3 | 70 | 200 | µA | p.5 §6.3 3.3V Electrical Parameters |
| Input current with internal pull-down (3.3V) | IDN | TA=25°C, VCC=V3=3.3V | -30 | -70 | -200 | µA | p.5 §6.3 3.3V Electrical Parameters |
| Power-on reset threshold voltage (3.3V) | VR | TA=25°C, VCC=V3=3.3V | 2.4 | 2.6 | 2.8 | V | p.5 §6.3 3.3V Electrical Parameters |
| Internal clock error (-5°C to 55°C) | FD | TA=-5°C to 55°C, CH340C/N/K/E/X/B (affects baud rate proportionally) | -1.2 | ±0.8 | +1.2 | % | p.6 §6.4 Timing Parameters |
| Internal clock error (-25°C to 75°C) | FD | TA=-25°C to 75°C, CH340C/N/K/E/X/B (affects baud rate proportionally) | -1.8 | ±1.0 | +1.8 | % | p.6 §6.4 Timing Parameters |
| Power-on reset time | TPR | TA=25°C, VCC=5V or 3.3V | 20 | 35 | 50 | ms | p.6 §6.4 Timing Parameters |
| Outward current backflow to unpowered MCU | I_backflow_out | CH340K powered, MCU unpowered, via RXD/TXD/RTS# internal diodes & weak pull-up |  |  | 150 | µA | p.9 §7.8 Dual-Supply CH340K Application |
| Internal weak pull-up resistance on RXD/TXD/RTS# | R_PU_weak | CH340K RXD, TXD, RTS# pins |  | 75 |  | kΩ | p.9 §7.8 Dual-Supply CH340K Application |

## 5. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| VCC Decoupling Capacitor (C39 / C44 / C9) | 0.1µF ceramic | 0402/0603 X7R/X5R >=10V | VCC, GND | External power supply decoupling for VCC (Pin 7). | p.2 §4 Pin Table; p.6 §7.1; p.9 §7.8 |
| V3 Decoupling Capacitor (C38 / C45 / C8) | 0.1µF ceramic (required in 5V mode; short V3 to VCC in 3.3V mode) | 0402/0603 X7R/X5R >=10V | V3, GND | Decouples internal 3.3V LDO node when VCC is powered from 5V. | p.2 §4 Pin Table; p.3 §5.1; p.6 §7.1; p.9 §7.8 |
| MCU RXD Pull-up Resistor (optional, for >120kbps) | 2kΩ-22kΩ to MCU VDD (if MCU RXD lacks internal pull-up) | 0402/0603 resistor | TXD | Strengthens rising edge on CH340K TXD -> MCU RXD above 120kbps due to CH340K ~75kΩ weak high-level pull-up. | p.9 §7.8 |
| Zero-Backflow Isolation Components (D6, D7, Q5, optional) | Schottky diodes BAS70 / BAT54 / B0520 (D6 on TXD, optional D7 on RTS#); small-capacitance NMOS 2SK3018 / 1012 (Q5 on RXD) | SOT-23 / SOD-323 low-capacitance | TXD, RXD, RTS# | Eliminates residual <=150µA outward current backflow from powered CH340K to unpowered MCU in dual-supply systems. | p.9 p.8-9 §7.7 & §7.8 |
| DTR# USB High-Current Config Pull-down (optional) | 4.7kΩ pull-down to GND | 0402/0603 resistor | DTR#, GND | Configures CH340K before USB enumeration to request higher bus current via USB configuration descriptor. | p.3 §5.1 |

## 6. Interfaces & Bus Configuration

### USB 2.0 Full-Speed Device (p.2 p.1 §2; p.2 §3 note & §4; p.3 §5.1)
- **Signals**: `UD+, UD-`
- **Logic Voltage**: 3.3V USB differential (internal LDO from 5V VCC, or external 3.3V VCC=V3)
- **Max Rate**: 12 Mbps (USB 2.0 Full-Speed)
- **Address / ID**: Default WCH USB VID=1A86H, PID=7523H (CH340K has no internal EEPROM; uses CH341 VCP driver)
- **Pull-up / Termination**: USB pull-up resistor and USB 2.0 transceiver fully integrated; do NOT add external series resistors on UD+/UD- (p.2 note & §4, p.3 §5.1).
- **Timing**: Automatic USB suspend supported (ISLP typ 0.09mA @5V / 0.08mA @3.3V, p.5 §6.2-6.3)

### Asynchronous UART + MODEM Control (p.4 §5.4; p.6 §6.4; p.9 §7.8)
- **Signals**: `TXD, RXD, RTS#, DTR#, CTS#`
- **Logic Voltage**: VCC (5V or 3.3V); dual-supply MCU VDD 1.8V-5V supported on RXD/TXD/RTS# (p.9 §7.8)
- **Max Rate**: 50 bps to 2 Mbps (for >=1Mbps simplex or >=500kbps duplex WCH recommends CH343 with hardware flow control, p.4 §5.4)
- **Pull-up / Termination**: RXD/TXD/RTS# have built-in anti-backflow diodes and ~75kΩ weak pull-up; CTS# has built-in pull-up; DTR# is push-pull. Enable MCU RXD pull-up or add 2kΩ-22kΩ pull-up for >120kbps (p.9 §7.8).
- **Timing**: 1 low start bit, 5/6/7/8 data bits, 1 or 2 high stop bits; odd/even/mark/space parity (p.4 §5.4)
- **Timing**: RX baud rate tolerance ~2%; CH340K TX baud rate error <1.8% (internal clock tolerance ±0.8% typ / ±1.2% max at -5°C~55°C; ±1.0% typ / ±1.8% max at -25°C~75°C, p.4 §5.4 & p.6 §6.4)


## 7. Strapping, Boot & Unused Pins

- **Strapping/Boot**: DTR# (Pin 4) acts as a configuration input before USB enumeration completes: an optional 4.7kΩ pull-down to GND sets a default low level to request higher USB bus power current via the configuration descriptor. (p.3 §5.1)
- **Strapping/Boot**: Unlike CH340X (Pin 6 TNOW) and batch-4xx CH340C (Pin 8 OUT#), CH340K does NOT have the 4.7kΩ open-drain DTR enhanced mode; CH340K has dedicated standard push-pull DTR# (Pin 4) and diode-protected RTS# (Pin 6). (p.4 §5.3; p.9 §7.8)
- **Unused Pin**: All unused CH340K I/O pins (DTR#, CTS#, RTS#, TXD, RXD) may be left floating (mark with EasyEDA Pro NC X flag). (p.3 §4 note; p.6 §7.1)
- **Unused Pin**: Exposed bottom pad Pin 0 (GND) is optional (connect to GND or leave floating per PCB routing convenience); Pin 3 (GND) MUST be connected to USB GND. (p.2 §3 note; p.9 §7.8)

## 8. Schematic Design Rules

- **[MUST] No External Crystal** (p.3 p.1 §2; p.2 §3 note; p.3 §5.1; p.6 §7.1): CH340K integrates its own internal clock generator and has no XI/XO pins; do NOT place an external 12MHz crystal or oscillation capacitors.
- **[MUST] V3 Pin Power Configuration (5V vs 3.3V)** (p.3 p.2 §4; p.3 §5.1; p.5 §6.2-6.3): For 5V supply (VCC=4.0-5.3V), connect a 0.1µF decoupling capacitor from V3 (Pin 10) to GND and NEVER short V3 to 5V VCC. For 3.3V supply (VCC=3.1-3.6V), short V3 (Pin 10) directly to VCC (Pin 7) and ensure connected I/O circuits do not exceed 3.3V.
- **[MUST] USB Differential Lines (No Series Resistors)** (p.2 §3 note & §4 Pin Table; p.3 §5.1): Connect UD+ (Pin 1) and UD- (Pin 2) directly to USB D+ and D- without external series resistors; USB 2.0 termination and pull-up resistor are fully integrated.
- **[MUST] Mandatory Pin 3 GND vs Optional Pin 0 Pad** (p.2 §3 note; p.9 §7.8): Pin 3 (GND) MUST be connected directly to USB bus GND; bottom exposed pad Pin 0 (GND) is optional.
- **[WARNING] Dual-Supply Anti-Backflow & DTR#/CTS# Caution** (p.9 §7.8): Only RXD (Pin 9), TXD (Pin 8), and RTS# (Pin 6) have built-in anti-backflow diodes. DTR# (Pin 4, push-pull) and CTS# (Pin 5) lack anti-backflow diodes and should NOT be directly connected to an independently powered MCU without isolation.
- **[RECOMMENDED] High Baud Rate (>120kbps) Pull-up on MCU RXD** (p.9 §7.8): Because CH340K TXD uses a ~75kΩ weak pull-up, enable the MCU RXD internal pull-up or add an external 2kΩ-22kΩ pull-up resistor to MCU VDD when operating above 120kbps.

## 9. Reference Figures

### fig_01: CH340K (ESSOP-10) Pinout Diagram (`pinout_diagram`)
![CH340K (ESSOP-10) Pinout Diagram](../figures/fig_01_p01.png)
- **Summary**: Top-view pinout diagram of CH340K (ESSOP-10) showing Pins 1-10 plus Pin 0 bottom exposed GND pad.
  - Left side top-to-bottom: 0=GND (exposed bottom pad), 1=UD+, 2=UD-, 3=GND (mandatory), 4=DTR#, 5=CTS#.
  - Right side bottom-to-top: 6=RTS#, 7=VCC, 8=TXD, 9=RXD, 10=V3.
  - No XI/XO crystal pins (built-in internal clock generator).

### fig_02: CH340K Dual-Supply MCU UART Circuit (Inward Anti-Backflow) (`typical_application`)
![CH340K Dual-Supply MCU UART Circuit (Inward Anti-Backflow)](../figures/fig_02_p09.png)
- **Summary**: Section 7.8 reference schematic showing CH340K (U10) powered by USB VBUS (5V) interfacing with an independently powered MCU (U11, VDD 1.8V-5V).
  - Explicitly illustrates CH340K internal anti-backflow diodes on RXD (Pin 9), TXD (Pin 8), and RTS# (Pin 6).
  - Shows 0.1µF decoupling capacitor C38 on V3 (Pin 10) and C39 on VCC (Pin 7) for 5V VBUS operation.
  - Shows Pin 0 (optional GND pad) tied with Pin 3 (mandatory GND) to USB GND, direct UD+/UD- connections without series resistors, and DTR# (Pin 4) / CTS# (Pin 5) unconnected to MCU.

### fig_03: CH340K Dual-Supply MCU Circuit (Bidirectional Anti-Backflow) (`typical_application`)
![CH340K Dual-Supply MCU Circuit (Bidirectional Anti-Backflow)](../figures/fig_03_p08.png)
- **Summary**: Section 7.7 reference schematic adding external NMOS Q5 (2SK3018/1012) on RXD and Schottky diodes D6/D7 (B0520/BAS70) on TXD/RTS# for complete bidirectional zero-backflow isolation.
  - Eliminates residual <=150µA outward backflow from powered CH340K to unpowered MCU.
  - Q5 gate tied to MCU VDD, source to MCU TXD, drain to CH340K RXD (Pin 9); D6 cathode to CH340K TXD (Pin 8); optional D7 cathode to CH340K RTS# (Pin 6).
  - C45 (0.1µF) decouples V3 (Pin 10); C44 (0.1µF) decouples VCC (Pin 7).

### fig_04: CH340K DTR# Power Switch Control Options (`typical_application`)
![CH340K DTR# Power Switch Control Options](../figures/fig_04_p10.png)
- **Summary**: Section 7.8 (continued on p.10) four optional circuits using CH340K push-pull DTR# (Pin 4) to control VCC-to-VDD power switching.
  - Simplified options: T4 (8050 NPN emitter follower) or Q1 (2312 low-Vth NMOS + optional D10 B0520), yielding VDD ≈ VCC-0.8V at <=200mA.
  - Full low-drop options: T5 (9013) + R31 (2kΩ) driving T6 (8550 PNP), or Q2 (2302 NMOS) + R32 (47kΩ) driving back-to-back PMOS Q4/Q3 (2301).


