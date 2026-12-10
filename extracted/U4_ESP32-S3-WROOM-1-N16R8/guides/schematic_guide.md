# ESP32-S3-WROOM-1-N16R8 — Schematic Design Guide

Designator: `U4` | LCSC: `C2913202` | Variant: `ESP32-S3-WROOM-1-N16R8`

> [!WARNING]
> - **Missing Source (`thermal_parameters`)**: 乐鑫 ESP32-S3-WROOM-1 技术规格书 v1.3 仅提供环境温度 TA 与存储温度 TSTORE，未公布模组热阻 θJA/θJC 及最高结温 TJ_max 参数。

## 1. Pinout & ERC Summary

- **Package**: `SMD-41P Castellated Module (18.0 × 25.5 × 3.1 mm, 1.27 mm pitch, 3×3 EPAD)` | **Pin Count**: `41` | **Exposed Pad**: `True`
- **ERC Unused Pin Actions**:
  - `tie_to_vdd`: 2(3V3)
  - `tie_to_gnd`: 1(GND), 40(GND), 41(EPAD)
  - `must_leave_floating`: 28(IO35), 29(IO36), 30(IO37)
  - `mark_nc_x`: 4(IO4), 5(IO5), 6(IO6), 7(IO7), 8(IO15), 9(IO16), 10(IO17), 11(IO18), 12(IO8), 13(IO19), 14(IO20), 15(IO3), 16(IO46), 17(IO9), 18(IO10), 19(IO11), 20(IO12), 21(IO13), 22(IO14), 23(IO21), 24(IO47), 25(IO48), 26(IO45), 31(IO38), 32(IO39), 33(IO40), 34(IO41), 35(IO42), 36(RXD0), 37(TXD0), 38(IO2), 39(IO1)
  - `see_note`: 3(EN), 27(IO0)

> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).

## 2. Absolute Maximum Ratings

| Parameter | Symbol | Min | Max | Unit | Condition | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 电源管脚电压 | VDD33 | -0.3 | 3.6 | V | 超出可能导致器件永久性损坏 | p.16 表9 绝对最大额定值 |
| 存储温度 | TSTORE | -40 | 105 | °C |  | p.16 表9 绝对最大额定值 |

## 3. Power Rails & Power Sequencing

| Rail | Min | Typ | Max | Abs Max | Max Current | Decoupling | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3V3 (VDD33) | 3.0 | 3.3 | 3.6 | 3.6 V | ≥ 0.5 A (外部电源供电能力要求) | 靠近模组 3V3 管脚（Pin 2）并联大容量滤波电容与高频去耦电容至 GND（外围参考设计图7 p.28 使用 22 µF + 0.1 µF；模组内部已集成 10 µF + 1 µF + 0.1 µF 等去耦网络，图5 p.26）。 | p.16 表10 建议工作条件 |

**Power Sequence:**
- 为确保 ESP32-S3 芯片上电时的供电正常，EN (CHIP_PU) 管脚处必须增加 RC 延迟复位电路，通常建议 R = 10 kΩ、C = 1 µF，具体数值需根据底板 3.3 V 电源上电斜率与芯片上电复位时序微调。 (p.28 §6 外围设计原理图)
- Strapping 管脚在 CHIP_PU 拉高激活芯片前需满足建立时间 tSU ≥ 0 ms（电源轨先稳定），在 CHIP_PU 拉高后需满足保持时间 tH ≥ 3 ms 后方可切换为普通 I/O 功能。 (p.13 表5 & 图4 (p.14) Strapping 管脚时序)

## 4. Key Electrical Characteristics

