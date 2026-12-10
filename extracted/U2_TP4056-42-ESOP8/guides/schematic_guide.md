# TP4056-42-ESOP8 — Schematic Design Guide

Designator: `U2` | LCSC: `C16581` | Variant: `TP4056-42-ESOP8`

> [!WARNING]
> - **[datasheet_internal] Pin numbering error in p.12 Fig. 6 (USB + AC adapter dual-input circuit)**: p.3 封装/订购信息, p.6 引脚功能, p.7 方框图, p.15 典型应用 (Pin 2=PROG, Pin 3=GND, Pin 4=VCC, Pin 5=BAT) vs p.12 图6 (labels BAT as Pin 3 and PROG as Pin 5) → Follow the official ESOP-8 pinout on p.3, p.6, p.7, and p.15 (Pin 2=PROG, Pin 3=GND, Pin 4=VCC, Pin 5=BAT). Page 12 Fig. 6 contains a diagram labeling error inherited from a 5-pin SOT-23 charger reference.
> - **[datasheet_internal] R_PROG = 1.2kΩ charging current (1000mA vs 900mA) and p.16 1300mA exceeding 1200mA abs max**: p.4 电特性 (RPROG=1.2kΩ → IBAT min 950 / typ 1000 / max 1050 mA) and p.8 formula R_PROG = 1200 / I_BAT (±10%) vs p.8 lookup table (RPROG=1.2kΩ → 900mA, 1.1kΩ → 1000mA) and p.16 Demo Board (RPROG=1kΩ → 1300mA, exceeding p.2 abs max 1200mA BAT pin current) → Use R_PROG = 1200 / I_BAT (±10%) and p.4 Electrical Characteristics as primary spec (1.2kΩ for nominal 1A; p.8 table reflects typical empirical derating to ~900mA). Never use R_PROG < 1.1kΩ or allow continuous I_BAT > 1000mA (abs max 1200mA on p.2).
> - **Missing Source (`ce_logic_thresholds`)**: Datasheet states CE (Pin 8) is TTL/CMOS compatible with a Schmitt trigger (p.6, p.7) and abs max -0.3V to 10V (p.2), but omits exact V_IH and V_IL voltage thresholds in the Electrical Characteristics table.
> - **Missing Source (`jedec_thermal_resistance_table`)**: No formal JEDEC θJA / θJC package thermal resistance table is given; only illustrative values (150°C/W p.10, 125°C/W p.11, 130°C/W p.2 plot) appear in application examples.

## 1. Pinout & ERC Summary

- **Package**: `ESOP-8 (Exposed Thermal Pad)` | **Pin Count**: `9` | **Exposed Pad**: `True`
- **ERC Unused Pin Actions**:
  - `tie_to_vdd`: 8(CE)
  - `tie_to_gnd`: 1(TEMP), 6(STDBY), 7(CHRG), EP(EP)
  - `see_note`: 2(PROG)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 输入电源电压 (VCC) | VCC | -0.3 | 8 | V |  | p.2 绝对最大额定值 |
| PROG 引脚电压 | VPROG | -0.3 | VCC+0.3 | V |  | p.2 绝对最大额定值 |
| BAT 引脚电压 | VBAT | -0.3 | 7 | V |  | p.2 绝对最大额定值 |
| /CHRG 引脚电压 | V_CHRG | -0.3 | 10 | V |  | p.2 绝对最大额定值 |
| /STDBY 引脚电压 | V_STDBY | -0.3 | 10 | V |  | p.2 绝对最大额定值 |
| TEMP 引脚电压 | VTEMP | -0.3 | 10 | V |  | p.2 绝对最大额定值 |
| CE 引脚电压 | VCE | -0.3 | 10 | V |  | p.2 绝对最大额定值 |
| BAT 短路持续时间 |  |  | 连续 | continuous |  | p.2 绝对最大额定值 |
| BAT 引脚电流 | IBAT |  | 1200 | mA |  | p.2 绝对最大额定值 |
| PROG 引脚电流 | IPROG |  | 1200 | µA |  | p.2 绝对最大额定值 |
| 最大结温 | TJmax |  | 145 | °C |  | p.2 绝对最大额定值 |
| 工作环境温度范围 | TA | -40 | 85 | °C |  | p.2 绝对最大额定值 |
| 贮存温度范围 | Tstg | -65 | 125 | °C |  | p.2 绝对最大额定值 |
| 引脚温度 (焊接时间 10 秒) | Tlead |  | 260 | °C | 焊接时间 10 秒 | p.2 绝对最大额定值 |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VCC (输入电源) | 4.0V | 5V | 8.0V | 8.0V | 1000mA | 10µF + 0.1µF ceramic capacitor close to VCC pin (p.3, p.16); optional 0.2–0.5Ω series thermal dissipation resistor for >700mA charging (p.16); optional 1.5Ω series resistor with X5R MLCC to damp hot-plug transients (p.11). | p.4 电特性, p.3 典型应用, p.16 使用注意事项 |
| BAT (单节锂电池输出) | 4.158V | 4.2V | 4.242V |  | 1000mA | 10µF + 0.1µF ceramic capacitor placed close to BAT pin (p.3, p.16); connect battery directly without series ammeter. | p.4 电特性, p.3 典型应用, p.16 使用注意事项 |

