# 立创 EDA 硬件设计工作流

> **#嘉立创EDA AI生态热身赛** · [在 B 站观看项目视频](https://www.bilibili.com/video/BV1kDyNzSEo7/)

这个项目为立创 EDA 专业版的整板设计提供一套可复用的工作流。它把硬件需求、器件选型和数据手册整理成可追溯、可校验、可交接的设计规格，让工程师和 Agent 在画原理图、布板前就能评审关键决策。安装后，在目标硬件项目中使用 `lceda-design` 即可从需求推进到 G1 人工评审。

## 项目能做什么

1. **Phase 0 · 需求与器件资料**。将整板需求整理成初选物料清单（BOM），按料号获取并核验数据手册，提取引脚定义、封装和设计约束，保留原始资料的出处。
2. **Phase 1 · 架构与规格冻结**。规划功能模块、电源和接口，产出架构方案 `arch_plan.md`、网表规格 `netlist_spec.json` 和 PCB 约束 `pcb_constraints.json`。随后运行规格校验和 BOM 审计，将检查结果交给评审者。
3. **G1 · 人工评审**。默认流程提交 `g1_review.html`，汇总待确认的问题、审计结果和可用的架构图。必要信息缺失时等待补齐，检查通过后等待对本轮评审编号的明确批准。

## 为什么要在绘图前做这些检查

- **把问题留在容易修改的阶段**。在规格阶段就可以检查引脚分配、同一 I²C 总线上的地址冲突，以及 BOM 料号与设计封装是否匹配，降低问题拖到布板或打样才暴露的风险。
- **让团队能复核和交接**。评审者可以沿着设计规格和审计记录回查手册依据，并按评审编号确认对应的设计与报告版本。关键规格或审计证据变化时，重新送审。

## 当前进度与使用入口

当前默认流程覆盖 Phase 0 和 Phase 1。立创 EDA 原理图、PCB 布局布线及生产包校验属于后续路线图。[完整工作流与路线图](docs/Architecture.md) · [Phase 1 工具实现规格](docs/phase1-hardware-tools-implementation-spec.md)

