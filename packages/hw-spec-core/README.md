# HW Spec Core · Phase 1

本目录统一维护 Phase 1 的三个入口。`hw-spec-lint` 和 `lcsc-bom-audit` 是随 Python 包安装的独立命令。[hw-arch-planner](skills/hw-arch-planner/SKILL.md) 是独立的 Skill 入口，编排架构草案、审计和人工评审。Phase 0 输入使用用户为本次设计提供的 `hw-ds` v3 提取目录。

## 快速开始

在仓库根目录运行。以下示例使用 `phase1/` 作为当前设计的工作目录。

```powershell
uv run --project packages/hw-spec-core hw-spec-lint schema netlist
uv run --project packages/hw-spec-core hw-spec-lint schema pcb
uv run --project packages/hw-spec-core lcsc-bom-audit schema snapshot
uv run --project packages/hw-spec-core lcsc-bom-audit schema procurement
uv run --project packages/hw-spec-core lcsc-bom-audit schema fees

uv run --project packages/hw-spec-core hw-spec-lint check --project <design-dir> --extracted <extracted-dir>
uv run --project packages/hw-spec-core lcsc-bom-audit audit --project <design-dir> --extracted <extracted-dir>

# 生成评审编号并停在待审状态
uv run --project packages/hw-spec-core hw-spec-lint gate prepare --project <design-dir> --extracted <extracted-dir>

# 收到对该编号的明确人工批准后，登记并验证 G1
uv run --project packages/hw-spec-core hw-spec-lint gate record --project <design-dir> --extracted <extracted-dir> --review-id "人工确认的评审编号" --reviewer "批准人姓名"
uv run --project packages/hw-spec-core hw-spec-lint gate verify --project <design-dir> --extracted <extracted-dir>
```

也可使用 Python 3.11 或更新版本执行 `python -m pip install ./packages/hw-spec-core`，然后直接运行两个命令。

| 工作目录文件 | 用途 |
| --- | --- |
| `arch_plan.md` | 需求、关键取舍、模块和分页、证据与未决项。 |
| `arch_plan.html`、`arch_plan.architecture.json` | 离线交互架构图和可重新渲染的 Archify 图源。 |
| `netlist_spec.json` | 器件、物理引脚连接、显式 NC 和结构化电气意图。 |
| `pcb_constraints.json` | 引用网表目标的布局和板级约束。 |
| `stock_snapshot.json` | 分渠道和环境记录料号、目录信息、现货和采集时间。 |
| `procurement.json` | 板数、贴片模式、库存有效期、备料量和已核验封装别名。 |
| `fee_policy.json` | 该批次采用的嘉立创国内人民币费率。 |
| `spec_lint_report.json`、`bom_audit_report.json` | 审计报告、输入 SHA-256 和定位诊断。 |
| `g1_review_request.json` | 待审编号、三份制品和两份报告的 SHA-256、库存有效截止时间。 |
| `g1_review.json` | 获批编号、人工批准者、确认时间及对应的文件摘要和库存有效截止时间。 |

Agent 在 `gate prepare` 后提交评审编号和待审文件，结束当前轮并等待人工批准。批准后用该编号执行 `gate record`，再用 `gate verify` 验证后交接。文件或审计证据变化时重新送审。旧版签核须重新送审，登记新签核时会把旧记录存入 `g1_review_legacy_<摘要>.json`。

退出码 `0` 表示可送审或签核验证成功，`1` 表示有阻塞项，`2` 表示输入或执行失败。报告中的 `incomplete` 表示必要证据缺失，`warning` 可随草案进入人工评审。用 `audit --as-of 2026-06-01T08:00:00+08:00` 可复跑历史报告，G1 使用实际时间检查该证据是否仍有效。库存、费率或采购参数放在工作目录外时，`audit` 和 `gate` 使用相同的 `--snapshot`、`--fees`、`--procurement` 路径。

## HTML 架构图

Phase 1 编写或更新架构方案时，同步维护 Archify 图源，并用网表核对连接。设计目录中的 `arch_plan.architecture.json` 就绪后，在仓库根目录运行下列命令。