| Parameter | Symbol | Condition | Min | Typ | Max | Unit | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 推荐工作环境温度 (65 °C 版 / N16R8) | TA | ESP32-S3-WROOM-1-N16R8 默认未开启 PSRAM ECC（开启 ECC 可提升至 85 °C 但 PSRAM 容量减 1/16，p.3） | -40 |  | 65 | °C | p.16 表10 建议工作条件 |
| 外部电源最小供电电流能力 | IVDD | 保证 Wi-Fi/BLE 发射瞬态峰值供电不跌落 | 0.5 |  |  | A | p.16 表10 建议工作条件 |
| 管脚电容 | CIN | 3.3 V, 25 °C |  | 2 |  | pF | p.16 表11 直流电气特性 (3.3 V, 25 °C) |
| 高电平输入电压 | VIH | VDD 为 I/O 供电电源 | 0.75 × VDD |  | VDD + 0.3 | V | p.16 表11 直流电气特性 (3.3 V, 25 °C) |
| 低电平输入电压 | VIL | VDD 为 I/O 供电电源 | -0.3 |  | 0.25 × VDD | V | p.16 表11 直流电气特性 (3.3 V, 25 °C) |
| 高/低电平输入漏电流 | IIH / IIL | 3.3 V, 25 °C |  |  | 50 | nA | p.16 表11 直流电气特性 (3.3 V, 25 °C) |
| 高/低电平输出电压 (VOH / VOL) | VOH / VOL | 高阻负载条件下测量 | 0.8 × VDD |  |  | V | p.16 表11 直流电气特性 (3.3 V, 25 °C) |
| 高电平拉电流 | IOH | VDD = 3.3 V, VOH >= 2.64 V, PAD_DRIVER = 3 |  | 40 |  | mA | p.16 表11 直流电气特性 (3.3 V, 25 °C) |
| 低电平灌电流 | IOL | VDD = 3.3 V, VOL = 0.495 V, PAD_DRIVER = 3 |  | 28 |  | mA | p.16 表11 直流电气特性 (3.3 V, 25 °C) |
| 内部弱上拉/下拉电阻 | RPU / RPD | 3.3 V, 25 °C |  | 45 |  | kΩ | p.16 表11 直流电气特性 (3.3 V, 25 °C) |
| 芯片复位释放电压 (EN 管脚) | VIH_nRST | EN 管脚应满足此高电平范围以释放复位 | 0.75 × VDD |  | VDD + 0.3 | V | p.16 表11 直流电气特性 (3.3 V, 25 °C) |
| 芯片复位电压 (EN 管脚) | VIL_nRST | EN 管脚拉低至此范围使芯片复位/关闭 | -0.3 |  | 0.25 × VDD | V | p.17 表11 直流电气特性 (续) |
| Active 射频发射峰值电流 (802.11b, 1 Mbps, @20.5 dBm) | ITX_11b | 3.3 V, 25 °C, 100% 占空比 |  |  | 355 | mA | p.17 表12 射频功耗 |
| Active 射频发射峰值电流 (802.11g, 54 Mbps, @18 dBm) | ITX_11g | 3.3 V, 25 °C, 100% 占空比 |  |  | 297 | mA | p.17 表12 射频功耗 |
| Active 射频发射峰值电流 (802.11n, HT20, MCS7, @17.5 dBm) | ITX_11n_HT20 | 3.3 V, 25 °C, 100% 占空比 |  |  | 286 | mA | p.17 表12 射频功耗 |
| Active 射频接收峰值电流 (802.11b/g/n HT20) | IRX_HT20 | 3.3 V, 25 °C, 外设关闭, CPU 空闲 |  |  | 95 | mA | p.17 表12 射频功耗 |
| Modem-sleep 典型电流 (240 MHz, 双核 128 位访问) | IMODEM_240 | 240 MHz, Wi-Fi 时钟门控 |  | 91.7 | 107.9 | mA | p.18 表13 Modem-sleep 模式下的功耗 |
| Light-sleep 典型电流 (不含 PSRAM 增量) | ILIGHT_SLEEP | VDD_SPI 和 Wi-Fi 掉电，所有 GPIO 高阻 |  | 240 |  | µA | p.18 表14 低功耗模式下的功耗 |
| Deep-sleep 典型电流 (RTC 存储器及外设上电) | IDEEP_SLEEP | RTC 存储器和 RTC 外设上电 |  | 8 |  | µA | p.18 表14 低功耗模式下的功耗 |
| 关闭模式电流 (CHIP_PU 拉低) | IPWR_OFF | CHIP_PU (EN) 拉低，芯片关闭 |  | 1 |  | µA | p.18 表14 低功耗模式下的功耗 |
| Wi-Fi 接收灵敏度 (802.11b, 1 Mbps) | RX_SENS_11b | 802.11b, 1 Mbps |  | -98.2 |  | dBm | p.20 表18 Wi-Fi 接收灵敏度 |
| BLE 1 Mbps 射频发射功率范围 | PTX_BLE | 低功耗蓝牙 1 Mbps，增益控制步长 3.00 dB | -24.00 | 0 | 20.00 | dBm | p.21 表22 发射器特性 - 低功耗蓝牙 1 Mbps |
| ESD 耐压 (HBM) | VESD_HBM | 人体放电模式 |  |  | ±2000 | V | p.33 §8.2 静电放电 (ESD) |
| ESD 耐压 (CDM) | VESD_CDM | 充电器件模式 |  |  | ±500 | V | p.33 §8.2 静电放电 (ESD) |

