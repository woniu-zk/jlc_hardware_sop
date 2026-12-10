# Phase 1 硬件工具统一实施规格

> 本文是 Phase 1“架构与规格冻结”的实施基线。它将 `hw-spec-lint`、`lcsc-bom-audit` 和 `hw-arch-planner` 统一到一个共享硬件事实模型中，并为后续 Archify 板级框架图输出预留接口。

只有需求的任务先通过 [`hw-design-intake`](../skills/hw-design-intake/SKILL.md) 形成需求清单、架构草案和初选 BOM。Phase 1 使用已拆解的需求和 `hw-ds` 验证后的器件证据，核定架构和设计规格。由主入口传递草案、初选 BOM 和 `extracted` 的接入已按[交接实施计划](design-intake/hw-ds-handoff-plan.md)接入。

## 1. 总目标

Phase 1 交付三个协同但边界清晰的能力：

1. `hw-spec-lint`：离线网表与电气意图校验器；
2. `lcsc-bom-audit`：LCSC/Cxxxxxx BOM、现货、库别、换料费和封装一致性校验器；
3. `hw-arch-planner`：读取统一硬件事实模型，生成板级总览、电源树、信号链、总线拓扑，并组织诊断结果为设计评审材料。

三个工具不得各自维护一套器件、引脚、网络和规则模型，必须共享 Canonical Hardware IR。

```text
原始输入
  ├─ 网表 / 原理图导出
  ├─ BOM CSV
  ├─ 数据手册提取结果
  ├─ LCSC 库存快照
  └─ 人工电气意图 / 设计约束
          ↓
Canonical Hardware IR
          ↓
  ├─ hw-spec-lint
  ├─ lcsc-bom-audit
  └─ hw-arch-planner
          ↓
JSON 诊断 + Markdown 报告 + Archify/HTML 图
```

## 2. 产品边界

第一阶段不实现：

- 原理图编辑器；
- PCB 摆放、布线和 DRC；
- SPICE 仿真；
- 完整 ERC 替代；
- 在线自动下载数据手册；
- 根据型号名称猜测电气特性；
- 在多个工具内部重复解析厂商文件。

> 手册下载不属于 Phase 1：由 Phase 0 的 `hw-intake` 提供，契约见[器件资料获取契约](design-intake/datasheet-acquisition.md)。Phase 1 工具只消费已验证的提取产物。

无法从输入资料确认的事实必须标记为 `unknown`，不能由模型自行补全。

## 3. 共享 Canonical Hardware IR

建议建立独立共享包或模块，例如：

```text
packages/hw-ir/
  schema/
    board-spec.schema.json
    common.schema.json
  src/
    model/
    normalize/
    identity/
    provenance/
  fixtures/
```

具体目录服从现有仓库结构，但 schema、规范化、ID 和来源追踪只能有一个权威实现。

顶层建议：

```json
{
  "schema_version": 1,
  "document_type": "board-spec",
  "project": {
    "id": "sensor_controller",
    "name": "Sensor Controller",
    "revision": "A1"
  },
  "sources": [],
  "components": [],
  "nets": [],
  "regions": [],
  "constraints": [],
  "bom": [],
  "intent": {}
}
```

### 3.1 Component

第一版支持：

```text
mcu / soc / fpga / memory / pmic / regulator / power_input
connector / transceiver / sensor / actuator / clock / protection
level_shifter / analog / passive / testpoint / external / unknown
```

器件至少包含：

- `id`
- `ref`
- `kind`
- `label`
- `mpn`
- `package`
- `value`
- `voltage_domains`
- `pins`
- `sources`
- `confidence`

`confidence` 支持：

```text
verified / derived / assumed / unknown
```

引脚字段：

```json
{
  "id": "u1_pin_12",
  "number": "12",
  "name": "PA9",
  "direction": "inout",
  "electrical_type": "digital",
  "voltage_domain": "3v3",
  "function": "UART_TX",
  "sources": []
}
```

`direction` 支持 `in`、`out`、`inout`、`passive`、`power_in`、`power_out`、`open_drain`、`open_source`、`unknown`。

`electrical_type` 支持 `digital`、`analog`、`clock`、`reset`、`power`、`ground`、`differential`、`mechanical`、`unknown`。

第一版不为电阻、电容、电感、磁珠分别建立复杂模型，统一使用 `passive`，保留 `value`、`package` 和用途标签。

### 3.2 Net

网络是三个工具共享的核心对象：

```json
{
  "id": "net_3v3",
  "name": "+3V3",
  "class": "power",
  "members": [
    { "component": "u1", "pin": "u1_pin_12" }
  ],
  "voltage": {
    "min": 3.2,
    "nominal": 3.3,
    "max": 3.4,
    "unit": "V"
  },
  "current_capacity_mA": 1200,
  "load_current_mA": 480,
  "protocol": null,
  "sources": []
}
```