**Power Sequence:**
- Charging starts only when VCC > VUV (3.7V typ), VCC - VBAT > VASD (100mV typ rising), CE is High, R_PROG is connected, and TEMP is within 45%–80% VCC (or tied to GND). Soft-start ramps charge current from 0 to full programmed I_BAT in ~20µs. (p.7 工作原理, p.9 欠压闭锁, p.10 图1)
- Charge cycle progression: Trickle charge (1/10 I_BAT when V_BAT < 2.9V) → Constant Current (I_BAT when V_BAT > 2.9V) → Constant Voltage (4.2V) → Charge Termination (when I_BAT < 1/10 I_BAT for > t_TERM 1.8ms typ) → Auto-Recharge when V_BAT drops below 4.05V (ΔV_RECHRG = 150mV typ) for > t_RECHARGE 1.8ms typ. (p.10 p.7 工作原理, p.8 充电终止, p.10 图1)

## 4. Thermal Parameters

| Parameter | Symbol | Min | Typ | Max | Unit | Notes | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 限定温度模式中的结温 (热调节门限) | TLIM |  | 145 |  | °C |  | p.4 电特性 |
| 热反馈限流区间 | T_FOLD | 140 |  | 150 | °C |  | p.8 热限制 |
| 示例结到环境热阻 (计算假设值) | θJA |  | 150 |  | °C/W | Datasheet provides no formal JEDEC θJA/θJC specification table; actual θJA depends strongly on PCB copper area and thermal vias under ESOP-8 exposed pad. | p.10 功率损耗 |