## 5. External Components & BOM Suggestions

| Ref / Role | Value | Package / Rating | Pins | Purpose | Source |
| --- | --- | --- | --- | --- | --- |
| C1 (3V3 大容量去耦电容) | 22 µF | 耐压 ≥ 6.3 V (建议 10 V X5R/X7R 陶瓷电容) | 2, 1 | 吸收 Wi-Fi/BLE 发射瞬态峰值电流（最高 355 mA），防止 3V3 电源轨瞬态跌落触发欠压复位。 | p.28 图7 外围设计原理图 |
| C3 (3V3 高频去耦电容) | 0.1 µF | 0402/0603, X7R, ≥ 10 V | 2, 1 | 滤除 3V3 电源高频噪声。 | p.28 图7 外围设计原理图 |
| R1 (EN 上拉延迟电阻) | 10 kΩ (图7 标 TBD，正文建议 10 kΩ) | 0402/0603, ±5% 或 ±1% | 3, 2 | 与 C2 构成 EN 管脚上电 RC 延迟复位电路，防止 EN 浮空并确保 3V3 稳定后再释放复位。 | p.28 §6 图7 及文字说明 |
| C2 (EN 延迟复位电容) | 1 µF (图7 标 TBD，正文建议 1 µF) | 0402/0603, X5R/X7R, ≥ 10 V | 3, 1 | 与 R1 构成上电复位延时，避免上电毛刺导致启动失败。 | p.28 §6 图7 及文字说明 |
| SW1 + C8 + R7 (复位按键及防抖) | SW1 轻触开关, C8 = 0.1 µF, R7 = 0 Ω | 0402/0603 | 3, 1 | 手动硬件复位电路，C8 用于按键消抖。 | p.28 图7 外围设计原理图 |
| JP4 (Boot 启动模式按键/跳线) | 轻触按键或 2-pin 跳线接地 |  | 27, 1 | 复位释放瞬间拉低 IO0（配合默认下拉的 IO46=0）进入 Joint Download Boot 模式进行 USB/UART 烧录。 | p.28 图7 外围设计原理图 |
| R6, R4 (USB 差分线串联匹配电阻) | 0 Ω (C5/C6 预留 TBD 对地 ESD/滤波电容位) | 0402 | 13, 14 | 连接原生全速 USB 2.0 OTG / USB Serial/JTAG 接口（IO19=USB_D-，IO20=USB_D+），建议外加专用低结电容 USB ESD 器件。 | p.28 图7 外围设计原理图 |
| X1, C4, C7, R3, R5 (可选 32.768 kHz RTC 晶振，默认 NC) | 32.768 kHz (ESR Max 70 kΩ), C4/C7 = 12 pF (NC), R3/R5 = 0 Ω (NC) | 仅需高精度低功耗 RTC 时贴装 | 8, 9 | 可选外部低速 RTC 时钟源（占用 IO15/IO16）。 | p.28 图7 外围设计原理图 |

## 6. Interfaces & Bus Configuration

### 2.4 GHz Wi-Fi (IEEE 802.11 b/g/n) (p.19 §4.5 表15/表16 & p.2 §1.1)
- **Signals**: `板载 PCB 天线 (Keepout Zone 18 × 6 mm)`
- **Logic Voltage**: RF (内置匹配网络)
- **Max Rate**: 150 Mbps (802.11n HT40 MCS7), 2412 ~ 2484 MHz
- **Address / ID**: 软件可配置国家/地区信道范围
- **Pull-up / Termination**: 内置 PCB 天线及匹配网络，无需外部 RF 走线
- **Timing**: 802.11b 1 Mbps 默认发射功率 20.5 dBm (表16 p.19)，Wi-Fi 与 BLE 共用同一板载天线 (p.2)。