```powershell
& ./packages/hw-spec-core/skills/hw-arch-planner/render-architecture.ps1 -Project phase1
```

脚本使用 Node.js、可供 Archify 调用的 Chromium 系浏览器，以及仓库根目录下的 `archify/` 子模块。仓库位于其他位置时，传入 `-ArchifyRoot 'D:\projects\archify'`。验证成功后，打开设计目录中的 `arch_plan.html` 即可离线查看。渲染失败时，记录原因及图未完成更新的状态，再继续规格校验和 BOM 审计。HTML 作为评审辅助材料随方案提供。

## 规格约定

- 两份设计 JSON 使用 `schema_version: "1.0"`。网表连接写在 `nets[].pins`，实物引脚号必须是字符串，例如 `"1"`、`"A3"`、`"EPAD"`。未连接脚列入 `nc`。使用 `part_slug` 可显式选定上游器件。也可让工具通过 C 号或位号解析。通用无源件等可在 `pinout` 提供带来源的引脚事实，在 `evidence` 提供独立封装证据。对于待解释的手册备注，使用带来源的 `pinout[].disposition`，必要时填写 `unused_disposition`。有条件接法的引脚用 `pin_usage` 声明 `pin`、`state: "enabled" | "unused"` 和 `source`。
- 电源轨关联实际接入的供电端、参考地、工作电压及持续／峰值容量。负载给出允许工作范围，以及每个并发 `modes` 中的电流，关闭时显式用零。电压用 V，电流用 mA，电容用 nF，电阻用 Ω，距离用 mm。
- 一个跨域转换器的两侧分别写入 `signals`。开漏段声明实际装配、接线正确的上拉电阻。用 `i2c_links` 表达在指定模式下可同时通达的多个段，工具按连通组查地址冲突。I²C 地址使用十进制表示 7 位值，例如 `64` 对应 `0x40`。可选地址的高低电平由实际电源、地或已声明偏置决定。
- `boot_straps` 记录输入在复位采样时应有的电平，内部弱偏置和同网外设的复位驱动状态须有来源。`pinmux` 按模式声明选定变体允许的功能。每个 `decoupling` 条目对应可共用电容的引脚组，引用实际装配的电容，并在 PCB 中声明邻近目标与距离。`gaps` 记录影响冻结的未决项。
- lint 报告的 `source_requirements` 为每条上游要求给出编号、来源、目标和检查结果。对按具体引脚或类型匹配的要求，填齐相应规则。其余要求在对应的启动脚、去耦、I²C 器件或 PCB 约束中用 `requirement_ids` 关联。可选要求可在 `reviewed_not_applicable` 中按 `requirement_id` 记录理由和来源。旧的主题级记录需要补上逐项编号。
- ESP32-S3-WROOM-1-N16R8 的 3V3 去耦分别用 `purpose: "bulk"` 与 `"high_frequency"` 表达。天线净空用 `kind: "antenna_keepout"`，在 `antenna_keepout` 中填写 `anchor: "module_antenna"`、`width_mm`、`depth_mm`、`all_copper_layers: true` 和 `exclude_components_and_metal: true`，并用 `refs` 指定模组。Phase 1 校验的是交接规格，实际净空留到 PCB 阶段核验。

## 库存和换料费

`assembly` 使用 `jlc_smt`、`lcsc_purchase`、`self_supplied` 或 `dnp`。前两项分别以嘉立创国内贴片库和立创商城为所选供应渠道。自备件提供封装和来源证据，DNP 排除在采购量和计费之外。费用按嘉立创实际贴装的 C 号种类计，需求量按位号数乘板数并加该渠道备料。估算范围是换料费。数据来源、采集时间和两渠道的判定会保留在报告中。

手工采集数据时可按以下 UTF-8 CSV 列名整理。空库存代表未知，`0` 代表确认无库存。封装、制造商、几何数据和类别按能取得的证据填写。示例为列名，库存记录应来自对应渠道的官方数据。

```csv
channel,lcsc_id,mpn,available,captured_at,source,environment,manufacturer,package,pin_count,pitch_mm,exposed_pad,library
```

