# `hw-ds` v3.0 双轨架构优化设计文档

> **版本目标**：`hw-ds` `2.0.0` → `3.0.0`（`SCHEMA_VERSION = "3.0"`）  
> **升级策略**：干净升级（Clean Cut），不保留 v2.0 扁平目录兼容代码，提供一次性迁移工具升级存量 `extracted/` 与测试套件。  
> **适用范围**：聚焦单器件与项目级的**双轨数据架构**（真源轨 `spec/` 与消费轨 `guides/`），解决目录混放、渲染冗余/漏字段、双轨漂移及 `manifest.json` 膨胀 4 类问题。

---

## 1. 架构决策汇总（已确认）

| 决策项 | 确认方案 | 核心收益 |
| :--- | :--- | :--- |
| **升级与兼容策略** | **v3.0 干净升级**，一次性迁移存量 `extracted/` 与单测，不背历史兼容包袱 | 代码路径单一清晰，消除双套路径分支与维护隐患 |
| **单器件目录结构** | **双子目录对称隔离**：根目录只留 `manifest.json`；真源放 `spec/`；消费文档放 `guides/`；原图放 `figures/` | 物理隔离机器真源与 LLM 消费视图，彻底避免误读冗余 JSON |
| **图件索引去重** | `figures_notes.json` 统一更名为 `spec/figures.json`，**彻底移除冗余的 `figures_index.json`** | 消除几乎 100% 重复的文件，单一事实来源（SSOT） |
| **消费轨渲染分工** | **`guides/schematic_guide.md` 移除详细引脚表**，仅保留封装/引脚数/EP 概览并指向同目录 `guides/pins.csv`；`guides/pcb_guide.md` 顶部 WARNING 仅放 1 行摘要，完整 DFM 正文保留在第 7 节；修复 `_prov_str` 重复页码 | 消除 `schematic_guide.md` 与 `pins.csv` 的字段割裂和重复 Token，引脚表 13 列零丢失；PCB 指南零重复 |
| **双轨防漂移机制** | `manifest.json` 记录 `spec_hashes` 与 `guide_hashes`（SHA-256）；`build-project-index` 发现失配直接标为 `stale_guides` **硬拦截**，阻断混入已验证索引 | 手改 JSON 忘重跑或手改 MD 必然被拦截，防止双轨静默分裂 |
| **离线重渲染校验** | 新增 `hw-ds sync`（严格重查）：**必须指向源 PDF**，在临时 `_work/` 重建文本/表格索引并完整复跑 **E01–E12（含 `E11_VALUE_GROUNDING`）**，通过后才刷新 `guides/` 与哈希 | 手工修正 `spec/` 数值同样受 `E11` 保护，杜绝人工笔误引入硬件风险 |
| **`manifest.json` 瘦身** | **极致瘦身（~35–45 行）**：仅留身份元数据、状态、三类计数摘要与双轨哈希；将 `audit_trail` 及详细告警/冲突/DFM 正文拆入 `spec/audit.json` | 根目录索引卡片极致轻薄，审计档案与高频元数据职责彻底解耦 |

---

## 2. 优化项 1：双子目录对称隔离与文件去重

### 2.1 目录结构对比（v2.0 → v3.0）

**v2.0 现状（10 个文件平铺混放）**：

```text
extracted/<part_slug>/
├── manifest.json            # 约 300 行（混杂元数据 + 完整 DFM + 冗长 audit_trail）
├── pins.json                # 真源 JSON
├── schematic_spec.json      # 真源 JSON
├── pcb_spec.json            # 真源 JSON
├── figures_notes.json       # 真源 JSON
├── figures_index.json       # 冗余拷贝（仅比 figures_notes.json 少一层包装）
├── pins.csv                 # 消费轨
├── schematic_guide.md       # 消费轨
├── pcb_guide.md             # 消费轨
└── figures/*.png            # 裁剪原图
```

**v3.0 目标结构（双轨对称隔离）**：

