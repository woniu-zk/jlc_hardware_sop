结合你已经落地的 `hw-ds`（[SKILL.md](../skills/hw-ds/SKILL.md)）双轨架构，以及你整理的初步框架（[立创EDA_AI.txt](framework/立创EDA_AI.txt)），我帮你把**基于 Agent 的立创 EDA 专业版（原理图 + PCB）完整 SOP、核心盲区补全、Tools vs. Skills 边界拆分，以及项目分阶段规划**系统梳理出来。

---

## 一、核心架构原则：把 `hw-ds` 的成功范式复制到全链路

你在 `hw-ds` 里已经跑通了一套非常适合硬件 AI 的架构范式，后续原理图和 PCB 阶段**强烈建议沿用同一套底层哲学**：

1. **规格驱动（Intent Spec → Compiler → EDA），绝不让 LLM 裸算坐标**：
   - LLM 擅长理解电路拓扑、查手册约束、做取舍决策；**极不擅长**算精确坐标、控 HTTP 节流、做几何避让。
   - 因此 Agent 只输出**结构化工程规格**（如 `netlist_spec.json`、`pcb_constraints.json`），由**确定性小工具**负责坐标编译、节流写入、回读校验。
2. **双轨制品 + 确定性门禁（Hard Gate）**：
   - 就像 `hw-ds` 的 `spec/*.json`（机器校验）+ `guides/*`（LLM 消费），原理图和 PCB 每阶段之间用**不可变的中间契约文件**衔接，靠脚本硬校验过关才进入下一阶段。
3. **主上下文零污染 + 独立视觉子 Agent**：
   - 原理图/PCB 截图视觉验收统一交给独立多模态子 Agent 执行，只向主 Agent 返回结构化缺陷清单，避免大量图片撑爆主上下文。

---

## 二、对你现有 [立创EDA_AI.txt](framework/立创EDA_AI.txt) 的评估与 4 个关键补漏

你现有的原理图拆解**工程直觉非常准**，尤其是：
- 将 LCEDA 连接/重连/窗口锁定抽成 `lceda-connect`；
- 备份 + UUID 白名单 + 改前 `.enet` 快照抽成 `lceda-lock-target`；
- 明确拒绝一上来做大而全的排版引擎，先拆刚需原子小工具；
- 识别到 LCEDA API 必须做 `650–1000ms` 节流、拦截封装篡改、HTTP 500 停写重连回读防重（`lceda-tx-apply`）；
- 用“期望网表 Spec vs 实际 `.enet` Diff + 包围盒压字检测”做闭环（`lceda-audit`）。

但在上升为“原理图 + PCB 全流程项目”前，有 **4 个必须补齐的缺口**：

1. **缺“离线逻辑网表冻结层”**：不要边读手册边往 LCEDA 写图元。必须先在本地产出 `netlist_spec.json` 并跑离线电气校验（电源预算、I2C 地址碰撞、MCU Strapping/Pinmux 冲突、电平域匹配），**人工确认后再落图**。
2. **缺“立创库差分审计层”（连接 `hw-ds` 的最关键一环）**：立创 `Cxxxxxx` 系统库符号/封装经常与原厂手册有细微偏差（引脚编号错位、Top/Bottom 视图颠倒、缺底部麦克风声学孔/散热过孔阵列/天线净空区）。落图后必须用工具把 LCEDA 器件与 `hw-ds` 的 `guides/pins.csv` 和 `pcb_guide.md` 做自动差分比对。
3. **缺“完整 PCB 设计与嘉立创 DFM/SMT 闭环”**：当前文档止步于原理图视觉验收，缺少 PCB 约束传导、板框结构、模块化预布局、布线策略、DRC/DFM 审单与制造文件校验。
4. **缺“跨阶段契约文件”**：原理图里的“这条线走 2A”、“这组是 90Ω USB 差分”、“MIC 底部要开孔且远离电源噪声”如果只留在聊天记录里，进入 PCB 阶段会全部丢失，必须沉淀为 `pcb_constraints.json`。

---

## 三、Agent 绘制原理图 + PCB 完整 SOP