## 5. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 输入电源电压 | VCC | 全工作温度范围 (-40°C~85°C) | 4.0 | 5 | 8.0 | V | p.4 电特性 |
| 输入电源电流 (充电模式) | ICC | 充电模式, RPROG=1.2kΩ, 全工作温度范围 |  | 150 | 500 | µA | p.4 电特性 |
| 输入电源电流 (待机模式) | ICC | 待机模式 (充电终止), 全工作温度范围 |  | 55 | 100 | µA | p.4 电特性 |
| 输入电源电流 (停机模式) | ICC | 停机模式 (RPROG 未连接, VCC<VBAT 或 VCC<VUV) |  | 55 | 100 | µA | p.4 电特性 |
| 稳定输出 (浮充) 电压 | VFLOAT | 0°C ≤ TA ≤ 85°C | 4.158 | 4.2 | 4.242 | V | p.4 电特性 |
| BAT 引脚电流 (500mA 档) | IBAT | RPROG=2.4kΩ, 电流模式, VBAT=4.0V, 全工作温度范围 | 450 | 500 | 550 | mA | p.4 电特性 |
| BAT 引脚电流 (1000mA 档) | IBAT | RPROG=1.2kΩ, 电流模式, VBAT=4.0V, 全工作温度范围 | 950 | 1000 | 1050 | mA | p.4 电特性 |
| BAT 引脚电流 (待机模式) | IBAT | 待机模式, VBAT=4.2V, 全工作温度范围 | 0 | -2.5 | -6 | µA | p.4 电特性 |
| BAT 引脚电流 (停机模式) | IBAT | 停机模式 (RPROG 未连接) |  | ±1 | ±2 | µA | p.4 电特性 |
| BAT 引脚电流 (睡眠模式) | IBAT | 睡眠模式, VCC=0V |  | -1 | -2 | µA | p.4 电特性 |
| 涓流充电电流 | ITRIKL | VBAT<VTRIKL, RPROG=1.2kΩ, 全工作温度范围 | 120 | 130 | 140 | mA | p.4 电特性 |
| 涓流充电门限电压 | VTRIKL | RPROG=1.2kΩ, VBAT 上升 | 2.8 | 2.9 | 3.0 | V | p.4 电特性 |
| 涓流充电迟滞电压 | VTRHYS | RPROG=1.2kΩ | 60 | 80 | 100 | mV | p.4 电特性 |
| VCC 欠压闭锁门限 | VUV | 从 VCC 低至高, 全工作温度范围 | 3.5 | 3.7 | 3.9 | V | p.4 电特性 |
| VCC 欠压闭锁迟滞 | VUVHYS | 全工作温度范围 | 150 | 200 | 300 | mV | p.4 电特性 |
| VCC-VBAT 闭锁门限电压 (上升) | VASD | VCC 从低到高 | 60 | 100 | 140 | mV | p.4 电特性 |
| VCC-VBAT 闭锁门限电压 (下降) | VASD | VCC 从高到低 | 5 | 30 | 50 | mV | p.4 电特性 |
| C/10 终止电流门限 (RPROG=2.4kΩ) | ITERM | RPROG=2.4kΩ, 全工作温度范围 | 60 | 70 | 80 | mA | p.4 电特性 |
| C/10 终止电流门限 (RPROG=1.2kΩ) | ITERM | RPROG=1.2kΩ, 全工作温度范围 | 120 | 130 | 140 | mA | p.4 电特性 |
| PROG 引脚电压 | VPROG | RPROG=1.2kΩ, 电流模式, 全工作温度范围 | 0.9 | 1.0 | 1.1 | V | p.4 电特性 |
| /CHRG 引脚输出低电压 | V_CHRG | I_CHRG=5mA |  | 0.3 | 0.6 | V | p.4 电特性 |
| /STDBY 引脚输出低电平 | V_STDBY | I_STDBY=5mA |  | 0.3 | 0.6 | V | p.4 电特性 |
| TEMP 引脚高端翻转电压 | VTEMP-H |  |  | 80 | 82 | %Vcc | p.4 电特性 |
| TEMP 引脚低端翻转电压 | VTEMP-L |  | 43 | 45 |  | %Vcc | p.4 电特性 |
| 再充电电池门限电压 | ΔVRECHRG | VFLOAT - VRECHRG | 100 | 150 | 200 | mV | p.4 电特性 |
| 功率 FET 导通电阻 | RON | VCC 与 BAT 之间 |  | 650 |  | mΩ | p.4 电特性 |
| 软启动时间 | tss | IBAT=0 至 IBAT=1200V/RPROG |  | 20 |  | µs | p.4 电特性 |
| 再充电比较器滤波时间 | tRECHARGE | VBAT 高至低 | 0.8 | 1.8 | 4 | ms | p.4 电特性 |
| 终止比较器滤波时间 | tTERM | IBAT 降至 ICHG/10 以下 | 0.8 | 1.8 | 4 | ms | p.4 电特性 |
| PROG 引脚上拉电流 | IPROG |  |  | 2.0 |  | µA | p.4 电特性 |

## 6. Design Formulas

- **Constant-Current Charge Current Setting (R_PROG)** (p.8 p.6 引脚功能, p.8 充电电流的设定): `I_BAT = (V_PROG / R_PROG) × 1200;  R_PROG = 1200 / I_BAT  (±10%)`
  - Constraints: V_PROG = 1.0V typ in CC mode (0.1V in trickle mode); R_PROG in Ω (or kΩ if I_BAT in mA, i.e., I_BAT[mA] = 1200 / R_PROG[kΩ]). Maximum continuous charge current 1000mA (abs max 1200mA).
  - Example: R_PROG = 1.2 kΩ → 1000 mA nominal per p.4 (900 mA in p.8 empirical table; 1.1 kΩ → 1000 mA in p.8 table); R_PROG = 2.4 kΩ → 500 mA.
- **Battery Temperature Monitoring Divider (NTC R1 & R2)** (p.9 确定R1和R2的值): `R1 = (R_TL × R_TH × (K2 - K1)) / ((R_TL - R_TH) × K1 × K2);  R2 = (R_TL × R_TH × (K2 - K1)) / (R_TL × (K1 - K1×K2) - R_TH × (K2 - K1×K2))`
  - Constraints: K1 = 0.45 (V_LOW = 45% VCC), K2 = 0.8 (V_HIGH = 80% VCC). R_TL and R_TH are NTC resistance values at low/high temperature limits T_L < T_H (R_TL > R_TH). Independent of VCC. For single-threshold over-temperature protection only, omit R2 and use R1 only. For PTC (R_TH > R_TL), swap R_TL and R_TH in denominators.
  - Example: Tie TEMP directly to GND if NTC monitoring is not required.