```text
extracted/<part_slug>/
├── manifest.json            # 唯一根目录文件：轻量索引头 + 双轨校验哈希（~35–45 行）
├── spec/                    # 【真源与审计轨】仅校验器、渲染器、汇总脚本读写
│   ├── pins.json
│   ├── schematic_spec.json
│   ├── pcb_spec.json
│   ├── figures.json         # 原 figures_notes.json；彻底删除 figures_index.json
│   └── audit.json           # 从原 manifest.json 拆出的审计档案与完整告警正文
├── guides/                  # 【消费轨】下游设计 Agent 按阶段读取，100% 确定性渲染
│   ├── pins.csv             # 唯一完整引脚表（13 列全量）
│   ├── schematic_guide.md   # 原理图设计指南（不含冗余引脚表）
│   └── pcb_guide.md         # PCB 与 DFM 设计指南（无重复 DFM 正文）
└── figures/                 # 【视觉原图轨】高分辨率裁剪原图
    └── fig_01_p01.png ...
```

### 2.2 路径约定与链接规则

1. **提取子 Agent 写入路径**：子 Agent 直接将 4 份真源写入 `<part_dir>/spec/`（`pins.json`、`schematic_spec.json`、`pcb_spec.json`、`figures.json`），随后执行 `hw-ds render <part_dir>`。
2. **图件路径锚定**：
   - `spec/figures.json` 中的 `file_name` 仍保持相对 `<part_dir>/` 的规范路径（例如 `"figures/fig_01_p01.png"`），与 `hw-ds crop-figure` 输出一致。
   - `guides/schematic_guide.md` 与 `guides/pcb_guide.md` 位于 `guides/` 子目录内，渲染图片 Markdown 引用时统一使用 `../figures/fig_01_p01.png`，确保在 IDE/预览器与 Agent 文件路径解析下均有效。
3. **移除 `figures_index.json`**：`renderer.py` 不再生成 `figures_index.json`；任何需要程序化读取图件元数据的调用方统一读 `spec/figures.json`。

---

## 3. 优化项 2：消费轨渲染质量提升（去重 + 明确分工）

### 3.1 `guides/schematic_guide.md` 与 `guides/pins.csv` 明确分工

- **现状问题**：v2.0 的 `schematic_guide.md` 第 1 节把引脚表重新渲染了一遍，却丢弃了 `max_voltage_or_5v_tolerant`、`power_domain`、`default_state` 和核心的 `schematic_note`（例如 Pin 1 禁止直连 VIN、Pin 2 星形接地等约束），既浪费大量 Token（多脚 MCU 尤为明显），又导致只读 MD 会漏掉致命引脚接法。
- **v3.0 改造规则**（[renderer.py](../src/hw_ds/renderer.py) `_render_schematic_guide`）：
  1. **删除详细引脚 Markdown 表格**。
  2. 第 1 节 `## 1. Pinout & ERC Summary` 仅保留高密度概览信息与强指引：
     - `Package`、`Pin Count`、`Exposed Pad`、`Omitted Pins`
     - 按 `unconnected_action` 聚合的 ERC 速查行（例如：`tie_to_vdd: 12(EN)` / `mark_nc_x: 14(PG)` / `see_note: 1(VINA), 13(PS/SYNC)`，若均为空则省略）
     - 显式指引：`> Complete 13-column pinout (including voltage ratings, power domains, default states, and mandatory wiring notes): see [pins.csv](pins.csv).`
  3. `guides/pins.csv` 保持全部 13 列原样输出，作为下游原理图绘制与 ERC 核查的**唯一权威引脚数据源**。
  4. 下游协议（[SKILL.md](../../../skills/hw-ds/SKILL.md)）明确规定：原理图阶段加载 `guides/pins.csv` + `guides/schematic_guide.md` + 原理图相关 `figures/*.png`。

### 3.2 `guides/pcb_guide.md` 消除 DFM 重复输出