只有整板需求时，先用 [`hw-design-intake`](../skills/hw-design-intake/SKILL.md) 拆解需求、建立架构草案和初选 BOM。已有可定位料号的 BOM 可以作为资料准备的输入。整板主入口已按[交接实施计划](design-intake/hw-ds-handoff-plan.md)接续手册查找、提取和规格冻结；手册的检索、核验与落盘由 Phase 0 的 `hw-intake` 执行，契约见[器件资料获取契约](design-intake/datasheet-acquisition.md)。

```mermaid
flowchart TD
    Intake["需求拆解、架构草案与初选 BOM"] -.-> P0["Phase 0: 资料准备与手册提取"]
    P0 --> P1["Phase 1: 架构与规格冻结"]
    P1 --> G1{{"人工门禁 G1: 确认架构/BOM/Pinmux/网表Spec"}}
    G1 --> P2["Phase 2: LCEDA连接、安全锁定与库差分审计"]
    P2 --> P3["Phase 3: 原理图分模块编译、节流落图与校验"]
    P3 --> G2{{"人工门禁 G2: 原理图ERC/网表Diff/视觉签收"}}
    G2 --> P4["Phase 4: ECO转PCB、板框结构与叠层规则导入"]
    P4 --> P5["Phase 5: 功能分区、关键器件锁定与模块预布局"]
    P5 --> G3{{"人工门禁 G3: 布局评审 (接口/热/射频/结构)"}}
    G3 --> P6["Phase 6: 关键布线、电源地平面与丝印整理"]
    P6 --> P7["Phase 7: DRC + 嘉立创DFM/SMT审单与生产包校验"]
    P7 --> G4{{"人工门禁 G4: 终版Gerber/BOM/CPL发板确认"}}
```

| 阶段 | 核心动作 | 阶段交付物（契约文件） | 主导者 |
| :--- | :--- | :--- | :--- |
| **需求入口** | 拆解板卡需求，规划初步模块与接口，为关键器件确定可查证的候选料号 | `design_intake.md` | `hw-design-intake` |
| **Phase 0 资料准备** | 用 `hw-intake` 按所选料号获取并核对适用原厂资料，再由 `hw-ds` 批量提取并验证器件规格 | `datasheets_manifest.json`<br>`project_index.json`<br>`bom_hardware_summary.md`<br>`guides/` | `hw-intake` + `hw-ds` |
| **Phase 1 架构与规格冻结** | 根据草案与已验证资料核定电源树、引脚、总线和原理图分页，编写网表与 PCB 约束并审计 | `arch_plan.md`<br>`netlist_spec.json`<br>`pcb_constraints.json` | `hw-arch-planner` + 离线审计工具 + **G1 人工确认** |
| **Phase 2 环境门禁与库审计** | 拉起/重连 Bridge → 备份工程、锁定目标文档 UUID、导出基线 `.enet` → 放置核心 `Cxxxxxx` 器件 → 将 LCEDA 引脚/封装与 `hw-ds` 自动差分核验 | `session_lock.json`<br>`baseline.enet`<br>`lib_diff_report.json` | 桥接/门禁/库差分工具 |
| **Phase 3 原理图闭环** | 按功能模块循环：编译局部拓扑坐标（引出短线+NetLabel/去耦簇/阵列）→ 节流幂等写入 → 跑 ERC + `netlist_spec vs .enet` Diff + 压字检测 → 独立子 Agent 视觉验收 | `sch_audit_report.json`<br>`final.enet` | 原理图编译/事务/审计工具 + 视觉子 Agent + **G2** |
| **Phase 4 PCB 初始化** | 原理图转 PCB（ECO）校验飞线零漏项 → 导入板框/安装孔/结构限高/禁布区 → 配置嘉立创 2/4 层叠层与线宽/间距/过孔/差分规则 → 补全特殊封装特征（声学孔、天线净空、散热阵列） | `pcb_baseline.json`<br>`jlc_rules_applied.json` | PCB 规则编译器 + 门禁工具 |
| **Phase 5 PCB 布局** | 先锁定结构强约束件（USB/按键/屏幕排线/天线/麦克风/定位孔）→ 按原理图功能模块生成 Room 聚拢器件 → 工具自动将去耦电容/ESD/晶振贴近目标引脚摆放 → 检查 3D/高度/热源干涉 | `placement_audit.json` | 布局助手工具 + PCB 架构 Skill + **G3 人工确认** |
| **Phase 6 PCB 布线与铺铜** | **分层优先级**：① 晶振/射频/天线净空 ② 电源大电流主干与回流地 ③ 高速差分/SPI/I2S ④ 普通 GPIO ⑤ 铺铜、缝合过孔、泪滴、丝印整理（详见下方边界说明） | `routing_checkpoint.json` | 规则/丝印工具 + Router/人机协同 |
| **Phase 7 DFM 与发板校验** | 跑全量 DRC → 跑嘉立创 DFM/SMT 工艺核验（基础库 vs 扩展库、最小孔径/环宽、板边距离、盘中孔告警）→ 导出并交叉校验 Gerber + BOM + CPL 旋转角度与位号对齐 | `dfm_report.json`<br>`fab_package_check.json` | PCB 审计 + 生产包校验工具 + **G4 人工确认** |