- **PROG Pin Stability Maximum Resistance Limit** (p.10 稳定性的考虑): `R_PROG ≤ 1 / (2π × 10^5 × C_PROG)`
  - Constraints: C_PROG is total capacitance on PROG pin. Exceeding the capacitive load reduces stability margin in CC mode. Insert a 10kΩ series isolation resistor between PROG and external RC filter capacitor C_FILTER when monitoring average current (p.10 Fig. 2).
- **On-Chip Power Dissipation & Thermal-Regulated Charge Current** (p.10 功率损耗, p.11 增加热调节电流): `P_D = (V_CC - V_BAT) × I_BAT;  T_A = 145°C - (V_CC - V_BAT) × I_BAT × θ_JA;  I_BAT = (145°C - T_A) / ((V_CC - V_BAT) × θ_JA)`
  - Constraints: With external series power dissipation resistor R_CC between V_S and V_CC (p.11): I_BAT = [(V_S - V_BAT) - sqrt((V_S - V_BAT)^2 - 4 × R_CC × (145°C - T_A) / θ_JA)] / (2 × R_CC). Choose R_CC power rating for worst-case I_BAT^2 × R_CC.
  - Example: V_S=5V, V_BAT=3.75V, T_A=25°C, θ_JA=125°C/W: without R_CC → I_BAT=768mA; with R_CC=0.25Ω → I_BAT=948mA (allows full 800mA without thermal foldback).

## 7. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| C_IN (Input bypass capacitors) | 10µF + 0.1µF ceramic (parallel) | ≥10V–16V rated ceramic (X5R/X7R); add optional 1.5Ω series resistor with X5R MLCC if hot-plug voltage transients are a concern (p.11) | VCC, GND | Input power bypassing and spike/glitch suppression on VCC. | p.3 典型应用, p.11 VCC旁路电容器, p.16 使用注意事项 |
| C_BAT (Battery output capacitors) | 10µF + 0.1µF ceramic (parallel) | ≥10V rated ceramic (X5R/X7R) | BAT, GND | Output stabilization and voltage spike protection at BAT terminal. | p.3 典型应用, p.16 使用注意事项 |
| R_PROG (Charge current setting resistor) | 1.1kΩ to 30kΩ (e.g., 1.2kΩ for ~900–1000mA, 2.4kΩ for 500mA) | 1% tolerance SMD resistor (0402/0603) | PROG, GND | Programs constant-current charging rate I_BAT. | p.8 p.3 典型应用, p.8 充电电流的设定 |
| R_CC (Optional series thermal dissipation resistor) | 0.2Ω to 0.5Ω (0.4Ω shown in typical app) | ≥0.5W–1W power resistor (e.g., 1206/1210 or two parallel 0805 resistors) depending on I_BAT^2 × R_CC | VCC | Offloads power dissipation from internal MOSFET during high-current charging (>700mA) to avoid thermal foldback and shorten charge time. | p.16 p.3 典型应用, p.11 增加热调节电流, p.15 典型应用, p.16 使用注意事项 |
| LED_RED + R_CHRG (Charging indicator) | Red LED + 1kΩ series resistor | 0603/0805 LED & resistor; I_CHRG sink ~2–5mA | VCC, CHRG | Indicates active charging (Red ON) vs standby/fault (Red OFF); flashes 1–4s when no battery and TEMP=GND. | p.3 典型应用, p.8 充电状态指示器, p.15 典型应用 |
| LED_GREEN + R_STDBY (Charge complete indicator) | Green LED + 1kΩ series resistor | 0603/0805 LED & resistor; I_STDBY sink ~2–5mA | VCC, STDBY | Indicates charge termination / battery full (Green ON). | p.3 典型应用, p.8 充电状态指示器, p.15 典型应用 |
| R1, R2, NTC (Optional battery temperature divider) | Sized to battery NTC R_TL and R_TH for 45%–80% VCC window | 1% resistors (0402/0603) + battery pack NTC | VCC, TEMP, GND | Pauses charging if battery temperature goes outside T_L..T_H window. | p.9 p.3 典型应用, p.9 确定R1和R2的值 |

## 8. Interfaces & Bus Configuration

