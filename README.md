# 立创 EDA 硬件设计工作流

项目把器件手册提取、硬件规格冻结、原理图和 PCB 流程组织在同一个仓库。阶段职责和交付契约见 [架构规划](docs/Architecture.md)，Phase 1 工具设计见 [实现规格](docs/phase1-hardware-tools-implementation-spec.md)。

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