---

## 四、可复用模块拆解：小工具（Deterministic CLI）vs. Agent Skills

规划项目时，建议把代码库清晰分成 **“4 层确定性小工具（CLI/脚本）”** 和 **“6 个轻量编排 Skills”**。

### A. 可编写为确定性小工具（CLI / Script）的部分

#### Layer 1：离线规格与 BOM 校验层（纯本地 Python，不依赖 LCEDA 进程，最容易测试）
| 工具名 | 职责 | 为什么必须工具化 |
| :--- | :--- | :--- |
| **`hw-ds`**（✅已有） | 原厂手册提取、E01–E12 校验、双轨渲染 | 已验证的高可靠输入基座 |
| **`hw-spec-lint`** | 校验 `netlist_spec.json`：电源域电压匹配、I2C 地址重复、MCU Strapping 引脚冲突、总电流预算、未连接引脚是否显式标记 `NC`、必备去耦电容检查 | 数学和集合运算靠代码 100% 检出，绝不靠 LLM 肉眼看 |
| **`lcsc-bom-audit`** | 核查 BOM 中 `Cxxxxxx` 编号、基础库/扩展库分类（估算立创贴片换料费）、封装与 `hw-ds` 一致性 | 避免画完板才发现停产或用了十几个扩展库导致贴片贵几倍 |

#### Layer 2：LCEDA 桥接与安全事务层（原理图与 PCB 100% 共用）
| 工具名 | 职责 | 对应你的构想与增强 |
| :--- | :--- | :--- |
| **`lceda-connect`** | 探测端口 → 自动后台拉起 Bridge → `edaConnected=false` 自动重连 → 选中目标工程 `windowId` → 输出工程/板卡/页面 UUID 列表 | 对应你文档中的 `lceda-connect` |
| **`lceda-lock-target`** | 自动备份工程副本 → 打开并激活目标页 → 校验 Project/Board/Sheet UUID 白名单 → 导出改前基线快照（原理图 `.enet` / PCB 元数据） | 对应你文档中的 `lceda-lock-target`，扩展支持 PCB 文档锁定 |
| **`lceda-tx-apply`** | 统一事务队列：650–1000ms 节流 + 操作幂等键 + 高危变更拦截（禁止静默改封装/删板框）+ HTTP 500 停写/重连/回读防重 + 失败回滚 | 对应你文档中的 `lceda-tx-apply`，整个 LCEDA 自动化的“保命底盘” |

#### Layer 3：领域编译与几何微工具层（按需拆小，绝不做大而全）
| 工具名 | 适用阶段 | 原子功能（先做刚需） |
| :--- | :--- | :--- |
| **`sch-lib-diff`** | 原理图 | 读取 LCEDA 中已放置器件的符号引脚表，与 `hw-ds` 的 `guides/pins.csv` 逐一比对，自动标出引脚号错位、名称不符、隐藏电源脚遗漏 |
| **`sch-layout-micro`** | 原理图 | 拆成 4 个独立子命令：① `stub-labels`（按引脚真实坐标引出短线 + 贴 NetLabel + 避开反方向）② `decouple-cluster`（自动生成并摆放去耦电容/上下拉标准簇）③ `array-clone`（多通道/多按键/多 LED 阵列复制与编号递增）④ `sheet-frame`（按分区生成模块边框与标题块） |
| **`pcb-rule-compiler`** | PCB | 把 `pcb_constraints.json` + 嘉立创 2/4 层免费/标准工艺参数，编译成 LCEDA 规则配置命令（线宽、线距、过孔尺寸、差分对阻抗表、安全间距） |
| **`pcb-place-helper`** | PCB | ① 按原理图模块将散乱器件聚拢成规整 Room ② 自动将去耦电容/ESD 贴放到对应 IC 电源/信号引脚最近侧 ③ 自动生成板框、NPTH 定位孔、天线全层禁布区、散热过孔阵列 |
| **`pcb-silk-clean`** | PCB | 批量统一丝印字号/线宽，自动把压在焊盘/过孔上的位号丝印挪到器件旁空位，保留极性点与 Pin 1 标识 |