例如，从零做一块 **ESP32-S3 最小系统板**时，可以先告诉 Agent 板子的用途、供电方式和所需接口，并提供已选定的器件料号（如有）。评审时会拿到架构方案、网表与 PCB 约束、两份审计报告，以及汇总本轮评审内容的 `g1_review.html`。[项目级安装与使用](docs/one-sentence-usage.md) · [样例项目](#样例项目)

| 目录 | 内容 |
| --- | --- |
| [docs/](docs/) | 架构规划、[项目需求](docs/需求.md)和[早期 SOP](docs/framework/立创EDA_AI.txt)；器件资料获取契约见[datasheet-acquisition.md](docs/design-intake/datasheet-acquisition.md)。 |
| [packages/hw-ds/](packages/hw-ds/) | Phase 0 的数据手册提取 CLI（离线、确定性）。工作流入口在 [skills/hw-ds/](skills/hw-ds/SKILL.md)。 |
| [packages/hw-intake/](packages/hw-intake/) | Phase 0 的资料获取 CLI `hw-intake`：按固定 provider 顺序检索、核验身份、原子落盘并记账到 `datasheets_manifest.json`。 |
| [packages/hw-spec-core/](packages/hw-spec-core/) | Phase 1 共享规格、`hw-spec-lint`、`lcsc-bom-audit` 和 [hw-arch-planner](packages/hw-spec-core/skills/hw-arch-planner/SKILL.md)。 |
| [packages/lceda-bridge-kit/](packages/lceda-bridge-kit/) | 预留立创 EDA 连接、目标锁定和写入事务工具。 |
| [packages/lceda-sch-kit/](packages/lceda-sch-kit/) | 预留原理图库差分、布局和审计工具。 |
| [packages/lceda-pcb-kit/](packages/lceda-pcb-kit/) | 预留 PCB 规则、布局、丝印、审计和生产包工具。 |
| [skills/](skills/) | 维护 [`hw-design-intake`](skills/hw-design-intake/SKILL.md) 和 `hw-ds`，预留原理图编排、PCB 编排与视觉验收 Skill。 |
| 外部资料目录 | 当前设计的器件手册目录和 `hw-ds` 提取输出目录。仅有需求时可以先整理初选 BOM，再按料号准备资料。 |
| [deliverables/](packages/hw-spec-core/deliverables/) | U9 ES7210 的 Phase 1 示例交付。 |
| [archify/](archify/) | 外部 Git 子模块，供 Phase 1 渲染 HTML 架构图。需要渲染时执行 `git submodule update --init archify`。 |

从需求开始时，可先使用 `hw-design-intake`。整板主入口（`lceda-design`）已按[交接实施计划](docs/design-intake/hw-ds-handoff-plan.md)接续手册查找、提取和规格冻结。

## 让 Agent 自动下载安装

在 Windows 上，用支持终端和联网的 Agent 打开**目标硬件项目**，复制下面整段提示词发给它。默认安装到当前项目，也可以在提示词中指定其他项目的绝对路径。

```text
请实际执行以下步骤，在当前打开的硬件项目中下载安装立创 EDA 硬件设计工作流（lceda-design）：

1. 将当前项目根目录作为安装目标，在 Windows PowerShell 中检查 Git、uv 和 Python 3.11+。缺少依赖时，先安装到可用状态，再继续。
2. 将 https://github.com/woniu-zk/jlc_hardware_sop.git 克隆到目标项目下的 tools/jlc_hardware_sop。若该目录已经是此仓库的检出，直接复用。将工具仓库的绝对路径记为 $toolRoot。
3. 执行 `git -C $toolRoot -c submodule.hw-intake.url=https://github.com/tt-a1i/hw-intake.git submodule update --init -- packages/hw-intake`，检出仓库指定版本的必需子模块。如果本机通过 SSH 访问该子模块，去掉 `-c` 及其后的 URL 配置项，使用仓库自带的 SSH 地址重试。
4. 将目标项目的绝对路径记为 $projectRoot，执行 `& (Join-Path $toolRoot 'scripts/install.ps1') -Project $projectRoot`。如果项目已有配置或技能文件，先核对已有安装，保留用户的设置。
5. 确认目标项目中有 `.lceda-design.json` 和 `.agents/skills/lceda-design/SKILL.md`，并用工具仓库内的 `bin/hw.ps1` 运行 `doctor`、`intake schema bom`、`lint schema netlist`。报告安装位置和每项检查的结果。遇到必须由我完成的 GitHub 授权或系统授权时，指出具体卡在哪一步。
```

安装完成后，在目标项目中可以对 Agent 说“使用 `lceda-design` 从零设计一块 ESP32-S3 最小系统板，做到 G1 待批准”。更多安装选项见[项目级使用说明](docs/one-sentence-usage.md)。

## 样例项目

可以将 `jlc_hs_test` 作为目标硬件项目，试用上面的 Agent 安装流程。[访问 GitHub 样例仓库](https://github.com/woniu-zk/jlc_hs_test)

```powershell
git clone git@github.com:woniu-zk/jlc_hs_test.git
```

### 同一需求下的 PCB 对比

两个 AI 设计使用相同的硬件需求，均为 **56.5 × 29.5 mm 四层 ESP32-PICO-V3 最小系统板**，搭配 1.47 英寸 ST7789 显示屏、MPU-6050 和 USB-C / CP2102 烧录接口。[需求与测试工程](https://github.com/woniu-zk/jlc_test/tree/69c7cba7daa5ac0ae2c20d4a7217784994e72149)

| 使用 SOP · `jlc_hs_test` | 未使用 SOP · `jlc_not_hs_test` |
| --- | --- |
| ![使用 SOP 的 ESP32-PICO-V3 PCB 顶面](docs/assets/esp32-pico-v3-with-sop.png) | ![未使用 SOP 的 ESP32-PICO-V3 PCB 顶面](docs/assets/esp32-pico-v3-without-sop.png) |

两图由各自的 Gerber 以同一比例渲染，显示顶层铜、焊盘、顶层丝印和钻孔。SOP 版的主控位于左侧，USB-C 位于右下区域。未使用 SOP 的版本将主控放在右上，USB-C 靠左边缘。

| 对比项 | 使用 SOP | 未使用 SOP |
| --- | --- | --- |
| EDA 工程规模 | 6 页原理图，113 个器件 | 3 页原理图，64 个器件 |
| EDA 检查记录 | ERC 0 错误、DRC 0 项、0 条飞线 | ERC 0 电气错误、DRC 0 项、0 条飞线 |
| 评审与制造资料 | 有手册依据、网表规格、PCB 约束和 G1 审核记录。已导出验证用 Gerber，并用嘉立创 DFM 记录焊盘间距、孔环和阻焊等问题，制造放行待完成。 | 已导出并校验 Gerber、BOM、贴片坐标和装配图。制造说明记录了数字设计检查结果和待做的实板测试。 |
| 复核入口 | [EDA 工程](https://github.com/woniu-zk/jlc_test/blob/69c7cba7daa5ac0ae2c20d4a7217784994e72149/jlc_hs_test/hardware/esp32-pico-v3-mini/eda/ESP32-PICO-V3%20Mini%20SOP.eprj3) · [G1 审核记录](https://github.com/woniu-zk/jlc_test/blob/69c7cba7daa5ac0ae2c20d4a7217784994e72149/jlc_hs_test/hardware/esp32-pico-v3-mini/human_review.md) · [PCB 与 DFM 检查记录](https://github.com/woniu-zk/jlc_test/blob/69c7cba7daa5ac0ae2c20d4a7217784994e72149/jlc_hs_test/hardware/esp32-pico-v3-mini/eda/%E5%B7%A5%E7%A8%8B%E6%A3%80%E6%9F%A5%E8%AE%B0%E5%BD%95.md) | [EDA 工程](https://github.com/woniu-zk/jlc_test/blob/69c7cba7daa5ac0ae2c20d4a7217784994e72149/jlc_not_hs_test/ESP32-PICO-V3-Mini/esp32-pico-v3-mini.eprj3) · [制造说明](https://github.com/woniu-zk/jlc_test/blob/69c7cba7daa5ac0ae2c20d4a7217784994e72149/jlc_not_hs_test/ESP32-PICO-V3-Mini/fabrication/%E5%88%B6%E9%80%A0%E8%AF%B4%E6%98%8E.md) |

这个案例展示了 SOP 如何把设计取舍和待验证事项保留到工程交接。例如，USB-C 电流档位、掉电隔离和液晶批次验证都能从评审记录回查。两版的器件方案和制造检查范围不同，实板表现仍待验证。[设计取舍与首件验收记录](https://github.com/woniu-zk/jlc_test/blob/69c7cba7daa5ac0ae2c20d4a7217784994e72149/jlc_hs_test/hardware/esp32-pico-v3-mini/g1_gap_closure.md)

## 从仓库根目录运行

需要 Python 3.11 或更新版本及 uv。

```powershell
uv run --project packages/hw-ds hw-ds --version
uv run --project packages/hw-intake hw-intake doctor
uv run --project packages/hw-spec-core hw-spec-lint schema netlist
uv run --project packages/hw-spec-core lcsc-bom-audit schema snapshot
```

```powershell
uv run --project packages/hw-ds --extra dev pytest packages/hw-ds
uv run --project packages/hw-intake --extra dev pytest packages/hw-intake
uv run --project packages/hw-spec-core --extra dev pytest packages/hw-spec-core
```
