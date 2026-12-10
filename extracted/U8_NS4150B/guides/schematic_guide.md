# NS4150B — Schematic Design Guide

Designator: `U8` | LCSC: `C189961` | Variant: `MSOP-8`

> [!WARNING]
> - **[datasheet_internal] Power supply pin naming (VCC vs VDD)**: p.2 §5 Pinout Diagram and Pin Table (Pin 6 named 'VCC') vs p.1 §4 Typical Application Circuit, p.2 §6 Abs Max, p.3 §7 Electrical Characteristics, p.6 §9.1 Block Diagram, and p.7 §9.8 Decoupling (supply pin/rail named 'VDD') → Retain canonical Pin 6 name 'VCC' from p.2 §5 Pinout Table and cross-reference 'VDD' as an alias; both refer to the single Pin 6 power supply.
> - **[datasheet_internal] Minimum recommended operating voltage (2.2 V vs 3.0 V)**: p.2 §6 极限工作参数 ('推荐工作电压' listed as 2.2 to 5.0) vs p.1 §1 特性 ('工作电压范围：3.0V～5.0V') and p.3 §7 电气特性 (VDD = 3.0 V min to 5.0 V max) → Follow the stricter, fully characterized 3.0 V to 5.0 V operating range from §1 and §7 for circuit design.
> - **[datasheet_internal] Quiescent supply current IDD at 3.6 V No Load (4 mA vs 3.0 mA)**: p.1 §1 特性 ('低静态电流：4mA（3.6V 电源、No load）') vs p.3 §7 电气特性 (IDD = 3.0 mA typ at VIN=0V, VDD=3.6V, No Load) → Use §7 Electrical Characteristics (3.0 mA typ) as primary spec and note 4 mA from §1 as a conservative budget value.
> - **[datasheet_internal] Maximum efficiency claim (88% vs 90%)**: p.1 §1 特性 and p.7 §9.6 效率 ('高达 88%' / '最高可达 88%') vs p.1 §3 说明, p.3 §7 电气特性 (90% typ at Po=0.6W, VDD=3.6V, RL=8Ω), and p.6 §9.1 ('高达 90%') → Typical efficiency reaches ~90% with an 8 Ω load (3.6 V, 0.6 W per §7) and ~88% with a 4 Ω load (consistent with p.4 characteristic curves).

## 1. Pinout & ERC Summary

- **Package**: `MSOP-8` | **Pin Count**: `8` | **Exposed Pad**: `False`
- **ERC Unused Pin Actions**:
  - `see_note`: 1(CTRL), 2(Bypass), 3(INP), 4(INN), 5(VoN), 8(VoP)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Supply Voltage (VDD) | VDD | -0.3 | 5.25 | V |  | p.2 §6 极限工作参数 |
| INP/INN/CTRL Pin Voltage | VIN | -0.3 | VDD+0.3 | V |  | p.2 §6 极限工作参数 |
| Storage Temperature | Tstg | -65 | 150 | °C |  | p.2 §6 极限工作参数 |
| ESD Withstand Voltage | VESD |  | ±4000 | V |  | p.2 §6 极限工作参数 |
| Junction Temperature | TJ |  | 150 | °C |  | p.2 §6 极限工作参数 |
| Recommended Operating Temperature | TA | -40 | 85 | °C | Listed in §6 table as recommended operating temperature | p.2 §6 极限工作参数 |
| Recommended Operating Voltage (per §6 table) | VDD(op) | 2.2 | 5.0 | V | Conflicts with §1 (p.1) and §7 (p.3) which specify 3.0 V to 5.0 V; use 3.0 V to 5.0 V for design | p.2 §6 极限工作参数 |
| Latch-up Current | ILU |  | ±150 | mA |  | p.2 §6 极限工作参数 |
| Soldering Temperature | Tsold |  | 220 | °C | Within 15 s (15 秒内) | p.2 §6 极限工作参数 |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VCC (VDD) | 3.0 | 4.8 | 5.0 | 5.25 |  | Place a 1 µF low-ESR ceramic capacitor (Cs) plus a 1 nF high-frequency bypass capacitor as close as possible to Pin 6 (VCC/VDD) and GND (p.1 §4, p.7 §9.8); add a ≥10 µF bulk capacitor for improved low-frequency noise filtering (p.7 §9.8). | p.3 §7 电气特性 |