#### Layer 4：自动化审计与生产验证层（闭环验收核心）
| 工具名 | 适用阶段 | 核心校验项 |
| :--- | :--- | :--- |
| **`sch-audit`** | 原理图 | 对应你文档的 `lceda-audit` 增强版：① LCEDA ERC 结果抓取 ② **期望 `netlist_spec.json` vs 实际 `.enet` 网表 Diff**（漏连/错连/多连一目了然）③ 单端网络/悬空引脚检查 ④ 文本与器件包围盒（BBox）压字重叠检测 |
| **`pcb-audit`** | PCB | ① LCEDA DRC 结构化汇总 ② **嘉立创 DFM 规则复查**（最小线宽/线距、孔径/焊环、盘中孔费用预警、器件距板边 ≥ 0.5mm/工艺边、特殊器件底部开孔/净空复查） |
| **`jlc-fab-pack`** | 制造交付 | 导出 Gerber + BOM + CPL 坐标文件后做交叉核验：位号 100% 一一对应、SMT 贴片角度偏置提示（特别是二极管/IC/连接器）、无缺失 `Cxxxxxx` 编号、输出发板核对摘要 |

---

### B. 可编写为 Agent Skills（SOP / 领域推理 / 编排层）的部分

Skills 不写重业务逻辑，而是**教 Agent 何时调哪个工具、遵守什么硬件铁律、遇到失败如何降级和求助人类**：

| Skill 名 | 定位与职责 | 消费的上游制品 |
| :--- | :--- | :--- |
| **`hw-design-intake`** | 拆解需求、制定架构草案、输出初选 BOM | 板卡需求、已有 BOM 或指定器件 |
| **`hw-ds`**（✅已有） | 数据手册视觉优先抽取与验证 | 原厂资料；整板批处理可使用 `datasheets_manifest.json` |
| **`hw-arch-planner`** | 核定选型与架构，编写 `netlist_spec.json` 和 `pcb_constraints.json`，执行两项审计并组织 G1 评审 | 已拆解的任务需求、`bom_hardware_summary.md`、`project_index.json` |
| **`lceda-sch-builder`** | 原理图主控 SOP：连 Bridge → 锁目标 → 放核心器件跑 `sch-lib-diff` → 按模块循环（`sch-layout-micro` + `lceda-tx-apply`）→ 跑 `sch-audit` 自动修错直到网表 Diff 为 0 | `netlist_spec.json`、`guides/pins.csv`、`schematic_guide.md` |
| **`lceda-pcb-architect`** | PCB 初始化与布局 SOP：ECO 核验 → `pcb-rule-compiler` 设规则 → 补齐 `pcb_guide.md` 要求的封装特型（声学孔/散热阵/天线净空）→ 先锁结构件再调用 `pcb-place-helper` 做模块预布局 | `pcb_constraints.json`、`guides/pcb_guide.md` |
| **`lceda-pcb-router-review`** | 布线优先级规划与 DRC/DFM 修复闭环：决定哪些走线由脚本/自动布线完成、哪些关键网络需人工介入；读 `pcb-audit` 和 `jlc-fab-pack` 报告逐条根因修复 | `pcb_constraints.json`、`pcb_audit_report.json` |
| **`hw-visual-inspector`** | **独立多模态子 Agent Skill**：接收原理图页截图或 PCB 2D/3D 视图，专查“代码难发现的人类视觉问题”（走线绕远/交叉丑陋、文字遮挡、接口朝向反了、天线附近有铜皮、极性丝印歧义），只返回精简 JSON/列表缺陷单 | 截图 PNG（绝不进入主 Agent 上下文） |

---

## 五、关于 PCB 自动化的务实边界（避坑指南）

规划项目前，有一个关键现实要提前对齐，避免把精力耗死在不可控环节：