### Bluetooth 5 (LE) / Bluetooth Mesh (p.21 §4.6 表21/表22 & p.2 §1.1)
- **Signals**: `板载 PCB 天线 (与 Wi-Fi 共存)`
- **Logic Voltage**: RF
- **Max Rate**: 125 Kbps, 500 Kbps, 1 Mbps, 2 Mbps (2402 ~ 2480 MHz)
- **Pull-up / Termination**: 内置 PCB 天线
- **Timing**: BLE 1 Mbps 发射功率范围 -24.00 ~ +20.00 dBm，步长 3.00 dB (表22 p.21)。

### 原生全速 USB 2.0 OTG / USB Serial/JTAG (p.11 表3 & 图7 (p.28))
- **Signals**: `IO19 (USB_D-), IO20 (USB_D+)`
- **Logic Voltage**: 3.3 V USB 差分
- **Max Rate**: 12 Mbps (Full-Speed USB 2.0)
- **Address / ID**: 默认上电即启用 USB Serial/JTAG 控制器与 ROM 日志打印 (p.15)
- **Pull-up / Termination**: 图7 (p.28) 串联 0 Ω 电阻 R6/R4
- **Timing**: 支持 Joint Download Boot 直接通过 USB 下载固件，无需外部 USB 转串口芯片。

### UART0 (调试与串口烧录接口) (p.12 表3 & 图7 (p.28))
- **Signals**: `RXD0 (Pin 36 / GPIO44), TXD0 (Pin 37 / GPIO43)`
- **Logic Voltage**: 3.3 V
- **Max Rate**: 标准 UART 速率 (支持 Joint Download Boot)
- **Address / ID**: 上电默认同时向 UART0 与 USB Serial/JTAG 打印 ROM 日志 (p.15)
- **Pull-up / Termination**: TXD0 模组内部已串联 499 Ω 电阻 (图5 p.26)

### JTAG 调试接口 (p.11 表3 & §3.3.4 (p.15))
- **Signals**: `IO39 (MTCK), IO40 (MTDO), IO41 (MTDI), IO42 (MTMS)`
- **Logic Voltage**: 3.3 V
- **Address / ID**: 受 eFuse 与 GPIO3 控制切换 USB Serial/JTAG 或外部管脚 JTAG（表8 p.15）；默认 eFuse 下使用 USB Serial/JTAG

### 通用外设与 GPIO 矩阵 (SPI / I2C / I2S / LCD / Camera / ADC / Touch / PWM / TWAI / SDIO Host) (p.2 §1.1 & 表3 (p.11–12))
- **Signals**: `IO1–IO21, IO38–IO48 (不含 IO35/IO36/IO37)`
- **Logic Voltage**: 3.3 V (非 5 V 容忍)
- **Max Rate**: CPU 最高 240 MHz；内部 Quad SPI Flash 默认 80 MHz (注3 p.4)
- **Address / ID**: 绝大多数数字外设可通过 GPIO 矩阵自由重映射；ADC1 (IO1–IO10)、ADC2 (IO11–IO20) 与 Touch (IO1–IO14) 为固定管脚
- **Pull-up / Termination**: 内部可编程弱上下拉约 45 kΩ
- **Timing**: IO35/IO36/IO37 在 N16R8 中已被内部 Octal SPI PSRAM 占用，严禁复用！


## 7. Strapping, Boot & Unused Pins