- **现状问题**：v2.0 的 `pcb_guide.md` 顶部 `> [!WARNING]` 完整输出了每一条多行 `jlc_dfm_alerts`，到第 7 节又一字不差地全文重复了一遍。
- **v3.0 改造规则**（[renderer.py](../src/hw_ds/renderer.py) `_render_pcb_guide`）：
  1. 顶部 `> [!WARNING]` 块中的 DFM 条目改为**单行索引摘要**（提取每条 alert 冒号前的级别与标题，例如 `**[JLC DFM]** CRITICAL (Via-in-Pad Ø0.20 mm Drill & Resin Plugging / 盘中孔树脂塞孔) — see §7`）。
  2. 完整的多行 DFM 说明正文**仅保留在第 7 节**（`## 7. JLCPCB (嘉立创) DFM Alerts`），消除全文重复。

### 3.3 修复 `_prov_str()` 重复页码前缀

- **现状问题**：[renderer.py](../src/hw_ds/renderer.py#L60-L67) 中 `_prov_str()` 无条件拼接 `f"p.{item.source_page}"` 和 `item.source_location`，导致 `source_location` 以 `p.26 ...` 开头时输出 `p.26 p.26 DSJ...`。
- **v3.0 改造规则**：
  - 使用正则 `rf"^(?:p\.?|page)\s*{sp}\b"`（忽略大小写）检查 `source_location` 是否已显式包含当前页码前缀；
  - 若已包含，直接返回 `loc`；否则返回 `f"p.{sp} ({loc})"` 或 `f"p.{sp} {loc}"`；无 `loc` 时仅返回 `f"p.{sp}"`。

### 3.4 跨平台确定性换行规范

- 为保证双轨哈希在 Windows 与 Linux/macOS 间完全一致，`_render_pins_csv`、`_render_schematic_guide`、`_render_pcb_guide` 以及所有 JSON 写入均统一使用 `encoding="utf-8"`（`pins.csv` 若需兼容 Excel 中文可保留 `utf-8-sig`）并强制 `newline="\n"`（LF 换行符），杜绝 CRLF/LF 差异引发的误判漂移。

---

## 4. 优化项 3：双轨防漂移校验与严格离线重渲染

### 4.1 哈希契约（写入 `manifest.json`）

`hw-ds render` 与 `hw-ds sync` 每次校验通过并完成渲染后，计算并写入两轨所有文件的原始字节 SHA-256：

```json
"spec_hashes": {
  "spec/pins.json": "<sha256>",
  "spec/schematic_spec.json": "<sha256>",
  "spec/pcb_spec.json": "<sha256>",
  "spec/figures.json": "<sha256>"
},
"guide_hashes": {
  "guides/pins.csv": "<sha256>",
  "guides/schematic_guide.md": "<sha256>",
  "guides/pcb_guide.md": "<sha256>"
}
```

> **说明**：`spec/audit.json` 不纳入 `spec_hashes`（它是过程审计产物，不是输入真源），`figures/*.png` 的 SHA-256 已有 `E09_FIGURE_INTEGRITY` 与 `spec/audit.json` 记录。

### 4.2 漂移校验函数与 `build-project-index` 硬拦截

新增公共校验函数 `verify_part_sync(part_dir: Path) -> SyncCheckResult`（可放在 `validator.py` 或独立 `sync.py`）：

1. 读取 `manifest.json`，检查 `schema_version == "3.0"` 且 `status == "verified"`。
2. 校验 `spec_hashes` 中全部 4 个文件存在且实时 SHA-256 逐一匹配。
3. 校验 `guide_hashes` 中全部 3 个文件存在且实时 SHA-256 逐一匹配。
4. 任意文件缺失或哈希不一致时，返回 `ok = False` 以及明细列表 `drift_files`（例如 `[{"file": "spec/schematic_spec.json", "reason": "hash_mismatch"}, {"file": "guides/pcb_guide.md", "reason": "missing"}]`）。

**`build-project-index` 集成行为**（[project_index.py](../src/hw_ds/project_index.py)）：

- 聚合每个器件前先执行 `verify_part_sync(sub)`：
  - 若 `ok == False`：
    - **禁止**该器件进入 `parts`、`by_designator`、`by_lcsc_id`；
    - 将其写入 `failed_or_unverified`，状态标为 `status: "stale_guides"`，附带 `drift_files` 与修复指令提示（`Run: hw-ds sync <part_dir> --source <pdf>`）；
    - 在 `bom_hardware_summary.md` 顶部异常告警区块醒目列出该器件，阻止下游设计 Agent 使用过期的或被篡改的 MD/CSV。
- `batch-plan` 同步增强（[batch_planner.py](../src/hw_ds/batch_planner.py)）：
  - `_determine_action()` 在判断 `skip_verified` 时顺带调用 `verify_part_sync()`；若源 PDF 未变但双轨已漂移，返回新动作 `"resync_required"`（提示跑 `hw-ds sync`，而非盲目跳过或浪费 LLM 重提取）。

### 4.3 严格模式离线重渲染命令：`hw-ds sync`

解决“`_work/` 已清理后，人工修正 `spec/*.json` 如何安全重渲染且不绕过 `E11`”的闭环问题。

**CLI 接口设计**（[cli.py](../src/hw_ds/cli.py)）：

```bash
# 1. 单器件严格重渲染（必须指定源 PDF 或源目录）
uv run hw-ds sync <extracted-output-dir>/U3_TPS63020DSJR --source <datasheet-input-dir>/U3_TPS63020DSJR_C15483.pdf

# 2. 整目录批量重渲染（自动按 source_sha256 / source_filename 在 --src-dir 中匹配对应源 PDF）
uv run hw-ds sync extracted --src-dir datasheets [--only-stale]
```

**严格执行流程**：

1. **源指纹核对**：计算传入 `--source` 文件的 SHA-256，与 `manifest.json.source_sha256` 比对。
   - 若不一致，直接报错退出（exit `1`）：提示源 Datasheet 本身已更换，必须走完整提取流程而非 `sync`。
2. **审计上下文回填**：从 `spec/audit.json` 读取 `rendered_pages`、`expected_device_class`、`cropped_figures`、`repaired`、`was_encrypted`。
3. **无 LLM 重建临时 `_work/`**：
   - 调用 `inspector` 内部文本/表格提取逻辑（**不重新渲染整页 PNG**，因为不需要 LLM 看图），快速生成 `_work/inspect.json`、`_work/pages_text/pXXX.txt`、`_work/pages_tables/pXXX_tables.md`；
   - 根据 `spec/audit.json` 的 `rendered_pages` 回写 `_work/rendered_pages.json` 与 `_work/cropped_figures.json`，使 `E10`/`E12` 具备完整上下文。
4. **完整复跑 E01–E12（含 `E11_VALUE_GROUNDING`）**：
   - 调用 `validate_part_dir(part_dir)`；
   - **若存在任意 Error**：返回 exit `2`，**不覆盖现有 `guides/`、不改写 `manifest.json` 哈希**，清理临时 `_work/`（除非传入 `--keep-work`），打印精准错误与修复提示。
   - **若全部通过**：重新渲染 `guides/*`，更新 `manifest.json`（含新 `spec_hashes` / `guide_hashes`），追加一条时间戳记录到 `spec/audit.json.sync_history`，并清理临时 `_work/`。

---

## 5. 优化项 4：`manifest.json` 极致瘦身与 `spec/audit.json` 拆分

### 5.1 瘦身后的 `<part_slug>/manifest.json`（约 35–45 行）

**Verified 态完整示例**：

```json
{
  "schema_version": "3.0",
  "status": "verified",
  "part_number": "TPS63020DSJR",
  "manufacturer": "Texas Instruments",
  "designator_hint": "U3",
  "designators": ["U3"],
  "lcsc_id": "C15483",
  "selected_variant": "TPS63020DSJR",
  "device_class": "ic",
  "package_or_connector": "VSON-14 (TI DSJ / R-PVSON-N14, 3.0x4.0 mm, 0.50 mm pitch, PowerPAD)",
  "marking_code": "PS63020",
  "pin_count": 15,
  "has_exposed_pad": true,
  "omitted_pins": [],
  "source_filename": "U3_TPS63020DSJR_C15483.pdf",
  "source_sha256": "dc0810f5fedbc7ab996cc00be2d09e7cb8ac9bd23bc57043f60d30c6d2abc2bf",
  "jlc_capability_version": "2026-Q1",
  "counts": {
    "warnings": 2,
    "conflicts": 2,
    "jlc_dfm_alerts": 4,
    "figures": 7
  },
  "has_critical_dfm": true,
  "spec_hashes": {
    "spec/pins.json": "<sha256>",
    "spec/schematic_spec.json": "<sha256>",
    "spec/pcb_spec.json": "<sha256>",
    "spec/figures.json": "<sha256>"
  },
  "guide_hashes": {
    "guides/pins.csv": "<sha256>",
    "guides/schematic_guide.md": "<sha256>",
    "guides/pcb_guide.md": "<sha256>"
  }
}
```

**Failed Validation 态**：保留核心身份字段 + `status: "failed_validation"`、`attempts`、`max_attempts`、`error_codes`（字符串列表），完整 `last_errors` 明细写入 `spec/audit.json`。

### 5.2 拆分后的 `<part_slug>/spec/audit.json`

承接原 `manifest.json` 中所有重型过程数据与完整告警文本：

```json
{
  "schema_version": "3.0",
  "part_number": "TPS63020DSJR",
  "source_filename": "U3_TPS63020DSJR_C15483.pdf",
  "source_sha256": "dc0810f5...",
  "expected_device_class": "ic",
  "jlc_capability_version": "2026-Q1",
  "audit_trail": {
    "total_pages": 29,
    "repaired": false,
    "was_encrypted": false,
    "rendered_pages": [1, 2, 3, "..."],
    "visually_inspected_pages": [1, 2, 3, "..."],
    "vector_cad_pages": [1, 5, "..."],
    "pua_stats": { "...": "..." },
    "cropped_figures": [ { "...": "..." } ]
  },
  "critical_warnings": [ { "code": "W03_SOURCE_CONFLICTS", "...": "..." } ],
  "source_conflicts": [ { "conflict_type": "datasheet_internal", "...": "..." } ],
  "jlc_dfm_alerts": [ "CRITICAL (Via-in-Pad...)", "..." ],
  "validation_history": [],
  "last_errors": [],
  "sync_history": []
}
```

### 5.3 `project_index.py` 数据读取适配

`build-project-index` 调整数据来源，彻底告别依赖胖 `manifest.json`：

- 从 `manifest.json` 读取：身份元数据、状态、`counts`、并执行 `verify_part_sync()` 双轨哈希校验。
- 从 `spec/audit.json` 读取：`source_conflicts`、`jlc_dfm_alerts`、`critical_warnings`、`last_errors`。
- 从 `spec/schematic_spec.json` 与 `spec/pcb_spec.json` 读取：电源轨、总线接口、封装与验证清单，生成 `project_index.json` 和 `bom_hardware_summary.md`。
- `project_index.json` 中每条索引项顺便补充 `guides_dir`（如 `"<part_slug>/guides"`），方便下游 Agent 一跳直达消费层。

---

## 6. 代码与文档影响清单

| 文件 | 变更内容 |
| :--- | :--- |
| [src/hw_ds/__init__.py](../src/hw_ds/__init__.py) | `__version__ = "3.0.0"`，`SCHEMA_VERSION = "3.0"` |
| [pyproject.toml](../pyproject.toml) | `version = "3.0.0"` |
| [src/hw_ds/schemas.py](../src/hw_ds/schemas.py) | 各模型默认 `schema_version: str = "3.0"`；可选补充 `ManifestV3` / `AuditFileV3` 模型定义以便静态校验 |
| [src/hw_ds/inspector.py](../src/hw_ds/inspector.py) | 在 `inspect.json` 持久化 `source_filename`；提供无渲染纯文本/表格重建接口供 `hw-ds sync` 复用 |
| [src/hw_ds/validator.py](../src/hw_ds/validator.py) | 从 `part_dir / "spec"` 读取 4 份真源（含 `figures.json`）；新增 `verify_part_sync(part_dir)` 双轨哈希核验函数 |
| [src/hw_ds/renderer.py](../src/hw_ds/renderer.py) | 输出目录改为 `guides/`；删除 `figures_index.json`；重写 `_render_schematic_guide`（去掉引脚表改指 `pins.csv`）、`_render_pcb_guide`（顶部 DFM 摘要化）、`_prov_str`（页码去重）、图片链接改 `../figures/...`；强制 LF 换行；拆分写入瘦身 `manifest.json` 与 `spec/audit.json`；新增 `sync_part_dir()` 与 `migrate_v2_to_v3()` |
| [src/hw_ds/project_index.py](../src/hw_ds/project_index.py) | 读取 `spec/schematic_spec.json`、`spec/pcb_spec.json`、`spec/audit.json`；集成 `verify_part_sync()` 对漂移器件硬拦截为 `stale_guides`；在 `bom_hardware_summary.md` 新增漂移告警展示 |
| [src/hw_ds/batch_planner.py](../src/hw_ds/batch_planner.py) | `_determine_action()` 校验 `SCHEMA_VERSION == "3.0"` 及 `verify_part_sync()`，支持返回 `resync_required` |
| [src/hw_ds/cli.py](../src/hw_ds/cli.py) | 新增 `hw-ds sync` 与一次性 `hw-ds migrate-v3` 子命令 |
| [skills/hw-ds/SKILL.md](../../../skills/hw-ds/SKILL.md) 及 `references/` | 更新目录结构说明（`spec/` + `guides/`）、子 Agent 写入路径（`spec/figures.json` 等）、下游消费协议（`guides/pins.csv` + `guides/schematic_guide.md`）、`hw-ds sync` 用法及 `schema-v3.md` |
| [README.md](../README.md) | 同步 v3.0 目录结构、CLI 命令与版本号 |
| `tests/*.py` | 全面更新 `test_renderer_and_cleanup.py`、`test_validator_gates.py`、`test_batch_and_project_index.py`，并新增双轨隔离、渲染去重、漂移拦截、`hw-ds sync` 严格 E11 复查、`migrate-v3` 专项测试 |

---

## 7. 存量 `extracted/` 一次性迁移方案

为确保现有十余个已验证器件安全平滑切换至 v3.0，设计一次性迁移子命令：

```bash
uv run hw-ds migrate-v3 extracted --src-dir datasheets [--dry-run]
```

**迁移执行步骤（按器件独立执行）**：

1. **前置检查**：确认目标目录为 v2.0 结构（存在根级 `pins.json` / `manifest.json`），并通过 `source_sha256` 在 `--src-dir` 中精确定位原始 Datasheet PDF。
2. **目录重构**：
   - 创建 `spec/` 与 `guides/`；
   - 搬迁 `pins.json`、`schematic_spec.json`、`pcb_spec.json` 至 `spec/`，将 `figures_notes.json` 搬迁并重命名为 `spec/figures.json`；
   - 更新 4 份真源中 `schema_version` 字段为 `"3.0"`；
   - 从旧 `manifest.json` 提取 `audit_trail`、`source_sha256` 等历史证据构造初始 `spec/audit.json`。
3. **严格重检与重渲染**：调用 `sync_part_dir(part_dir, source_pdf)`，使用真实源 PDF 重建临时 `_work/`，**完整跑通 E01–E12（含 `E11`）**，生成全新 `guides/{pins.csv, schematic_guide.md, pcb_guide.md}`、瘦身 `manifest.json`（含 `spec_hashes` / `guide_hashes`）与正式 `spec/audit.json`。
4. **旧产物清理**：仅在步骤 3 返回成功（exit `0`）后，删除根目录遗留的 `figures_index.json`、旧 `pins.csv`、旧 `schematic_guide.md`、旧 `pcb_guide.md`。
5. **整板重建**：全部器件迁移完成后运行 `uv run hw-ds build-project-index extracted`，确认 `failed_or_unverified` 为空（若存量中存在未通过严格 E11 的器件，清晰列出待人工核对修复）。

---

## 8. 分阶段实施顺序与验收标准

### 实施阶段

1. **Phase 1 — 核心数据结构与校验器（`__init__.py` / `schemas.py` / `validator.py` / `inspector.py`）**
   - 升级版本号至 `3.0`，调整 `validator.py` 读取 `spec/` 与 `figures.json`，实现 `verify_part_sync()` 及 `inspector` 轻量文本/表格重建入口。
2. **Phase 2 — 渲染器、瘦身清单与严格同步（`renderer.py` / `cli.py`）**
   - 实现 `guides/` 渲染重构（去引脚表、DFM 摘要化、`_prov_str` 去重、`../figures/` 链接、强制 LF）、`manifest.json` + `spec/audit.json` 拆分，以及 `hw-ds sync` 和 `hw-ds migrate-v3`。
3. **Phase 3 — 批量规划、整板索引与 Skill 协议（`batch_planner.py` / `project_index.py` / `skills/hw-ds/` / `README.md`）**
   - 接入 `stale_guides` 硬拦截与 `resync_required` 识别，更新 Skill 提示词和下游立创 EDA 消费协议。
4. **Phase 4 — 测试套件升级与存量迁移验证（`tests/` + `extracted/`）**
   - 补齐单元测试，对 `extracted/` 执行 `migrate-v3` 与 `build-project-index`，抽检 `U3_TPS63020DSJR`、`U4_ESP32-S3-WROOM-1-N16R8` 等代表器件产物。

### 验收标准（Definition of Done）

- [ ] **目录洁净**：每个 `<part_slug>/` 根目录仅有 `manifest.json`、`spec/`、`guides/`、`figures/` 四项；全仓库无任何 `figures_index.json` 或 `figures_notes.json` 残留。
- [ ] **渲染无冗余无遗漏**：`guides/schematic_guide.md` 不含完整引脚表且显式指向 `pins.csv`；`guides/pins.csv` 包含全部 13 列；`guides/pcb_guide.md` 顶部 WARNING 与第 7 节无大段重复 DFM 正文；所有出处无 `p.N p.N` 重复页码；Markdown 图片路径均为 `../figures/...` 且可正常解析。
- [ ] **漂移必拦截**：单测覆盖以下 3 种篡改场景——手改 `spec/*.json`、手改 `guides/*.md`、删除 `guides/pins.csv`——`build-project-index` 均将其拦截归入 `failed_or_unverified`（`status == "stale_guides"`）且不进入 `by_designator` / `by_lcsc_id`。
- [ ] **严格 `sync` 生效**：单测验证 `hw-ds sync` 在 `spec/schematic_spec.json` 中被故意改成不存在于原 PDF 的数值时，必被 `E11_VALUE_GROUNDING` 拦截（exit `2`）且不破坏原 `guides/`；改为原 PDF 合法数值后 `hw-ds sync` 通过（exit `0`）并自动刷新哈希，随后 `build-project-index` 恢复 `verified`。
- [ ] **`manifest.json` 轻量化**：以 `U3_TPS63020DSJR` 为例，`manifest.json` 从 ~296 行压缩至 **≤ 50 行**，`audit_trail` 及完整告警正文完整保存在 `spec/audit.json`。
- [ ] **全量测试通过**：`uv run pytest -v` 全部通过，且 `extracted/` 完成 v3.0 迁移后 `build-project-index` 零异常。