- **原理图阶段（可做到 85%–95% 自动化）**：立创 EDA 原理图本质上是规整网格 + NetLabel 拓扑连接，只要补齐 `netlist_spec` + `sch-lib-diff` + `sch-layout-micro` + `lceda-tx-apply` + `sch-audit`，Agent 可以端到端画出非常干净、零电气错误的原理图。
- **PCB 阶段（强烈建议“自动化重工 + 人机协同精修”）**：
  - **高 ROI、必须自动化**：封装核验与特型补全（开孔/净空/散热过孔）→ 嘉立创叠层与规则导入 → 模块化 Room 聚拢与去耦电容贴近摆放 → 丝印整理 → DRC/DFM/CPL 全自动审单。这部分占了 PCB 70% 的繁琐工作和 90% 的低级翻车点。
  - **低 ROI、不要硬让 LLM 手搓**：高密度复杂板子的**全自动逐段走线坐标计算**（尤其是多组高速差分绕等长、复杂 BGA/QFN 逃逸）。建议采用 **混合路线**：简单电源/局部模块或低密度板可走自动布线（LCEDA 内置 / Specctra DSN 对接 Freerouting）+ 规则约束；高密度关键信号留一个清晰的“人工精修检查点”，修完后再交回给 Agent 跑 `pcb-audit` + `jlc-fab-pack` 收口。

---

## 六、项目仓库结构与分阶段落地路线图

### 推荐项目结构（Monorepo 或多独立 Skill/CLI 包）
```text
jlc-hardware-agent/
├── docs/                          # 架构设计、Schema 契约规范 (netlist_spec / pcb_constraints)
├── packages/
│   ├── hw-ds/                     # ✅ 已完成：数据手册双轨提取器
│   ├── hw-spec-core/              # Phase 1：共享规格、hw-spec-lint 和 lcsc-bom-audit
│   │   └── skills/hw-arch-planner/
│   ├── lceda-bridge-kit/          # 基础设施层：lceda-connect + lceda-lock-target + lceda-tx-apply
│   ├── lceda-sch-kit/             # 原理图层：sch-lib-diff + sch-layout-micro + sch-audit
│   └── lceda-pcb-kit/             # PCB层：pcb-rule-compiler + pcb-place-helper + pcb-silk-clean + pcb-audit + jlc-fab-pack
└── skills/
    ├── hw-design-intake/         # 需求拆解与初步选型
    ├── hw-ds/                     # ✅ 已完成
    ├── lceda-sch-builder/
    ├── lceda-pcb-architect/
    ├── lceda-pcb-router-review/
    └── hw-visual-inspector/
```

### 建议迭代节奏（按投入产出比排序）
1. **Milestone 1（稳固底盘，最快见效）**：完成 `lceda-bridge-kit`（`lceda-connect` + `lceda-lock-target` + `lceda-tx-apply`）。先把“连得稳、写不炸、可回滚”彻底打牢。
2. **Milestone 2（打通原理图全自动闭环）**：定义 `netlist_spec.json` 契约，实现 `hw-spec-lint`、`sch-lib-diff`、`sch-layout-micro`（先做引脚短线+NetLabel 和去耦簇）、`sch-audit`（重点做 `.enet` Diff），配合 `hw-arch-planner` + `lceda-sch-builder` 使用用户提供的器件资料和提取产物跑通一整块真实板子。
3. **Milestone 3（打通 PCB 规则、预布局与 DFM 审单闭环）**：定义 `pcb_constraints.json`，实现 `pcb-rule-compiler`、`pcb-place-helper`、`pcb-audit`、`jlc-fab-pack`，加上 `hw-visual-inspector` 子 Agent。
4. **Milestone 4（进阶增强）**：补充 `pcb-silk-clean`、复杂阵列模板，以及探索部分模块自动布线或与外部布线器的桥接。

---

如果你认可这个总体蓝图，接下来我们可以从以下任意一个切入点立刻往下细化：
1. 把这份全景 SOP 和模块拆解沉淀成正式的架构规划文档保存到 `docs/`；
2. 先设计 **Milestone 1（`lceda-bridge-kit` 三个工具的 CLI 接口与状态机）**；
3. 先设计 **核心跨阶段契约 Schema（`netlist_spec.json` + `pcb_constraints.json`）**，把它和 `hw-ds` 的现有输出严格对接起来。