### Charge Status & Control Discrete I/O (p.8 p.6 引脚功能, p.8 充电状态指示器)
- **Signals**: `CE, CHRG, STDBY`
- **Logic Voltage**: CE: TTL/CMOS compatible (up to 10V abs max); /CHRG & /STDBY: Open-Drain (up to 10V abs max, V_OL = 0.3V typ @ 5mA)
- **Max Rate**: DC / 1–4s blink period when no battery (TEMP=GND)
- **Pull-up / Termination**: External pull-up (to MCU VDD or via LED+1kΩ to VCC) required for open-drain /CHRG and /STDBY when used; tie unused /CHRG or /STDBY directly to GND (p.8, p.15).
- **Timing**: t_TERM = 1.8ms typ (0.8–4ms) deglitch filter before charge termination
- **Timing**: t_RECHARGE = 1.8ms typ (0.8–4ms) deglitch filter before auto-recharge


## 9. Strapping, Boot & Unused Pins

- **Unused Pin**: TEMP (Pin 1): Tie directly to GND when battery NTC temperature sensing is unused. (p.6 引脚功能, p.8 充电状态指示器, p.9 电池温度监测, p.15 典型应用)
- **Unused Pin**: STDBY (Pin 6) and CHRG (Pin 7): Tie unused status indicator output pins directly to GND. (p.8 充电状态指示器, p.15 典型应用)
- **Unused Pin**: CE (Pin 8): Tie directly to VCC if software/external enable control is unused. (p.3 典型应用, p.6 引脚功能, p.15 典型应用)

## 10. Schematic Design Rules

- **[MUST] TEMP pin termination when NTC is absent** (p.6 引脚功能, p.9 电池温度监测): Never leave TEMP (Pin 1) floating when no NTC thermistor is present; tie Pin 1 directly to GND to disable temperature monitoring and allow charging.
- **[RECOMMENDED] High-current thermal dissipation resistor (>700mA)** (p.16 使用注意事项): For charging currents above 700mA from a 5V source, insert a 0.2–0.5Ω power resistor (e.g. 0.4Ω) in series with VCC to reduce on-chip power dissipation and prevent thermal foldback.
- **[RECOMMENDED] Spike protection ceramic decoupling** (p.16 使用注意事项): Place both a 10µF capacitor and a 0.1µF ceramic capacitor close to VCC (Pin 4) and close to BAT (Pin 5) to suppress voltage spikes and glitches.
- **[WARNING] Input MLCC hot-plug voltage transient** (p.11 VCC旁路电容器): High-Q multilayer ceramic capacitors on VCC can resonate during hot-plugging into a live adapter and cause overvoltage transients (>8V abs max). Add a 1.5Ω resistor in series with an X5R ceramic input cap (or use bulk + damped bypass) if hot-plug transients occur.
- **[WARNING] Testing current measurement placement** (p.16 使用注意事项): Do NOT place an ammeter in series with the BAT pin when testing; connect the battery directly to BAT and measure charging current in series with VCC instead.
- **[RECOMMENDED] Unused open-drain status outputs & no-battery LED blink** (p.8 充电状态指示器, p.17 DEMO板说明书): Tie unused /CHRG or /STDBY pins to GND. When TEMP=GND with 10µF on BAT and no battery attached, /CHRG flashes every 1–4s; to suppress flashing and hold standby (Green ON) without a battery, a 100kΩ pull-up from BAT to VDD may be added (p.17 item 7).
- **[RECOMMENDED] Reverse polarity protection on VCC** (p.12 反向极性输入电压保护): TP4056 lacks built-in input reverse-polarity protection (abs max VCC min is -0.3V). Add a series blocking diode (if headroom permits) or a low-drop P-channel MOSFET reverse-polarity circuit (p.12 Fig. 5) when reverse input connection is possible.

## 11. Reference Figures

### fig_01: Typical Application Circuit (5V Li-Ion Charger with NTC & Dual LEDs) (`typical_application`)
![Typical Application Circuit (5V Li-Ion Charger with NTC & Dual LEDs)](../figures/fig_01_p03.png)
- **Summary**: Primary 5V single-cell Li-ion charger schematic showing VCC/CE connected to 5V (with optional dashed 0.4Ω series thermal resistor), 10µF input and BAT capacitors, R_PROG on Pin 2, R1/R2/NTC divider on TEMP Pin 1, and Red/Green status LEDs with 1kΩ resistors on /CHRG (Pin 7) and /STDBY (Pin 6).
  - Pin 4 (VCC) and Pin 8 (CE) tied together to 5V input after optional 0.4Ω power dissipation resistor.
  - 10µF bypass capacitors on both VCC (Pin 4) and BAT (Pin 5) to GND.
  - Active-low open-drain /CHRG (Pin 7) drives Red LED via 1kΩ; /STDBY (Pin 6) drives Green LED via 1kΩ.
  - TEMP (Pin 1) connects to R1/R2/NTC resistor divider; PROG (Pin 2) connects to R_PROG to GND.