**Power Sequence:**
- Built-in power-on/power-off pop-and-click noise suppression operates during power-up, power-down, wake-up, and shutdown transitions; typical start-up time Tst = 120 ms and minimum shutdown time Tsd = 80 ms. (p.3 §7 电气特性 & p.6 §9.3)
- Internal OCP (output short-circuit protection), OTP (over-temperature protection), and UVLO (under-voltage lockout) automatically shut down the IC during faults and auto-recover once the fault condition clears. (p.7 §9.7 保护电路)

## 4. Thermal Parameters

| Parameter | Symbol | Min | Typ | Max | Unit | Notes | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Junction-to-Case Thermal Resistance (MSOP-8) | θJC |  |  | 190 | °C/W | Tabulated under 热阻 in §6 (p.2) as θJC(MSOP-8) max 190 °C/W. | p.2 §6 极限工作参数 |

## 5. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Supply Voltage | VDD | T=25°C | 3.0 | 4.8 | 5.0 | V | p.3 §7 电气特性 |
| Quiescent Supply Current | IDD | VIN=0V, VDD=3.6V, No Load |  | 3.0 |  | mA | p.3 §7 电气特性 |
| Shutdown Leakage Current | ISD | VDD=3.6V, CTRL=0V |  | 0.1 | 10 | µA | p.3 §7 电气特性 |
| Output Offset Voltage | VOS | VIN=0V, VDD=3.0V to 5.25V |  | 5 | 20 | mV | p.3 §7 电气特性 |
| Modulation Frequency | fSW | VDD=3.0V to 5.25V |  | 400 |  | kHz | p.3 §7 电气特性 |
| Output Power (4 Ω, 1% THD) | PO | THD=1%, f=1kHz, VDD=5V, RL=4Ω |  | 2.0 |  | W | p.3 §7 电气特性 |
| Output Power (8 Ω, 1% THD) | PO | THD=1%, f=1kHz, VDD=5V, RL=8Ω |  | 1.3 |  | W | p.3 §7 电气特性 |
| Output Power (4 Ω, 10% THD) | PO | THD=10%, f=1kHz, VDD=5V, RL=4Ω |  | 2.8 |  | W | p.3 §7 电气特性 |
| Output Power (8 Ω, 10% THD) | PO | THD=10%, f=1kHz, VDD=5V, RL=8Ω |  | 1.7 |  | W | p.3 §7 电气特性 |
| Total Harmonic Distortion + Noise (8 Ω) | THD+N | VDD=3.6V, f=1kHz, RL=8Ω, Po=0.1W |  | 0.15 |  | % | p.3 §7 电气特性 |
| Total Harmonic Distortion + Noise (4 Ω) | THD+N | VDD=3.6V, f=1kHz, RL=4Ω, Po=0.5W |  | 0.10 |  | % | p.3 §7 电气特性 |
| Power Supply Rejection Ratio (217 Hz) | PSRR | f=217Hz |  | -80 |  | dB | p.3 §7 电气特性 |
| Power Supply Rejection Ratio (20 kHz) | PSRR | f=20kHz |  | -72 |  | dB | p.3 §7 电气特性 |
| Common Mode Rejection Ratio | CMRR | T=25°C, VDD=4.8V |  | -70 |  | dB | p.3 §7 电气特性 |
| Efficiency | η | Po=0.6W, f=1kHz, VDD=3.6V, RL=8Ω |  | 90 |  | % | p.3 §7 电气特性 |
| CTRL Input High Voltage | VIH |  | 1.2 |  | VDD | V | p.3 §7 电气特性 |
| CTRL Input Low Voltage | VIL |  | 0 |  | 0.2 | V | p.3 §7 电气特性 |
| Start-up Time | Tst |  |  | 120 |  | ms | p.3 §7 电气特性 |
| Shutdown Time | Tsd |  | 80 |  |  | ms | p.3 §7 电气特性 |

## 6. Design Formulas

