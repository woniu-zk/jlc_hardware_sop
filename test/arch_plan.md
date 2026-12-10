# 墨水屏冰箱贴 Phase 1 架构草案

输入为 [项目需求](../Architecture/需求.md)、[阶段架构](../Architecture/Architecture.md)、[结构化器件索引](../extracted/project_index.json) 与 [硬件总表](../extracted/bom_hardware_summary.md)。设计按功能分成七个原理图页。网表中的位号和引脚均供下一次评审核对。涉及尚未确认的显示和 NFC 引脚，仅分配主控端资源，并在网表中记录缺项。

## 功能与分区

| 原理图页 | 当前方案 | 确认项 |
| --- | --- | --- |
| 主控与下载 | U4 ESP32-S3-WROOM-1-N16R8，使用模组内置天线。原生 USB Serial/JTAG 及 BOOT、RESET 按键。保留 UART0 调试网络 | 核对下载模式、USB 引脚极性、调试焊盘与实际封装。CH340K 和自动下载三极管在本版省去 |
| 电源 | USB-C 5 V，单节 4.2 V 受保护电池包，TP4056 充电，SS34 和 AO3401A 分离 USB 与电池路径，TPS63020 升降压生成 3V3 | 核实 USB 输入限流和上电浪涌、充电源能力、电池 NTC、放电保护、充电终止、切换瞬态和热表现 |
| 4.2 英寸墨水屏 | 指定 DEPG0420RYF668F38 V2.0，J3 以 24 路 THD05175-24CL-GF 为候选，预留单独 SPI 和刷新控制 | 精确版规格书缺失。确认屏幕外形、FPC 触点方向与脚序、偏压电路、BUSY 极性、SPI 时序和刷新峰值电流 |
| 六轴 | QMI8658C 走 3.3 V I²C，INT1 回 MCU，VDD 与 VDDIO 同轨。CS 和 RESV 接 VDDIO，SA0 接地，11 脚悬空 | 确认 3V3 的启动斜率满足同轨要求，后续布局记录 IMU 轴向 |
| 双麦与扬声器 | 两颗 SPU0410LR5H-QB 通过 AC 耦合分别送 ES7210 的 CH1/CH2。ES8311 输出差分模拟信号至 NS4150B，BTL 端接 8 Ω 候选扬声器。主控提供共享 I²S 时钟，采集与播放的数据线分开 | 核对 3.3 V I/O 保证值、ES7210 未用通道终端、同步和采集模式、功放增益及扬声器参数 |
| NFC | U6 保留 PN5321A3HN/C106,55 候选。主控预留独立 SPI、IRQ 和 RESET，规划 27.12 MHz 晶振与 13.56 MHz 匹配回路 | NXP 将 PN532 列为不推荐用于新设计。确认选型后核对接口模式绑带、独立供电、射频匹配、线圈尺寸及量产可得性。[NXP 产品资料](https://www.nxp.com/products/rfid-nfc/nfc-hf/nfc-readers/nfc-integrated-solution%3APN5321A3HN) |
| 人机输入 | SW4 SIQ-02FVS3 提供 A、B 两相和滑动开关，三路使用 10 kΩ 上拉至 3V3，接点闭合电流约 0.33 mA | 验证滑动与滚动动作、软件消抖、边缘操作空间及六个机械焊盘 |

## 主控分配与启动

| 功能 | ESP32-S3 GPIO | 连接 |
| --- | --- | --- |
| I²C | 4 SDA、5 SCL | 4.7 kΩ 上拉，目标 100 kHz。QMI8658C `0x6B`，ES8311 `0x18`，ES7210 `0x40`，均为 7 位地址 |
| IMU 和功放 | 6 INT、7 AMP_SHDN | GPIO7 外部上拉。AO3400A 在复位期间拉低功放 CTRL，避免 ESP32 GPIO 直接驱动时低电平保证值超过 CTRL 的 0.2 V 上限 |
| 音频 | 15 MCLK、16 BCLK、17 LRCK、18 DAC 数据、8 ADC 数据 | 主控为时钟源，目标 48 kHz。固件确认时钟比与两个麦克风通道映射 |
| USB | 19 D−、20 D+ | USB-C 两个插向的同名触点合并，经过 D1 和 MCU 端串阻 |
| 屏幕预留 | 9 BUSY、10 CS、11 MOSI、12 SCK、13 DC、14 RESET、21 电源使能 | 仅分配主控侧，待精确版屏幕资料后连接 J3 和外围 |
| NFC 预留 | 38 CS、39 SCK、40 MISO、41 MOSI、42 IRQ、48 RESET | 仅分配主控侧，待确认实现后连接 U6 |
| 滚轮 | 1 A、2 B、47 滑动开关 | 低有效。GPIO47 属于本 N16R8 变体的 3.3 V 域，换料时需要重新核查 |
| UART0 预留 | 44 RX、43 TX | 下载故障排查备用 |

GPIO0 默认上拉，按住 BOOT 再复位进入下载，GPIO46 依靠模组内部下拉。GPIO3 保留默认 eFuse 设置。GPIO45 的 VDD_SPI 由 N16R8 出厂 eFuse 决定。GPIO35、36、37 为八线 PSRAM 保留并悬空。EN 使用 10 kΩ 与 1 µF 上电延时。3V3 模组入口预留 22 µF 和 100 nF，两颗都贴近 2 脚。[主控结构化资料](../extracted/U4_ESP32-S3-WROOM-1-N16R8/guides/schematic_guide.md)

## 电源与预算

`USB_VBUS` 分流到充电器和 SS34，受保护电池通过 AO3401A 接入 `VSYS`。TPS63020 以 `VSYS` 供电，按参考连接为 VINA 单独放置 100 nF 旁路，并用 VINA 拉高 EN 和 PS/SYNC。反馈使用 1 MΩ/180 kΩ，名义输出约 3.28 V。充电器用 4.0 kΩ PROG 电阻，名义充电约 300 mA。充电温度监测方式和充电时上游可供电流仍需确认。以 3.15–3.45 V 作为初步 3V3 电压窗口，0.8 A 持续和 1.1 A 峰值是设计验证目标。[稳压参考](../extracted/U3_TPS63020DSJR/guides/schematic_guide.md) · [充电参考](../extracted/U2_TP4056-42-ESOP8/guides/schematic_guide.md)

| 3V3 工况 | 已纳入的持续／峰值分配 |
| --- | --- |
| 待机 | 131.4／287.6 mA |
| Wi-Fi 与音频并行 | 510.4／902.6 mA |
| 显示刷新 | 201.4／457.6 mA，屏幕支路待计入 |
| NFC 扫描 | 201.4／457.6 mA，NFC 支路待计入 |
| USB 供电并充电 | 400.4／852.6 mA，充电器在 5 V 支路单独预算 |

上述分配用于离线测试。待规格齐全后补算屏幕与 NFC 的并发工况，按最低电池电压、保护板压降和转换效率检查输入电流，再做充电终止、切换与温升验证。网表当前契约的单一供电引脚只能记录一个主供电端，U2 BAT 的充电方向和 U3 并联的两个 VOUT 脚通过真实拓扑和审核缺项保留。

## PCB 约束

- 板框与指定屏幕外形一致，器件全部在正面，屏幕覆盖背面。板宽、板高、排线折回到正面的开口与弯折半径等待 V2.0 外形图。
- U4 靠板边布置，模组天线投影 18 × 6 mm 全层禁铜、禁走线、禁器件和金属。无法将天线悬在板外时，按模组指南核对周围 15 mm 区域，装机后以屏幕背板、磁铁和冰箱钢板齐全的状态复测。NFC 线圈应与 Wi-Fi 区及扬声器拉开距离，并用实物调谐。[模组 PCB 指南](../extracted/U4_ESP32-S3-WROOM-1-N16R8/guides/pcb_guide.md) · [Espressif 布局指南](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html)
- 两颗 Knowles 麦克风是底部进音。PCB 声孔与 6 脚环形焊盘同心，穿过 Ø0.610 mm 内环以内。屏幕背胶区域需要预留通向壳体侧面的声道，并确认钻孔与焊膏公差。结构无法留出声道时，重新选顶部进音器件。[麦克风 PCB 指南](../extracted/MK1-MK2_SPU0410LR5H-QB/guides/pcb_guide.md)
- 滚轮靠可操作的板边，按原厂图布置两个 Ø1.60 mm NPTH，中心间距 6 ± 0.05 mm，并保留六个机械锚点。USB 差分目标为 90 Ω，保持回流连续。电源开关节点和 BTL 输出避开声音输入与射频区域。[滚轮 PCB 指南](../extracted/SW4_SIQ-02FVS3/guides/pcb_guide.md)

## 装配假设

暂用 5 块样板、嘉立创国内经济型 SMT 和 24 小时库存有效期测试。USB-C 插座暂列自备，电池与扬声器接口、阻容和小型连接件的具体 SKU 待定。采购配置用于复现本轮测试。库存快照空白表示缺少所选渠道的正式证据。费率文件采用官方公开规则，实际费用需由对应的库分类及报价确认。[嘉立创费率说明](https://m.jlc.com/portal/q2i38538.html)
