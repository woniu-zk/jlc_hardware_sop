---
name: lceda-design
description: Use for hands-on EasyEDA Pro or 嘉立创 EDA 专业版 design tasks, including 绘制或修改原理图、原理图同步到 PCB、PCB 布局布线、ERC、网表核对和 DRC as part of design review or delivery. Also use for 从零做板的 Phase 0/1 前置工作（需求→初选 BOM→手册获取→提取→规格冻结），默认停在 G1 待批准. Also use when explicitly invoked as $lceda-design. General EDA terminology questions and standalone datasheet lookups are outside its scope.
---

# 嘉立创 EDA 原理图与 PCB 设计

由当前 Agent 负责用户请求的阶段。整板任务从设计规格推进到原理图和同一工程的 PCB。单阶段任务从指定工程和现有制品接续。先核对目标工程、板或原理图页及输出位置，写入范围由当前任务授权确定。

## 0. 路径与范围（启动时先判断）

本 Skill 有两处运行位置，启动时先判断，再动手：

1. **被安装到其他项目**（存在 `<项目根>/.lceda-design.json` 或 `$HOME/.dsh/lceda-design.json`）：
   - `tool_root`、`hw`、`design_root`、`defaults` 以配置为准；
   - 所有命令用 `& "<hw>" <group> ...`，不依赖当前目录，也不再用 `uv run --project`；
   - 设计目录 = `<项目根>/<design_root>/<board-slug>/`，产物只写这里；
   - 默认 `scope=phase0-1`、`stop_at=g1`，不启动或修改立创 EDA 工程；
   - 没有 `requirements.md` 时先生成模板，把用户描述与可逆假设写入；阻塞选型的问题合并到 G1 一次问。
2. **直接在工具仓库内使用**（没有配置文件）：沿用下方相对路径和 `uv run --project`，也可改用仓库根的 `bin/hw.ps1` 入口以避免依赖当前目录；设计目录必须由用户给出，不得写入工具仓库；此时 `tool_root` 就是本仓库根。

`ask_policy=batch` 时把待确认项攒到 G1 的 `human_review.md`，不要反复打断；`reviewer` 为空时在 G1 前问一次批准人姓名。安装与配置约定见[一句话使用说明](../../../docs/one-sentence-usage.md)。

## 取得设计规格

先判断当前输入，只补齐缺项，不重复要求用户提供已有资料：

- **只有需求或关键料号缺失**：调用 [`hw-design-intake`](../../../skills/hw-design-intake/SKILL.md)，由它整理需求、架构草案和初选 BOM，产出 `design_intake.bom.json`，再由 `hw-intake` 生成 `datasheets_manifest.json`。
- **已有可定位料号的 BOM**：保留该 BOM，只处理缺少资料的项，不重做初选。
- **已有 `extracted`**：按本板当前位号与所选器件核对 `project_index.json` 后接续。
- **已有阶段规格的单阶段任务**：沿用当前接续流程。

向资料准备流程传递实际设计目录、`design_intake.md` 或已有 BOM，以及已选主料号。记录缺项影响的模块，允许并行推进有足够证据的部分。

1. 从目标项目读取已有的 `netlist_spec.json` 和 `pcb_constraints.json`。器件资料目录、规格文件和上游工具路径必须以用户本次任务提供的路径为准。未提供路径时，先在目标项目中查找，不假定本 Skill 所在仓库的 `datasheets/`、`extracted/` 或其他示例目录存在，也不把它们当作跨仓库的输入。读取任何 `project_index.json`、`guides/pins.csv`、`schematic_guide.md` 或 `pcb_guide.md` 前，核对其器件型号、后缀和封装是否匹配本板。对缺少器件证据的条目执行下方查找流程。
2. 缺少所请求阶段必需的规格时，在目标项目的设计工作目录补齐规格。若用户指定了本项目的 Phase 1 工具，则按用户指定的路径读取其说明并运行 `hw-spec-lint check` 和 `lcsc-bom-audit audit`，将设计工作目录与资料目录指向本次设计的数据。报告就绪后准备 G1 评审，收到当前评审编号的明确批准后登记并验证，再进入绘制。需要 Phase 1 规格冻结时，按 [`hw-arch-planner`](../../../packages/hw-spec-core/skills/hw-arch-planner/SKILL.md) 的交接要求传入任务需求、架构草案、初选 BOM、设计工作目录、`extracted` 实际路径和未决项。依赖位于另一仓库时，使用用户指定的工具路径。缺少设计证据时，列明受影响的连接或约束。

### 查找缺失的器件资料

按料号补齐资料由 `hw-intake` 执行；顺序、命名、来源记录与失败处理以[器件资料获取契约](../../../docs/design-intake/datasheet-acquisition.md)为准，不在本 Skill 重复：

1. 先运行 `uv run --project packages/hw-intake hw-intake doctor`，确认当前环境哪些 provider 可用（`lcsc` 免凭据，按 C 号读公开商品页；`search` 在 v1 为 `deferred`）；`lcsc_id_source` 段报告系统库 C 号解析是否可用（依赖编辑器在线，`--no-lceda` 可关闭）。
2. 用已选料号运行 `uv run --project packages/hw-intake hw-intake fetch <src_dir> --accept exact`。缺 C 号的条目会先尝试从立创 EDA 系统库补号（需编辑器在线），解析不到就按原路径进入 `needs_human`。工具按「立创商城 → 目标仓库 → 互联网 → 用户补充」发现候选，核对制造商、完整料号、后缀、封装和已知版本后原子落盘，并把来源、sha256、检索时间和文档版本写入 `datasheets_manifest.json`。
3. 读 `<src_dir>/.intake/acquisition_report.json`：`resolved`/`cached` 直接进入提取；`needs_human` 时由当前 Agent 自行检索，把确认过的链接交给 `hw-intake add --url`，用户提供的文件交给 `hw-intake add --file` 或 `hw-intake adopt`，仍走同一套校验与记账。
4. 仍拿不到适用手册时，告知用户缺失的位号、完整料号、已查来源（报告中的 `attempts`）和缺失的规格；受影响的设计项标为待确认，暂停依赖这些规格的绘制或校验，继续处理可独立完成的部分。不得用相似型号的手册顶替。

系统库与商城商品页检索只用于定位，规格一律以适用的制造商手册为准。

## 绘制并核验原理图

1. 使用 `lceda-pro doctor` 核对编辑器连接。参考[官方 Agent 指南](https://prodocs.lceda.cn/docs/cli-for-ai.md)，按本机 `lceda-pro --help` 和 `lceda-pro doc api` 的结果选择命令及 API。写入前核对会话和目标文档。每批操作检查 CLI 的 `ok` 和 `invoke` 的实际结果。
2. 按规格放置器件及连接，核对符号引脚号、封装焊盘对应和显式 NC。等待编辑器更新后运行 ERC，导出实际网表，按网络比较位号和物理引脚的集合，报告漏连、错连和额外连接。解决阻塞性 ERC 问题和网表差异后再同步到 PCB。

## 同步并核验 PCB

1. 将已核验的原理图变更同步到同一工程的目标 PCB，检查器件、焊盘和网络。仅做 PCB 时先核对现有同步状态。按 `pcb_constraints.json` 和器件指南落实板框、禁布区及适用的叠层、线宽、间距、差分和去耦约束。
2. 完成请求范围内的布局与布线，运行 DRC，复查未布通网络及关键约束。交付请求的工程、报告和导出文件，列出实际检查结果及尚需处理的问题。