- **Closed-Loop Voltage Gain (AVD)** (p.7 §9.9 增益设置和输入电阻): `AVD = 240 kΩ / Rin`
  - Constraints: Internal feedback resistor is integrated at 240 kΩ. Rin is the external series input resistor connected to both INP and INN (matched pair recommended for high CMRR).
  - Example: With typical Rin = 30 kΩ (p.1 §4), AVD = 240 kΩ / 30 kΩ = 8 V/V (18.1 dB).
- **Input High-Pass Filter Cutoff Frequency (fc)** (p.8 §9.10 输入滤波器): `fc = 1 / (2 × π × Rin × Cin)`
  - Constraints: Cin is the external DC-blocking input capacitor in series with Rin on INP and INN. Speakers typically cannot reproduce <100–150 Hz; excessively large Cin increases feedback settling delay and causes turn-on/switching POP noise, so choose smaller Cin to minimize POP noise.
  - Example: With typical Rin = 30 kΩ and Cin = 0.1 µF (p.1 §4), fc = 1 / (2π × 30 kΩ × 0.1 µF) ≈ 53 Hz.

## 7. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| Cs (Primary Supply Decoupling Capacitor) | 1 µF ceramic (low ESR) | X5R/X7R, ≥10 V rating, 0402/0603 | VCC, GND | Ensures high efficiency, optimal THD+N, and fast high-frequency transient response on the Class-D power stage. | p.7 p.1 §4 & p.7 §9.8 电源去耦电容 |
| C_HF (High-Frequency Supply Bypass Capacitor) | 1 nF ceramic | C0G/X7R, ≥10 V rating, 0402 | VCC, GND | High-frequency switching noise decoupling in parallel with the 1 µF capacitor on Pin 6. | p.1 §4 典型应用电路 |
| C_BULK (Optional Bulk Supply Capacitor) | ≥10 µF | X5R ceramic or electrolytic, ≥10 V rating | VCC, GND | Optional bulk energy storage and improved low-frequency power-supply noise filtering. | p.7 §9.8 电源去耦电容 |
| Cbyp (Internal Common-Mode Bypass Capacitor) | 1 µF ceramic | X5R/X7R, ≥6.3 V rating, 0402/0603 | Bypass, GND | Decouples the internal mid-supply common-mode bias reference for PSRR and pop-click suppression. | p.2 p.1 §4, p.2 §5 & p.6 §9.1 |
| Cin_P (Positive Audio Input Coupling Capacitor) | 0.1 µF (typical) | X7R/C0G ceramic, ≥10 V | INP | DC-blocking capacitor forming input high-pass filter with Rin_P. | p.1 §4, p.6 §9.1 & p.8 §9.10 |
| Rin_P (Positive Audio Input Gain Resistor) | 30 kΩ (typical for AVD = 8 V/V) | 1% thin/thick film resistor | INP | Sets closed-loop voltage gain together with internal 240 kΩ feedback resistor. | p.7 p.1 §4, p.7 §9.9 & p.8 §9.10 |
| Cin_N (Negative Audio Input Coupling Capacitor) | 0.1 µF (matched to Cin_P) | X7R/C0G ceramic, ≥10 V | INN, GND | DC-blocking capacitor on INN (connected to negative audio input for differential drive, or to GND for single-ended drive). | p.8 p.1 §4, p.6 §9.1 & p.8 §9.10 |
| Rin_N (Negative Audio Input Gain Resistor) | 30 kΩ (matched to Rin_P) | 1% resistor matched to Rin_P | INN | Balanced inverting input resistor matching Rin_P in both differential and single-ended configurations. | p.8 p.1 §4, p.7 §9.9 & p.8 §9.10 |
| R_CTRL (CTRL Pull-Up / Mode Control Resistor) | Pull-up resistor to VCC (value unspecified in datasheet; or drive directly via MCU GPIO) | 0402/0603 resistor if hard-enabled | CTRL, VCC | Sets CTRL HIGH (≥1.2 V to VDD) to enable active Class-D mode, with switch or MCU GPIO pulling LOW (≤0.2 V) for Shutdown. | p.1 §4 & p.7 §9.5 |
| FB_P, FB_N (Optional Output EMI Ferrite Beads) | Ferrite chip beads (optional; recommended for speaker cable >60 cm or EMI-sensitive layouts) | Low DCR, rated ≥1.5 A DC current | VoP, VoN | Suppresses high-frequency Class-D radiated EMI on long speaker leads. | p.8 p.6 §9.1 & p.8 §9.11 磁珠与电容 |
| C_EMI_P, C_EMI_N (Optional Output EMI Capacitors) | 1 nF each (paired with FB_P and FB_N) | C0G/X7R, ≥16 V ceramic | VoP, VoN, GND | Forms RC/LC high-frequency EMI filter after the optional output ferrite beads to GND. | p.8 p.6 §9.1 & p.8 §9.11 磁珠与电容 |

