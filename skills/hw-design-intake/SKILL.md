---
name: hw-design-intake
description: 将整板硬件需求整理为需求清单、架构草案和可按料号查找原厂手册的初选 BOM，写出机器可读的 design_intake.bom.json 并由 hw-intake import-bom 生成 datasheets_manifest.json 供 hw-ds 批量提取，并在提取后核对 project_index.json、把交接包交给 hw-arch-planner 规格冻结。用于只有需求、关键器件尚未选定或已有 BOM 存在选型缺口的设计，在 hw-ds 手册提取前生成批量清单，并在提取后核对索引、交接 hw-arch-planner 规格冻结。
---

# 硬件需求与初步选型

先确认本次设计的目标和已有输入。沿用用户指定的器件、可用的 BOM、位号和设计约束。若已有足够定位手册的料号，直接按这些料号交接资料准备，仅补齐影响下一阶段的缺项。

## 判断本次输入

按现有输入选择起点，只补齐缺项，不重复要求用户提供已有资料：

1. **只有需求或关键料号缺失**：从下方需求整理开始，先产出初选交接。
2. **已有可定位料号的 BOM**：保留该 BOM，只处理缺少资料的项和选型缺口。
3. **已有已验证的 `extracted`**：按本板当前位号与所选器件核对 `project_index.json` 后接续，不重复提取。
4. **已有阶段规格的单阶段任务**：沿用当前接续流程，不重做初选。

需要写入设计目录时，以本次任务给出的实际设计目录、手册目录和 `extracted` 目录为准。未给出路径时先在目标项目中查找，不假定本 Skill 所在仓库的 `datasheets/`、`extracted/` 或其他示例目录存在。当前任务只允许只读检查时，在回复中提供与 `design_intake.md` 相同的交接内容。

## 整理需求、架构和初选 BOM

1. 从需求提取功能、外部接口、供电、工作条件、板框与装配要求，以及用户给出的成本或供货约束。区分硬性要求、可调整的假设和待确认项。描述与指定型号或约束冲突时，保留原要求，标明冲突会影响哪些模块或选型。继续处理可以独立推进的部分。
2. 按功能划分模块，记录每个模块的输入、输出、供电和连接关系。给出初步电源树及可由需求推导的负载预算，标明仍需证实的接口电平、供电能力、引脚复用和机械配合。用户允许时按可逆假设推进。只有当缺失的用户决策会阻塞相关选型时，才询问该决策。
3. 为需要器件证据的项确定主选；有具体取舍时再列备选。比较与当前设计相关的功能、工作条件、封装、供货渠道和装配适配性。已有指定器件优先沿用，技术冲突时列出原因与可行候选，等必要的用户决策再更换。料号须保留可查证的制造商完整订购型号及后缀；封装、立创 C 号和供货状态按实际证据记录，无法确认时标为待核实。公开产品资料可用于定位候选，并记录来源链接与后续需要核对的事实。
4. 有可写设计目录时，把结果写入该目录的 `design_intake.md`。记录每个模块对应的需求和候选器件，初选 BOM 每项填写位号或临时位号、模块与用途、主选制造商及完整料号、封装、已知立创 C 号、选型依据和待核实项。备选、尚无完整料号的项目以及用户待决项应能从交接内容中直接识别。
5. 在 `design_intake.md` 中加「交接摘要」小节：需求与硬性约束／可调假设／待确认项、模块接口与电源树、初选 BOM、备选与待决项、缺项影响的模块、下一步入口（资料准备或规格冻结）。每个缺项都要记录影响的模块，允许并行推进证据充足的部分。

## 生成 datasheets_manifest.json

资料获取由 `hw-intake` 按固定 provider 顺序执行（立创商城 → 目标仓库已有手册 → 互联网 → 用户补充），契约见[器件资料获取契约](../../docs/design-intake/datasheet-acquisition.md)。本 Skill 只决定要哪颗料号、封装和用途，不手工重复查找顺序，也**不手写 `datasheets_manifest.json`**。优先沿用目标项目已有的手册目录；没有时在目标项目创建 `datasheet/`。

先把初选 BOM 写成机器可读的 `design_intake.bom.json`（与 `design_intake.md` 同目录，BOM v1；schema 见 `packages/hw-intake/schema/bom.v1.schema.json` 或 `hw-intake schema bom`）。每颗已选器件一条或若干条：

| 字段 | 内容 |
| --- | --- |
| `designators` | 位号数组，如 `["U5"]`、`["D3","D4","D5"]`；元素也可写 `"D3-D5"`，工具会展开 |
| `model` | 制造商完整订购型号（含后缀） |
| `manufacturer` | 制造商；未知时省略 |
| `lcsc_id` | 已知立创 C 号，如 `C2913202`；未知时省略 |
| `package` | 封装（如 `QFN-32`），作为身份核验的比对靶；未知时省略 |
| `role` | 模块与用途（适用时） |
| `category` | 器件类别（可选，用于分组） |
| `assembly` | `jlc_smt`（默认）/`lcsc_purchase`/`self_supplied`/`dnp`；`dnp` 不进清单 |
| `needs_datasheet` | 默认 `true`；通用无源件等不需要手册时显式写 `false` |

