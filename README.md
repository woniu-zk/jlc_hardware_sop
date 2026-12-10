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
