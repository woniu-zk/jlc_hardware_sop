# U9 ES7210 · Phase 1 架构草案

范围为 U9（Everest ES7210，C365743，QFN-32+EP）及典型应用外围。输入为随包附带的 [U9 提取清单](extracted/U9_ES7210/manifest.json)，使用其中的已验证引脚、典型应用和机械规格。项目索引从原项目按 U9 筛选，并改用相对路径。主控、电源器件和麦克风型号由整板设计确定。

[打开 HTML 架构图](arch_plan.html) · [Archify 图源](arch_plan.architecture.json)

## 原理图分页

| 页 | 内容 | 与整板连接 |
| --- | --- | --- |
| AUDIO_ADC | U9、四路差分输入 AC 耦合、基准与偏置滤波、四轨去耦、I²C 上拉和地跳线 | `IN_MIC1P/N` 至 `IN_MIC4P/N`、`U9_MICBIAS12/34`、I²C、TDM、四条 3.3 V 电源网络和 `GND_SYS` |
| HOST / POWER / MIC | 整板集成页 | 补齐主控物理引脚、电源来源和麦克风偏置拓扑 |

网表包含 U9 和 22 个无源件。C901–C919 与 R901–R903 是模块草案位号，合并整板时需重新查重。接口网络保留模块端的实际连线，主控、电源及外部音源保持待接。

## 电源与模拟参考