规则：
- 同一型号可以写成多条位号行，工具按型号合并；同型号的 `manufacturer`/`package`/`lcsc_id` 必须一致，同一 C 号不能对应两个型号，否则 `import-bom` 退出码 2。
- BOM 只提供定位事实：不要写 `filename`、`ok`、`source`、`identity`、`attempts`，这些由 `hw-intake` 生成（`filename` 由 `fetch` 按 `<src_dir>` 相对路径写入）。
- 尚无完整料号的项目保留在 `design_intake.md` 的待处理项，不要塞进 BOM 让工具猜。
- 备选器件仅在确定采用后进入当前板的位号清单。
- 清单只是定位和交接提示，不是规格来源。清单与适用原厂手册冲突时以手册为准，并记录差异。

```powershell
uv run --project packages/hw-intake hw-intake import-bom <src_dir> --bom <design_dir>/design_intake.bom.json
uv run --project packages/hw-intake hw-intake fetch <src_dir> --accept exact
uv run --project packages/hw-intake hw-intake add <src_dir> --designator U5 --model <完整料号> --url <已确认链接>
uv run --project packages/hw-intake hw-intake adopt <src_dir>
```

- `import-bom` 写出 `ok:false` 骨架（`error:"pending acquisition"`），再由 `fetch` 填 `filename`/`source`/`identity`/`ok`。
- `import-bom` 退出码 3 表示 BOM 中已消失的旧条目（默认保留并告警）；确认是设计变更后加 `--prune` 重跑，旧手册会归档到 `_superseded/`。
- 清单以 UTF-8（无 BOM）保存；带 BOM 时 `batch-plan` 会报 JSON 解码错误。
- 未找到文件的已选器件保留条目，`fetch` 的失败原因会被透传到 `missing_datasheets`。

## 请求 hw-ds 提取并重建索引

先确认每个已选料号都有 `filename` 且文件确实存在（即 `hw-intake fetch` 报 `resolved`/`cached`）；缺失项会进入 `missing_datasheets`，不要用相似型号顶替。在工具仓库根目录执行以下命令。提取、重新同步和子 Agent 调度按 [`hw-ds`](../hw-ds/SKILL.md) 的现有契约处理，不在本 Skill 重复实现：

```powershell
uv run --project packages/hw-ds hw-ds batch-plan <src_dir> -o <extracted>
# 按 hw-ds SKILL 处理 extract / resume_or_retry / resync_required，例如：
# uv run --project packages/hw-ds hw-ds sync <extracted> --src-dir <src_dir> --only-stale
uv run --project packages/hw-ds hw-ds build-project-index <extracted>
```

- 清单有变更后先重跑 `batch-plan`，再执行 `build-project-index`。索引中的 `missing_datasheets` 来自 `batch_plan.json`，跳过重跑会得到过期结果。
- 用户只为单个器件提供手册时，仍可按 hw-ds Mode B 直接提取，不强制整板清单。

## 核对索引并交接规格冻结

1. 用本次 BOM 逐项核对 `<extracted>/project_index.json` 的 `by_designator` 和可用的 `by_lcsc_id`，确认索引指向当前选中的型号、后缀和封装：
   - `part_number` 与 `parts[part_slug].selected_variant` 对应完整订购型号及后缀；
   - `package_or_connector` 对应封装；
   - `device_class` 与所选器件的功能类别一致；
   - `lcsc_id` 与 BOM 一致；
   - `status` 为 `verified`。
2. 核对 `missing_datasheets`、`failed_or_unverified`（含 `stale_guides`）以及相关器件的来源冲突（`critical_alerts` 与提取产物的 `source_conflicts`）。索引通过只说明提取产物的校验状态；料号和封装是否匹配本次选型仍要按清单依据核对。
3. 关键证据缺失时，记录位号、料号、缺少的规格、已查来源及受影响的连接或约束。主 Agent 补找资料，或在设计允许时重新选型。换料后更新 BOM 和清单，并重新核对受影响的提取结果。可独立验证的规格可以继续编写，未决证据按现有流程进入 `gaps` 和审计。
4. 换料后重建索引前，把被替换器件的旧 part 目录从 `<extracted>` 顶层删除或移出（例如归档到不含 `manifest.json` 的子目录），避免 `by_designator` 仍解析到旧料号。
5. 把以下交接包交给 `hw-arch-planner`，由其启动 Phase 1：
   - 本次任务需求，以及「交接摘要」中的架构草案；
   - 初选 BOM（`design_intake.md`）；
   - 设计工作目录；
   - `extracted` 的实际路径；
   - 未决项（缺资料、待确认、换料影响）；
   - 当前评审所需的来源与审计信息。
6. G1 评审的准备、批准登记与验证由 `hw-arch-planner` 负责，本 Skill 不代替审计或批准。

## 状态与范围

架构草案和 BOM 的状态是初选。物理引脚、外围接法、封装焊盘、关键电气参数和 PCB 约束须在适用资料核对后进入规格冻结。用户明确要求的交付范围到初选为止时，返回初选结果、待核实项和缺项影响的模块。