- **Strapping/Boot**: GPIO0 (Pin 27，默认内部弱上拉=1) 与 GPIO46 (Pin 16，默认内部弱下拉=0) 共同决定启动模式：GPIO0=1 + GPIO46=任意 -> SPI Boot（默认正常启动）；GPIO0=0 + GPIO46=0 -> Joint Download Boot（支持 USB-Serial-JTAG / USB-OTG / UART 下载）。复位采样需满足 tSU ≥ 0 ms、tH ≥ 3 ms。 (p.13 §3.3 表4 & §3.3.1 表6 (p.14))
- **Strapping/Boot**: GPIO45 (Pin 26，默认内部弱下拉=0) 控制 VDD_SPI 电压（0=3.3 V, 1=1.8 V），但对于内置 PSRAM 的 ESP32-S3-WROOM-1-N16R8，芯片出厂已通过 eFuse 将 VDD_SPI 固定为 3.3 V，不受 GPIO45 电平影响（p.27）。 (p.15 §3.3.2 表7 & §5 p.27)
- **Strapping/Boot**: GPIO3 (Pin 15，复位时内部浮空、无上下拉) 与 eFuse 共同控制 JTAG 信号源；仅当 EFUSE_STRAP_JTAG_SEL=1 且 PAD/USB JTAG 均未禁用时生效（GPIO3=0 选外部 JTAG 管脚，GPIO3=1 选 USB Serial/JTAG），默认 eFuse 下直接启用 USB Serial/JTAG。 (p.15 §3.3.4 表8)
- **Unused Pin**: EN (Pin 3) 绝对不能浮空，必须连接外部 RC 上电延迟复位电路（10 kΩ 上拉至 3V3 + 1 µF 下拉至 GND）。 (p.11 表3 & §6 p.28)
- **Unused Pin**: IO35 (Pin 28)、IO36 (Pin 29)、IO37 (Pin 30) 在 N16R8 型号中已连接内部 Octal SPI PSRAM，不可用于任何外部电路，在原理图中必须保持悬空并标注 NC (X)。 (p.12 表3 注b)
- **Unused Pin**: 其余未使用的普通 GPIO 管脚均可在原理图中悬空并放置 EasyEDA Pro 无连接标记 (X)；Strapping 管脚 (GPIO0/GPIO45/GPIO46) 悬空时依赖内部弱上下拉保持默认启动状态。 (p.11 表3)
- **Unused Pin**: Pin 41 (EPAD) 可以不焊接到底板，但强烈建议在原理图连接至 GND 并焊接至底板地平面以获得更好的散热和射频接地效果。 (p.28 §6 外围设计原理图)

## 8. Schematic Design Rules

- **[MUST] 3.3 V 电源驱动能力与去耦** (p.16 表10 & 表12 (p.17) & 图7 (p.28)): 外部 3.3 V 电源必须至少具备 0.5 A 持续与瞬态输出能力（Wi-Fi 802.11b TX 峰值电流高达 355 mA），并在模组 3V3 (Pin 2) 入口处紧邻放置 22 µF + 0.1 µF 去耦电容至 GND。
- **[MUST] EN 管脚禁止浮空与 RC 复位延时** (p.28 §6 外围设计原理图): EN (Pin 3) 不可浮空，必须配置 RC 上电延迟电路（建议 R = 10 kΩ 上拉至 3V3，C = 1 µF 接地），确保 3V3 稳定后再释放芯片复位。
- **[MUST] N16R8 Octal PSRAM 占用管脚禁令** (p.12 表3 注b): ESP32-S3-WROOM-1-N16R8 内置 8 MB Octal SPI PSRAM，Pin 28 (IO35)、Pin 29 (IO36)、Pin 30 (IO37) 已被内部占用，原理图严禁连接任何外部器件或网络。
- **[MUST] Strapping 管脚启动防冲突** (p.14 §3.3.1 表6 & §3.3 表4 (p.13)): 上电复位释放期间（tH ≥ 3 ms）须保证 GPIO0 (Pin 27) 不被意外拉低（正常启动须为 1）、GPIO46 (Pin 16) 不被外部强上拉（进入下载模式须为 0）；若接外部低阻负载或上拉电路需验证复位瞬态电平。
- **[WARNING] I/O 电压域非 5 V 容忍** (p.16 表11 直流电气特性): 所有 I/O 输入高电平最大值为 VDD + 0.3 V（3.3 V 供电时最大 3.6 V），不具备 5 V 容忍能力；与 5 V 外设通信时必须使用电平转换电路。
- **[WARNING] N16R8 环境温度上限 65 °C** (p.3 §1.2 描述 & 表1): ESP32-S3-WROOM-1-N16R8（内置 Octal PSRAM）默认推荐工作环境温度为 -40 ~ 65 °C；如需在最高 85 °C 环境下工作，必须在软件中开启 PSRAM ECC 功能（PSRAM 可用容量将减少 1/16）。