网络 `class` 支持：

```text
power / ground / digital / analog / differential / clock / reset
bus / control / debug / mechanical / unknown
```

可选属性：`frequency_hz`、`protocol`、`pullup_ohm`、`termination`、`pair_with`、`isolated`、`shielded`、`source`、`sink`、`voltage`、`current_capacity_mA`、`load_current_mA`。

多节点网络必须保留为一个网络对象，不能展开成所有节点两两相连。

### 3.3 BOM 和库存快照

```json
{
  "line_id": "bom_r1",
  "refdes": ["R1", "R2"],
  "quantity": 2,
  "lcsc": "C123456",
  "mpn": "RC0603FR-0710KL",
  "value": "10k",
  "package": "0603",
  "manufacturer": "Yageo",
  "library_class": "basic",
  "sources": []
}
```

`library_class` 支持 `basic`、`preferred`、`extended`、`unknown`。

库存不能直接写死在 BOM IR 中，必须通过带时间戳的 snapshot 关联：

```json
{
  "lcsc": "C123456",
  "snapshot_id": "lcsc-2026-12-10",
  "stock": 842,
  "status": "in_stock",
  "library_class": "basic",
  "freshness": "current"
}
```

没有 snapshot 时只能输出 `inventory-unknown`，不能宣称当前现货。

### 3.4 Provenance

所有关键事实必须可追溯到原始资料：

```json
{
  "kind": "datasheet",
  "path": "datasheets/U1.pdf",
  "page": 34,
  "quote": "IO supply voltage is 3.3 V",
  "sha256": "...",
  "confidence": "verified"
}
```

网表、BOM、数据手册提取结果和人工意图统一使用相同的 source/reference 结构。

## 4. 三个工具的职责边界

### 4.1 hw-spec-lint

输入 Canonical Hardware IR、网表、数据手册提取结果和电气意图，输出 `spec-lint.json`、Markdown 摘要以及供规划器使用的诊断索引。

第一阶段支持：

- 电源轨无来源或无负载；
- 电压域不匹配；
- 稳压器输出能力不足；
- I2C 缺上拉或上拉电压不明确；
- I2C 地址冲突；
- CAN/RS485 缺终端；
- 差分对不完整；
- Strapping 脚缺少默认状态；
- NC 脚被错误连接；
- 输入/输出方向冲突；
- 复位或时钟无来源；
- 去耦电容缺失或用途未知；
- 悬空网络；
- 隔离域跨越没有隔离器件。

结构和引用错误为 error；有明确数值证据的电气冲突按规则配置为 error 或 warning；资料不足只能输出 info/warning；设计者明确标记为 intentional 时不得重复报警，但必须保留意图来源。

每条诊断至少包含：

```json
{
  "code": "spec/voltage-domain-mismatch",
  "severity": "warning",
  "subject": {
    "component": "u1",
    "pin": "u1_pin_12",
    "net": "net_1v8"
  },
  "evidence": {},
  "sources": [],
  "suggested_fixes": []
}
```

### 4.2 lcsc-bom-audit

输入 Canonical BOM、LCSC inventory snapshot、封装/MPN 规范和采购策略，输出 `bom-audit.json`、BOM 审计报告及替代料候选。

第一阶段支持：

- `Cxxxxxx` 格式和存在性；
- snapshot 时间、新鲜度和库存状态；
- 基础库/优选库/扩展库分类；
- 扩展库换料费估算；
- 封装字段一致性；
- MPN 与 manufacturer 一致性；
- RefDes 信息冲突；
- 被动器件 value/package 冲突；
- 关键器件缺少 LCSC 料号；
- 功能兼容的替代料候选。

换料费必须由版本化 policy snapshot 提供，不能硬编码为永远有效的数字。

### 4.3 hw-arch-planner

规划器负责编排和解释，不重复实现 lint 规则。

输入 Canonical Hardware IR、两个审计工具的结果和可选设计目标；输出板级总览、电源树、信号链、总线拓扑、时钟/复位图、风险摘要以及 Archify/HTML 图。

推荐视图：

```text
overview / power / signal / bus / clock-reset / risk
```

布局原则：

- MCU/SoC/FPGA 居中；
- 外部连接器位于边界；
- PMIC 和电源输入位于上方；
- 传感器和模拟前端独立分区；
- 存储器靠近处理器；
- 高速接口靠近连接器；
- 电源网络使用主干和分支；
- 多节点网络不能绘制成难以阅读的完全图；
- 未知关系使用灰色点线；
- 颜色不能作为唯一语义，必须同时使用线型、图标和图例。

## 5. Archify 集成策略

不要先修改通用 architecture schema 来容纳所有硬件细节。建议新增用户可见图类型：

```json
{
  "diagram_type": "board",
  "schema_version": 1
}
```

