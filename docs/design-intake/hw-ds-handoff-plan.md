# 需求入口与器件资料交接实施计划

本计划供后续实施 Agent 使用。[`hw-design-intake`](../../skills/hw-design-intake/SKILL.md) 已能整理需求、架构草案和初选 BOM。[`hw-ds`](../../skills/hw-ds/SKILL.md) 已能规划批量提取、校验规格并生成索引。待实施的工作是让 [`lceda-design`](../../.agents/skills/lceda-design/SKILL.md) 连接这些入口，并将核对后的产物交给 [`hw-arch-planner`](../../packages/hw-spec-core/skills/hw-arch-planner/SKILL.md)。

## 1. 接入整板入口

- 在 `lceda-design` 的「取得设计规格」前判断当前输入。如果只有需求或关键料号缺失，调用 `hw-design-intake`。已有可定位料号的 BOM 时，直接处理缺少资料的项。已有 `extracted` 时，按本板当前位号与所选器件核对后接续。已有阶段规格的单阶段任务沿用当前接续流程。
- 向资料准备流程传递实际设计目录、`design_intake.md` 或已有 BOM，以及已选主料号。记录缺项影响的模块，允许并行推进有足够证据的部分。

## 2. 准备 `hw-ds` 批量输入

- 资料获取由 Phase 0 的 `hw-intake` 按固定 provider 顺序执行（立创商城 → 目标仓库 → 互联网 → 用户补充），契约见[器件资料获取契约](datasheet-acquisition.md)。缺 C 号的条目先由 `hw-intake` 从立创 EDA 系统库补号（需编辑器在线，`--no-lceda` 可关闭）。`lceda-design` 只在 `needs_human` 时补检索，并把确认过的链接或文件交回 `hw-intake add --url` / `add --file` / `adopt`。
- 由 `hw-intake` 生成或更新 `datasheets_manifest.json`（v2）供 `hw-ds batch-plan` 读取。人工需要保证 `designator`、`model`、`manufacturer`、`lcsc_id`（已知时）、`package`、`role`（适用时）、`filename` 正确；`source`、`identity`、`attempts` 由工具写入，不要手改。`filename` 相对传入的 `<src_dir>`；未找到文件的已选器件保留条目，使用 `ok: false` 和 `error` 写明原因。尚无完整料号的项目保留在初选文档的待处理项中。备选器件仅在确定采用后进入当前板的位号清单。
- 在工具仓库使用 `uv run --project packages/hw-ds hw-ds batch-plan <src_dir> -o <extracted>`。按提取 Skill 处理待提取、需重新同步及可复用的条目，最后执行 `hw-ds build-project-index <extracted>`。沿用现有验证及子 Agent 调度契约。

## 3. 核对结果并交给规格冻结

- 用本次 BOM 逐项核对 `project_index.json` 的 `by_designator` 和可用的 `by_lcsc_id`，确认索引指向当前选中的型号、后缀和封装。核对 `missing_datasheets`、`failed_or_unverified` 及相关器件的来源冲突。索引通过体现提取产物的校验状态，料号和封装匹配仍需核对。
- 关键证据缺失时，记录位号、料号、缺少的规格、已查来源及受影响的连接或约束。主 Agent 补找资料，或在设计允许时重新选型；换料后更新 BOM 和清单，重新核对受影响的提取结果。可独立验证的规格可以继续编写，未决证据按现有流程进入 `gaps` 和审计。
- 向 `hw-arch-planner` 传入当前的任务需求、架构草案、初选 BOM、设计工作目录、`extracted` 实际路径及未决项。更新 planner Skill 的交接说明，保留其已有输入路径和规格冻结流程。两项审计就绪后准备 G1 评审，收到当前编号的人工批准，再登记并验证。

## 验收场景

| 场景 | 应观察到的结果 |
| --- | --- |
| 只有板卡需求，目录没有 BOM 和手册 | 入口能产生初选交接，再按主选料号查找并准备清单。能够获取资料且审计就绪时，停在 G1 待批准。 |
| 已有 BOM 或已验证 `extracted` | 复用匹配的输入，只补缺项，不重复要求用户提供已有资料。 |
| 手册缺失，或索引指向同系列不同后缀或封装 | 记录受影响位号，继续独立项目，阻止依赖该证据的规格冻结。 |
| 手册缺失、身份不符或目标文件被改动 | `hw-intake` 返回退出码 `3` 与 `needs_human`/`conflict`，失败码随清单进入 `missing_datasheets` 与板级摘要；可疑文件不落在 `<src_dir>`。 |
| 提取后换料 | 当前位号使用新料号的证据，受影响的规格及审计重新核对。 |
| 独立提取用户已提供的单器件手册 | `hw-ds` 仍可直接进入提取流程。 |

统一检索下载已由 Phase 0 的 `hw-intake` 实现，契约见[器件资料获取契约](datasheet-acquisition.md)；`hw-ds` 保持离线、可单测。整板 BOM 覆盖率与变体匹配的强制检查仍按复现场景增加程序接口。交接尚未接入主入口时，将其标记为计划状态。