- VDDP/VDDD/VDDA/VDDM 分网，均暂定 3.3 V，板级设计窗口 3.2–3.4 V。U9 的手册推荐范围为 1.6–3.6 V。四个电源输入先分别保留，由整板定义分轨、滤波和供电器件。手册 p.8 的典型整芯功耗使用其他供电与采样条件，本草案的分轨持续和峰值电流留待取证。 [原理图指南，§3–4](extracted/U9_ES7210/guides/schematic_guide.md#3-power-rails--power-sequencing)
- 6（VDDP）、7（VDDD）分别用 C901、C902 各 100 nF，22（VDDA）、23（VDDM）分别用 C903、C904 各 1 µF。8（GNDD）、21（GNDA）与 33（裸焊盘 PGND）接 `U9_AGND`，经 R903（0 Ω）单点接 `GND_SYS`。 [典型应用，p.3](extracted/U9_ES7210/figures/fig_03_p03.png)
- C905–C911 分别给 17、18、24、25、26、29、30 脚提供 1 µF 本地滤波。C912–C919 在四对麦克风输入上各串联 1 µF，外部偏置、源阻抗和满量程随实际音源校验。 [典型应用，p.3](extracted/U9_ES7210/figures/fig_03_p03.png)

## 控制与音频接口

- 3 脚 CDATA 接 `U9_I2C_SDA`，4 脚 CCLK 接 `U9_I2C_SCL`，采用 p.2 引脚图和 p.3 应用图的一致映射。AD0（1）与 AD1（2）接低，7 位地址为 `0x40`，网表列出四种地址绑带组合供校验。R901、R902 初选 4.7 kΩ 上拉至 VDDP。草案以 100 kHz 为调试目标，实际总线按电容、上升时间和低电平灌电流定值。 [引脚图，p.2](extracted/U9_ES7210/figures/fig_02_p02.png) · [I²C 约束](extracted/U9_ES7210/guides/schematic_guide.md#7-interfaces--bus-configuration)
- 采用单芯片四路模拟 TDM 从模式，5（MCLK）、9（SCLK）、10（LRCK）由主控同步驱动，11（TDMOUT）回传音频。接口联调暂以 48 kHz、每帧 4 × 32 位时隙、6.144 MHz BCLK 和 12.288 MHz MCLK 为目标，具体时隙、字长、极性和寄存器值在选定主控后核验。12（SDOUT2/TDMIN）暂记 NC，待确认单芯片 TDM 模式接法。13（INT）、14（DMIC_CLK）因当前草案不启用中断或数字麦克风而标 NC。 [音频接口与未用脚](extracted/U9_ES7210/guides/schematic_guide.md#7-interfaces--bus-configuration)
- 手册给出的数字输入阈值为 VIL ≤ 0.5 V、VIH ≥ 0.7 × VDDP。按 3.2–3.4 V 的设计窗口，网表以 2.38 V 校验最严高电平门限。主控双向电平、U9 输出保证值与主控接收阈值仍需实证。 [电气特性，p.8–9](extracted/U9_ES7210/guides/schematic_guide.md#4-key-electrical-characteristics)

## PCB 约束

- 电源去耦、基准和偏置滤波靠近目标脚，暂定从电容焊盘到 U9 目标焊盘的布线长度 ≤ 2 mm，供初版摆放与复核。五个基准及两个偏置节点的约束写入 PCB 说明规则，Phase 1 的电源去耦检查直接校验四个电源脚。
- 模拟差分输入紧靠并保持一致的参考环境，远离 MCLK、BCLK、FSYNC、TDM 数据线和 I²C。评审须核对单点地连接及数字回流路径。 [布板指南，§4、§7](extracted/U9_ES7210/guides/pcb_guide.md#4-thermal-vias-routing--keepout)
- 使用 4 × 4 mm、0.4 mm 节距的 QFN-32，33 号 EP 标称 2.8 × 2.8 mm。核对 Pin 1、符号与焊盘映射，复核外围焊盘与 EP 的铜间隙、实际板厂阻焊桥、EP 分窗钢网及过孔处理。图纸给出器件外形，落地焊盘和装配条件需结合实际封装库和工艺确定。 [封装尺寸，p.10](extracted/U9_ES7210/figures/fig_04_p10.png) · [PCB 与 DFM 指南](extracted/U9_ES7210/guides/pcb_guide.md)

## 采购试跑

以 **10 块板、嘉立创国内经济型贴片、未预填备料**运行。板数和贴片方式为本次试跑假设。公开目录用于核对料号和规格，采不到带正式渠道、可校验采集时间的库存记录，因此 `stock_snapshot.json` 留空。审计报告中各料号的库存和实际换料费保留待查。费率文件采用公开标准费率，最终金额随本批贴片报价、库类及备料调整。 [嘉立创公开费率](https://m.jlc.com/portal/q1i38538.html)

| 位号 | 候选料号 | 每板 | 本次 10 板需求 |
| --- | --- | ---: | ---: |
| U9 | ES7210，QFN-32+EP。[C365743](https://item.szlcsc.com/339925.html) | 1 | 10 |
| C901–C902 | CL10B104KA8NFNC，100 nF / 25 V，X7R 0603。[C346189](https://www.lcsc.com/product-detail/C346189.html) | 2 | 20 |
| C903–C919 | CL10B105KO8NNNC，1 µF / 16 V，X7R 0603。[C59782](https://www.lcsc.com/product-detail/C59782.html) | 17 | 170 |
| R901–R902 | 0603WAF4701T5E，4.7 kΩ 0603。[C23162](https://www.lcsc.com/product-detail/C23162.html) | 2 | 20 |
| R903 | 0603WAF0000T5E，0 Ω 0603。[C21189](https://www.lcsc.com/product-detail/C21189.html) | 1 | 10 |

## 待补证据

| 未决项 | 所需证据 |
| --- | --- |
| 四轨供电 | 实际供电器件和连接，量产容差、供电持续／峰值能力、U9 各轨录音电流预算及上电顺序。 |
| 主控 I²C 与 TDM | 主控型号和端点，实际 IO 保证值、同段 I²C 地址和上拉负载，音频时钟、TDM 寄存器及时序验证，包括 12 脚的单芯片模式接法。 |
| 模拟音源 | 麦克风型号、偏置拓扑、共模与信号幅度，耦合电容在 DC 偏压下的有效值和增益配置。 |
| EDA 与制造 | C365743 符号和封装库比对、实板阻焊与钢网检查、裸焊盘工艺及回流/MSL 条件。 |
| 采购 | 实际板数、贴片模式和备料，嘉立创国内正式库存、库类、封装及当批报价。 |

## 本次审计结果

| 检查 | 结果 |
| --- | --- |
| 电气与布局规格 | 6 条上游要求通过，0 项错误、21 项缺证据。状态为 `blocked`。 |
| BOM 与换料费 | 5 个料号均已计算需求。缺少正式库存与库类证据，共 10 项缺证据。状态为 `blocked`。 |
| G1 | 本次执行了送审检查。规格报告含阻塞项，流程停在草案阶段。 |

## 运行与交接

从 `hw-spec-core` 根目录复跑，命令使用交付包内的 U9 证据。BOM 报告的 `as_of` 可以再次传给 `audit --as-of` 复核本次审计时点。

```powershell
$draft = '.\deliverables\U9_ES7210_Phase1'
& ./skills/hw-arch-planner/render-architecture.ps1 -Project $draft
uv run hw-spec-lint check --project $draft --extracted "$draft\extracted"
uv run lcsc-bom-audit audit --project $draft --extracted "$draft\extracted"
uv run hw-spec-lint gate prepare --project $draft --extracted "$draft\extracted"
```

两项审计完成后分别查看 [规格校验](spec_lint_report.json) 和 [BOM 审计](bom_audit_report.json)。G1 要求两份报告均可送审，再生成评审编号并由人工签核。