Board renderer 可以复用现有几何、路由、标签布局、图例、SVG bake、Viewer、finalize、preview、export-svg 和 browser-check 基础设施，但必须保留硬件语义，并让诊断能够定位到 component、pin 和 net。

第一版建议增加：

```text
archify/schemas/board.schema.json
archify/renderers/board/
archify/examples/demo-board.board.json
test/board-schema.test.mjs
test/board-validation.test.mjs
test/board-rendering.test.mjs
```

同时检查图类型注册、validator 生成、doctor、CLI help、preview、render、finalize、export-svg、browser-check、schema 文档和场景路由。

## 6. Phase 1 实施顺序

### Phase 1.0：规格冻结

先读取现有 `Architecture.md`、`hw-ds` 的 schema/提取结果，冻结 Canonical Hardware IR、诊断格式、LCSC snapshot 格式、三个工具边界和三个最小 fixture。

这一阶段不编写复杂 renderer，也不接在线库存客户端。

### Phase 1.1：共享 IR 和规范化

交付：JSON Schema、稳定 ID、输入来源模型、BOM/网表/数据手册事实规范化、validator、正常和故意错误 fixture。

验收：三个工具读取同一份 IR；不重复解析同一份网表；错误能定位到 JSON path；source/provenance 可回溯。

### Phase 1.2：hw-spec-lint

先完成离线规则。验收：正常 fixture 无错误；故意错误 fixture 命中预期规则；每条结果有 code、severity、subject、evidence 和 suggested fix；unknown 不被误报成确定错误；严重级别可配置。

### Phase 1.3：lcsc-bom-audit

先使用 fixture snapshot，不依赖线上接口。验收：料号、库存、库别、封装和换料费均能输出结构化结果；无 snapshot 时输出 unknown；替代料保留兼容性证据和不确定性。

### Phase 1.4：hw-arch-planner

先实现 board overview，再实现 power 或 bus 视图。验收：同一份 IR 能生成总览；能高亮 lint/BOM 风险；能点击器件、引脚、网络查看来源；主路径清晰；电源树和总线拓扑不会变成完全图。

### Phase 1.5：联合报告

统一报告顺序：设计摘要 → 电气规则 → BOM/库存/成本 → 风险排序 → 可点击板级图 → 来源与未确认事项。

## 7. 固定测试 fixture

至少准备三套：

### 正常板卡

包含 USB-C、ESD、PMIC、5V/3.3V/1.8V 电源轨、MCU、SPI Flash、I2C 传感器、CAN 收发器、晶振、复位、连接器以及基础/扩展库 BOM 混合项。

### 故意错误板卡

包含 3.3V 与 1.8V 直连、I2C 缺上拉、CAN 缺终端、电源过载、NC 被连接、Strapping 无默认状态、悬空网络、BOM 封装冲突和过期库存 snapshot。

### 不完整资料板卡

缺少部分数据手册、电流参数、网络信息、库存 snapshot 或封装确认。要求工具输出未知和资料缺口，而不是制造确定结论。

## 8. 测试和验收

每个阶段保留原始 fixture、第一次运行结果、失败诊断、修复结果，以及机器验证和人工视觉验收的区别。

重点测试：schema、稳定 ID、引脚/网络引用、provenance、规则命中、unknown 行为、snapshot 新鲜度、BOM 费用策略、Archify 布局、HTML/SVG 导出和三个工具对同一 IR 的一致性。

不要只通过修改期望值让测试变绿。规则变化必须说明保护的用户结果、证据和兼容性影响。

## 9. Definition of Done

Phase 1 至少满足：

- Canonical Hardware IR 已冻结；
- 三个工具共享同一 IR；
- hw-spec-lint 能离线执行；
- lcsc-bom-audit 能使用 snapshot 执行；
- hw-arch-planner 能生成至少一张板级总览图；
- 至少支持电源树和总线拓扑中的一个；
- 诊断可定位到器件、引脚、网络或 BOM 行；
- 未知数据显式标记；
- 输出包含来源和 snapshot 信息；
- 正常、故意错误、不完整资料 fixture 均有验证；
- Archify 原有图类型保持兼容；
- 没有把当前库存、费用或电气正确性描述成未经证实的事实；
- 没有引入强制联网行为；
- 文档、schema、fixture、测试和示例同步提交。

## 10. 实施纪律

开始行为改变的实现前，遵守现有 `AGENTS.md`、`CONTRIBUTING.md` 和 `REVIEWING.md`，确认 issue、范围和维护者意见。

建议保持小步提交：

1. Canonical Hardware IR；
2. 规范化和 provenance；
3. hw-spec-lint；
4. lcsc-bom-audit；
5. hw-arch-planner overview；
6. power/bus 视图；
7. 联合报告和交互；
8. 后续厂商输入适配器。

第一版最重要的是建立共享事实模型和可靠诊断，不要同时扩展所有图形、所有厂商格式和所有在线接口。