## 9. Reference Figures

### fig_01: ESP32-S3-WROOM-1 功能框图 (`block_diagram`)
![ESP32-S3-WROOM-1 功能框图](../figures/fig_01_p09.png)
- **Summary**: 展示 ESP32-S3-WROOM-1 内部系统架构，包含 ESP32-S3R8 芯片（集成封装内 Octal SPI PSRAM）、40 MHz 晶振、QSPI Flash（连接 SPICS0/SPICLK/SPID/SPIQ/SPIHD/SPIWP 与 VDD_SPI）、RF 匹配网络及板载 PCB 天线。
  - 模组已内置 40 MHz 晶振、QSPI Flash 及 RF 匹配网络，底板无需外部主晶振与 RF 匹配元件。
  - N16R8 型号使用内置 Octal SPI PSRAM 的 ESP32-S3R8 芯片，电源单轨 3V3 输入，EN 使能输入。

### fig_02: ESP32-S3-WROOM-1 管脚布局 (顶视图) (`pinout_diagram`)
![ESP32-S3-WROOM-1 管脚布局 (顶视图)](../figures/fig_02_p10.png)
- **Summary**: 顶视图展示 41 个管脚相对位置与顶部 Keepout Zone（禁止布线区），Pin 1 (GND) 在左上角逆时针排列至右上角 Pin 40 (GND)，中央 3×3 网格为 Pin 41 (GND/EPAD)。
  - 明确标注为顶视图 (Top View)，顶部为 PCB 天线 Keepout Zone。
  - 左侧 Pin 1–14（含 GND/3V3/EN/IO4–IO20），底边 Pin 15–26（含 Strapping 脚 IO3/IO46/IO45），右侧 Pin 27–40（含 IO0、内部 PSRAM 占用脚 IO35/36/37、JTAG、RXD0/TXD0）。
  - 中心 3×3 阵列共有 9 个 GND 子焊盘，统一编号为 Pin 41。

### fig_03: ESP32-S3-WROOM-1 模组内部原理图 (`other`)
![ESP32-S3-WROOM-1 模组内部原理图](../figures/fig_03_p26.png)
- **Summary**: 展示模组内部详细连接，包括芯片去耦网络、40 MHz 晶振、U2 QSPI Flash、PCB_ANT 50 Ω 阻抗匹配网络、ESD 二极管 D1 及芯片管脚到模组 41 脚的映射关系。
  - U0TXD (Pin 37) 内部已串联 499 Ω 电阻 R3。
  - CHIP_PU (EN) 的内部上拉电阻 R1 (10 kΩ) 标注为 NC 未贴装，证实底板必须外部提供 EN 上拉与 RC 复位电路。
  - 确认芯片 GPIO33/34 及 SPICS1 内部悬空，模组对外引出 41 个管脚（1–40 + Pin 41 EPAD）。

### fig_04: ESP32-S3-WROOM-1 外围设计原理图 (`typical_application`)
![ESP32-S3-WROOM-1 外围设计原理图](../figures/fig_04_p28.png)
- **Summary**: 官方推荐外围应用参考电路，涵盖 3V3 去耦（22 µF + 0.1 µF）、EN 上电 RC 延时与复位按键、IO0 Boot 启动选择、UART/JTAG/USB OTG 接口及可选 32.768 kHz 晶振电路。
  - 3V3 电源入口配置 C1=22 µF 与 C3=0.1 µF 去耦电容。
  - EN 管脚需外接 R1/C2 RC 延迟电路（正文推荐 10 kΩ + 1 µF）以及 SW1/C8(0.1 µF)/R7(0 Ω) 复位按键。
  - USB_D- (IO19) 和 USB_D+ (IO20) 通过 R6/R4 (0 Ω) 引出至 USB OTG 接口 JP3；X1 32.768 kHz 晶振（ESR ≤ 70 kΩ）默认 NC。