### fig_02: ESOP-8 Pinout Diagram & Ordering Info (TP4056-42-ESOP8) (`pinout_diagram`)
![ESOP-8 Pinout Diagram & Ordering Info (TP4056-42-ESOP8)](../figures/fig_02_p03.png)
- **Summary**: Top-view pinout diagram, top laser marking, physical bottom-pad photo, and ordering code TP4056-42-ESOP8 for the 8-pin ESOP package with bottom exposed thermal pad.
  - Top view with circular Pin 1 index dot at upper-left corner; laser marking 'TP4056' / 'XXXX' + Top Power logo.
  - Left side top-to-bottom: 1=TEMP, 2=PROG, 3=GND, 4=Vcc; Right side bottom-to-top: 5=BAT, 6=/STDBY, 7=/CHRG, 8=CE.
  - Physical photograph confirms large exposed metal thermal pad on package underside.

### fig_03: TP4056 Internal Functional Block Diagram (`block_diagram`)
![TP4056 Internal Functional Block Diagram](../figures/fig_03_p07.png)
- **Summary**: Internal architecture showing 1200:1 current-mirror PMOSFET pass stage, 1.22V reference, voltage/current/thermal (145°C) regulation amplifiers, 45%/80% VIN TEMP window comparators, CE Schmitt trigger, 2.9V trickle comparator, and open-drain NMOS drivers for /CHRG and /STDBY.
  - Confirms ESOP-8 pin numbers: 1=TEMP, 2=PROG, 3=GND, 4=VCC, 5=BAT, 6=/STDBY, 7=/CHRG, 8=CE.
  - Internal 1V and 0.1V reference taps regulate PROG voltage in CC and trickle modes respectively.
  - CE Pin 8 enters an internal Schmitt trigger; /CHRG and /STDBY are open-drain N-MOSFETs.

### fig_04: Typical Charge Cycle State Diagram (Fig. 1) (`other`)
![Typical Charge Cycle State Diagram (Fig. 1)](../figures/fig_04_p10.png)
- **Summary**: Finite-state transition diagram across Shutdown, Precharge (Trickle), Constant Current (CC), Constant Voltage (CV), and Charge Termination states with /CHRG and /STDBY output levels.
  - Shutdown (V_DD < V_UVLO or V_DD < V_BAT): /CHRG=Hi-Z, /STDBY=Hi-Z.
  - Precharge (V_BAT < 2.9V, I=1/10 I_BAT), CC (V_BAT > 2.9V, I=I_BAT), CV (V_BAT=4.2V): /CHRG=Strong Pull-Down, /STDBY=Hi-Z.
  - Charge Termination (I < 1/10 I_BAT): /CHRG=Hi-Z, /STDBY=Strong Pull-Down; re-enters CC when V_BAT < 4.05V.

### fig_06: Typical Application Variants (No-NTC, No-LED, Dual-Input, Thermal Resistor) (`typical_application`)
![Typical Application Variants (No-NTC, No-LED, Dual-Input, Thermal Resistor)](../figures/fig_06_p15.png)
- **Summary**: Four practical application configurations illustrating how to tie TEMP, /STDBY, and /CHRG to GND when unused, how to OR USB and 5V wall adapter inputs with a PMOS+Schottky diode, and how to insert a 0.4Ω thermal dissipation resistor.
  - Top-left: Single Red LED on /CHRG; unused TEMP (Pin 1) and /STDBY (Pin 6) tied directly to GND.
  - Top-right: No LEDs, no NTC; unused TEMP (Pin 1), /STDBY (Pin 6), and /CHRG (Pin 7) all tied directly to GND.
  - Bottom-left: Dual-source USB + 5V wall adapter input switching via P-MOSFET M1 + Schottky diode D1 + 10kΩ gate pull-down.
  - Bottom-right: Dual-LED charger with TEMP=GND and 0.4Ω series thermal dissipation resistor before VCC.