```powershell
uv run --project packages/hw-spec-core lcsc-bom-audit import-stock --csv phase1/stock.csv --out phase1/stock_snapshot.json
uv run --project packages/hw-spec-core lcsc-bom-audit refresh-lcsc --netlist phase1/netlist_spec.json --out phase1/stock_snapshot.json
uv run --project packages/hw-spec-core lcsc-bom-audit refresh-lcsc-public --netlist phase1/netlist_spec.json --out phase1/stock_snapshot.json
uv run --project packages/hw-spec-core lcsc-bom-audit refresh-jlc-public --netlist phase1/netlist_spec.json --out phase1/stock_snapshot.json
```

`refresh-lcsc-public` 和 `refresh-jlc-public` 使用供应商公开接口，不需要密钥，按 C 号并行刷新（最多 5 路），按 `(channel, lcsc_id, environment)` 覆盖同键记录并保留另一渠道。两个接口都要求浏览器 User-Agent；缺省会返回 HTTP 403。LCSC 记录取商品详情的 `stockNumber`，JLC 记录取 SMT 组件列表的 `stockCount` 和 `componentLibraryType`（`base` → `basic`，`expand` → `extended`，`preferredComponentFlag` → `preferred_extended`）。任一料号没有精确命中、库存字段缺失或接口异常时整次刷新失败，不写出半成品。

`refresh-jlc-public` 的 `jlc_cn` 口径是 **JLCPCB SMT 贴片库**，不等同于嘉立创国内仓库存：同一 C 号的库存可能不同。报告每行的 `source` 会保留接口地址；国内正式下单前请在嘉立创下单页复核。公开接口没有 SLA，字段或限流策略可能变化；测试使用固定响应形状，不访问网络。

刷新 LCSC Partner API 仍需要已授权的环境变量 `LCSC_API_KEY` 和 `LCSC_API_SECRET`。刷新按料号更新所选环境的 LCSC 记录，保留另一环境和国内 SMT 记录。也可通过 `--code C123456` 逐项指定料号，或用 `--environment sandbox` 测试账户。正式审计使用 `environment: "production"` 记录。旧 JSON 或 CSV 缺少此字段时作为 `unverified` 读取，核对正式来源后补标记或重新刷新。国内 SMT 数据可用 `refresh-jlc-public` 采集，或按官方来源导入。 [LCSC API 列表](https://www.lcsc.com/agent/list?urlKey=list) · [LCSC 签名说明](https://www.lcsc.com/agent/authentication)

最小采购配置示例为 `{"schema_version":"1.0","boards":10,"smt_mode":"economic"}`。库存默认有效 24 小时，通过 `max_stock_age_hours` 调整。`reserve` 格式为 `{"jlc_cn":{"C123456":3}}`。封装别名可在 `package_aliases` 声明 `canonical`、`aliases` 和 `source`，仅纳入已确认等效的叫法。

国内费率使用人工核对的版本化快照；`audit` 只有在 `jlc_cn` 记录带有 `library` 时才计算换料费。当前 `fee_policy.json` 的有效日期和金额与官方页面一致（经济型扩展库 20 元/种，基础库/优选 0；标准型 8 元/种）。lceda-pro 没有费率或库存接口，不能替代这里的费率快照。`audit --compare-to <此前报告>` 在两份报告采用相同费率和模式、且费用证据齐全时给出差额。 [嘉立创换料费说明](https://m.jlc.com/portal/q1i38538.html)

```json
{
  "schema_version": "1.0",
  "currency": "CNY",
  "source": "https://m.jlc.com/portal/q1i38538.html",
  "effective_date": "2022-10-10",
  "economic": {"basic": 0, "preferred_extended": 0, "extended": 20},
  "standard": {"basic": 8, "preferred_extended": 8, "extended": 8}
}
```

## 测试

```powershell
$env:HW_SPEC_EXTRACTED = (Resolve-Path .\extracted).Path
uv run --project packages/hw-spec-core --extra dev pytest packages/hw-spec-core
```