## 8. Interfaces & Bus Configuration

### CTRL Enable / Shutdown Control (p.7 p.3 §7 & p.7 §9.5 CTRL 引脚设置)
- **Signals**: `CTRL`
- **Logic Voltage**: VIH = 1.2 V to VDD (Open/Active); VIL = 0 V to 0.2 V (Shutdown); compatible with 1.8 V / 3.3 V / 5 V MCUs when VDD ≥ logic high
- **Address / ID**: H = Open (Class-D active); L = Shutdown (0.1 µA typ)
- **Pull-up / Termination**: External pull-up to VCC/VDD shown in p.1 §4 when controlled by a grounded switch; or drive directly from MCU GPIO with pull-down if default-off is required.
- **Timing**: Start-up time Tst = 120 ms typ (p.3 §7)
- **Timing**: Shutdown time Tsd = 80 ms min (p.3 §7)

### Analog Audio Input & Filterless Class-D BTL Output (p.8 p.1 §4, p.6 §9.1 & p.8 §9.10–9.11)
- **Signals**: `INP, INN, VoP, VoN`
- **Logic Voltage**: Analog AC-coupled input (-0.3 V to VDD+0.3 V abs max); BTL PWM output switching at 400 kHz typ
- **Max Rate**: 400 kHz PWM modulation
- **Address / ID**: Supports differential input (INP/INN driven out-of-phase via matched Cin/Rin) or single-ended input (INN AC-grounded via matched Cin/Rin)
- **Pull-up / Termination**: Series Cin (typ 0.1 µF) + Rin (typ 30 kΩ) on both INP and INN; BTL speaker load 4 Ω or 8 Ω across VoP and VoN


## 9. Strapping, Boot & Unused Pins

- **Strapping/Boot**: CTRL (Pin 1) controls chip enable: HIGH (1.2 V to VDD) = Open (Class-D active), LOW (0 V to 0.2 V) = Shutdown. Never exceed VDD+0.3 V on CTRL. (p.7 p.3 §7 & p.7 §9.5 CTRL 引脚设置)
- **Unused Pin**: When driving single-ended audio into INP, INN MUST NOT be left floating—connect INN to GND through a matching DC-blocking capacitor Cin and resistor Rin (identical to INP) to preserve bias symmetry and CMRR. (p.8 p.1 §4 & p.8 §9.10 输入滤波器)
- **Unused Pin**: CTRL (Pin 1) must not be left floating; tie to VCC/VDD via pull-up resistor or drive actively with an MCU GPIO. (p.7 p.1 §4 & p.7 §9.5 CTRL 引脚设置)

## 10. Schematic Design Rules

- **[MUST] BTL Output Wiring (Never Ground VoP/VoN)** (p.2 §5 & p.1 §4): VoP (Pin 8) and VoN (Pin 5) form a Bridge-Tied Load (BTL) Class-D output. Connect the speaker exclusively between VoP and VoN; NEVER connect either output pin to GND.
- **[MUST] Supply Voltage Operating Window** (p.3 p.2 §6 & p.3 §7): Operate VCC/VDD strictly within 3.0 V to 5.0 V (abs max 5.25 V). Do not rely on the contradictory 2.2 V minimum listed in §6 (p.2), as §1 and §7 electrical characteristics are specified from 3.0 V to 5.0 V.
- **[MUST] Bypass Capacitor Mandatory** (p.2 §5 管脚配置): Connect a 1 µF ceramic capacitor from Bypass (Pin 2) to GND for internal common-mode reference stability and pop-click suppression.
- **[RECOMMENDED] Gain & Input Coupling Sizing** (p.7 §9.9 & p.8 §9.10): Match Cin and Rin on both INP and INN (typical 0.1 µF and 30 kΩ for AVD = 8 V/V and fc ≈ 53 Hz). Keep Cin small rather than oversized to avoid turn-on/switching POP noise caused by feedback settling delay.
- **[RECOMMENDED] Optional Output EMI Filter** (p.8 §9.11 磁珠与电容): No LC output filter is required for speaker cables ≤60 cm (passes FCC Part 15 Class B). If speaker wiring exceeds 60 cm or is routed near EMI-sensitive circuits (e.g., Wi-Fi/BLE antenna, analog mic), add series ferrite beads and 1 nF shunt capacitors to GND on VoP and VoN.
- **[WARNING] CTRL Voltage Must Not Exceed VDD+0.3 V** (p.2 §6 极限工作参数): Ensure CTRL logic HIGH never exceeds VDD+0.3 V (for example, do not drive CTRL with 5 V logic when NS4150B is powered from a 3.3 V or 3.6 V rail).

## 11. Reference Figures

### fig_01: MSOP-8 Pinout Diagram (`pinout_diagram`)
![MSOP-8 Pinout Diagram](../figures/fig_01_p02.png)
- **Summary**: Top-view MSOP-8 pinout diagram for NS4150B showing Pin 1 circle and top notch with 8 pins numbered counter-clockwise.
  - Left side (top to bottom): 1=CTRL, 2=Bypass, 3=INP, 4=INN.
  - Right side (bottom to top): 5=VoN, 6=VCC, 7=GND, 8=VoP.
  - Pin 6 is labeled VCC here, whereas schematics and electrical tables label the supply VDD.
  - No exposed thermal pad is shown.

### fig_02: Typical Application Circuit (`typical_application`)
![Typical Application Circuit](../figures/fig_02_p01.png)
- **Summary**: Reference single-ended input, filterless Class-D BTL speaker application schematic for NS4150B.
  - Power rail VDD decoupled with parallel 1 µF and 1 nF capacitors to GND.
  - Single-ended input on INP via 0.1 µF + 30 kΩ; INN AC-coupled to GND via matching 0.1 µF + 30 kΩ.
  - Bypass pin connected to GND via 1 µF capacitor; CTRL pulled up to VDD via resistor with grounded shutdown switch.
  - VON and VOP drive speaker directly in filterless BTL configuration.

### fig_03: Functional Block Diagram (`block_diagram`)
![Functional Block Diagram](../figures/fig_03_p06.png)
- **Summary**: Internal architecture of NS4150B showing Input Buffer, Class-D Modulator, Output Stage, Bias, Oscillator, and OCP/OTP/UVLO protection blocks.
  - CTRL directly gates the Class-D Modulator.
  - Internal Bias block connects bidirectionally to Bypass pin (Cbyp = 1 µF).
  - Includes integrated Oscillator, Over-Current Protection (OCP), Over-Temperature Protection (OTP), and Under-Voltage Lockout (UVLO).
  - Output stage illustrates optional Ferrite Chip Bead + 1 nF capacitor EMI filter on VOP and VON.

### fig_04: Differential and Single-Ended Input Configurations (`typical_application`)
![Differential and Single-Ended Input Configurations](../figures/fig_04_p08.png)
- **Summary**: Comparison of differential input (left) and single-ended input (right) RC coupling networks connected to INP and INN.
  - Both configurations require matched Cin and Rin in series with INP and INN.
  - In single-ended mode, the INN side of Cin is tied to GND rather than leaving INN floating.
  - Input high-pass cutoff is fc = 1 / (2π × Rin × Cin).

### fig_05: Optional Ferrite Bead and Capacitor Output EMI Filter (`typical_application`)
![Optional Ferrite Bead and Capacitor Output EMI Filter](../figures/fig_05_p08.png)
- **Summary**: Recommended optional ferrite bead plus 1 nF shunt capacitor EMI filter on VOP and VON for long speaker cables (>60 cm) or EMI-sensitive layouts.
  - Each output line (VOP, VON) has a series ferrite bead followed by a 1 nF capacitor to GND before the speaker.
  - Text specifies beads and capacitors must be placed as close as possible to the IC.
  - Not required for speaker wires ≤60 cm to meet FCC Part 15 Class B.


