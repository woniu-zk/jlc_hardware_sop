# `hw-ds`（Next-Gen Hardware Datasheet Extractor）从零实现技术方案（立创EDA Pro 加固版 v2.0）

> **文档定位**：本方案为可直接交付给 Coding Agent 从零实现的完整工程蓝图，专为 **立创EDA 专业版（EasyEDA Pro）+ 立创商城（LCSC）+ 嘉立创 PCB/SMT** 硬件设计前置工作流深度加固。涵盖零耦合架构边界、仓库结构、CLI 契约、核心模块算法、Pydantic v2 Schema、可机检两级校验闸门、`SKILL.md` 子 Agent 并行编排规范和单元测试。真实器件手册验收使用每次测试由用户提供的输入目录，不绑定仓库内固定资料。

---

## 1. 设计目标与架构决策总览

针对上一代（`JDK 17 + OpenDataLoader + 正则分域 + MCP`）暴露的静默丢表/丢页、公式与符号破坏、纯矢量 CAD 盲区、3.64× 磁盘冗余及主上下文堆积问题，结合立创EDA Pro 真实画板与嘉立创打板/SMT 流程，确立以下核心原则：

| 维度 | 确立决策 |
|---|---|
| **运行形态与 EDA 边界** | **纯 Agent Skill + 轻量纯 Python CLI（`hw-ds`）**；零 MCP、零 Java/JDK、零本地 OCR 模型；**不耦合本机立创EDA Pro 运行态 API**（保持静态、离线、可单测、高稳定），通过标准化交付契约与下游立创EDA Pro 驱动 Skill 无缝衔接 |
| **输入格式范围** | 核心硬件格式：**PDF**（数字型 / 扫描型 / 尾部脏数据受损自动修复 / 权限加密空密码自动解锁）、**纯图片**（单/多张 `PNG/JPG/WebP/BMP/TIF`）、**常见结构化表/数据**（`XLSX/CSV/JSON`，含立创商品页 `paramVOList`）及单器件多文件混合输入 |
| **核心解析引擎** | **“轻量 `pymupdf` 索引 + 视觉/文本双通道精读”**：绝不做有损正则删节；`≤12` 页自动全页渲染，`>12` 页由子 Agent 读 `inspect.json` 精准选定全部硬件页（强制纳入两类高矢量 CAD 页）以 200 DPI 渲染（高密表/小字公差支持局部 `300 DPI` 二次精读），对照**字体感知 PUA 清洗文本 + 结构化表格提取**交叉核验 |
| **图纸归档机制** | **混合归档（PDF + 图片源统一支持）**：基于 PyMuPDF `page.rect` 视觉坐标系（原生兼容 `/Rotate` 与非零 `CropBox`）做整页无损留存或 `0–1000` 归一化局部裁剪（自动外扩 `1.5%` 留白 + 长边像素上限防 OOM）+ `0/90/180/270°` 旋转校正 + SHA-256 防重 |
| **多器件调度与立创对齐** | **单器件 + 批量项目目录双模式**：以 `datasheets_manifest.json` 为全量基准（**强制相对 `filename` 解析，严禁盲信历史绝对路径 `path`**），显式保留 `ok: false` 的缺失手册清单 `missing_datasheets`；按通用规则自动分组（`U*` 位号或 `>8` 页独立 `1:1`，简单分立 `2–4:1`）；支持含 `schema_version` 的断点续跑与崩溃恢复 |
| **数据结构与可机检闸门** | **Schema v2（立创EDA Pro 增强版）+ 两级校验闸门**：补齐 Top/Bottom 视角基准、立创 ERC 未连接动作、立创库封装核对清单、嘉立创 DFM 工艺红线、`bom_vs_datasheet` 权威冲突检测；**用 `_work/rendered_pages.json` 与引脚交叉引用实现机器可验证闸门**，杜绝“口头打勾”与跳号误杀 |
| **目录卫生与审计留存** | 校验通过后先将轻量 **`audit_trail`（渲染页、矢量页、修复记录、PUA 统计、裁剪坐标）固化进 `manifest.json`**，再默认自动删除大体积 `_work/`（支持 `--keep-work` 调试） |
| **板级系统总索引** | `build-project-index` 除输出单器件索引外，零 LLM 成本确定性生成 **`by_designator`（拆开单个位号）/ `by_lcsc_id` 双倒排索引** + **4 张板级设计总表**（电源域与电流预算、I2C/共享总线地址矩阵、特殊 PCB/JLC 工艺约束、缺失手册与红线冲突置顶） |
| **语言与命名** | 独立新包 `hw-ds-extractor`（命令 `hw-ds`，Skill 目录 `skills/hw-ds/`）；JSON 字段名英文，Markdown 指南中英双语友好 |

### 端到端数据流架构

```mermaid
flowchart TD
    A["输入: 单器件文件 / 项目 datasheets 目录 (含 datasheets_manifest.json)"] --> B{"单器件 or 批量目录?"}
    B -- "批量目录" --> C["主 Agent: hw-ds batch-plan<br/>相对路径解析 / 全量记录 missing_datasheets / 通用复杂度分组 / 断点跳过"]
    C --> D["并行派发独立上下文子 Agent<br/>U*核心IC或>8p 1:1 / 分立器件 2-4:1"]
    B -- "单器件" --> D

    subgraph Subagent ["子 Agent 独立上下文 (每组独占输出目录)"]
        E["1. hw-ds inspect<br/>解密+修复 + 双类矢量检测 + 字体感知PUA清洗 + 表格提取"] --> F["2. 选定全部硬件页<br/>(<=12p 全选; >12p 含全部高矢量页; >20p 分批读图)"]
        F --> G["3. hw-ds render-pages --dpi 200 --grid<br/>输出至 _work/page_renders/ 并记录 rendered_pages.json<br/>(高密/小字可局部 --dpi 300)"]
        G --> H["4. 双通道精读与交叉核验<br/>原生视觉 + 分栏文本/表格 + BOM冲突核对<br/>表vs图 / 尺寸vs外形 / 视角Top-Bottom / JLC DFM"]
        H --> I["5. hw-ds crop-figure (PDF/图片统一支持)<br/>基于 page.rect 裁剪/留白/旋转归档至 figures/"]
        I --> J["6. 撰写 4 份 Schema v2 JSON<br/>pins / schematic_spec / pcb_spec / figures_notes"]
        J --> K["7. hw-ds render (Pydantic + 机检硬闸门校验)"]
        K -- "Error > 0" --> J
        K -- "Error == 0" --> L["生成 CSV/MD/manifest (固化 audit_trail)<br/>自动删除 _work/ 临时目录"]
    end

    L --> M["仅回传 5-10 行精简摘要给主 Agent"]
    M --> N["主 Agent: hw-ds build-project-index<br/>汇总 project_index.json (双倒排索引+缺失清单)<br/>+ bom_hardware_summary.md (4张板级总表)"]
    N --> O["下游立创EDA Pro Skill 消费<br/>按 Cxxxxxx 放库 -> 差分核对符号/封装 -> 连线/ERC/Layout/DFM"]
```

---

## 2. 仓库目录结构与依赖

```text
hardware-datasheet-skill/
├── pyproject.toml
├── README.md
├── <datasheet-input-dir>/               # 每次测试由用户提供的器件手册和可选 datasheets_manifest.json
├── skills/
│   └── hw-ds/
│       ├── SKILL.md                     # Agent 执行主规范（含子 Agent 并行调度 & 立创EDA Pro 交接协议）
│       └── references/
│           ├── schema-v2.md             # 精简可读 Schema 速查、ERC/DFM 填写规范与反幻觉示例
│           └── subagent-prompt.md       # 标准子 Agent 任务提示词模板（含权威铁律与分批读图策略）
├── src/
│   └── hw_ds/
│       ├── __init__.py                  # 定义 __version__ 与 SCHEMA_VERSION = "2.0"
│       ├── cli.py                       # argparse 子命令入口（冷启动 <100ms）
│       ├── pua_normalize.py             # 字体感知 Symbol/Wingdings PUA -> Unicode 清洗与告警
│       ├── inspector.py                 # PDF(解密/修复/双类矢量/表格提取)/Image/XLSX/CSV/JSON 统一 inspect
│       ├── pdf_renderer.py              # 基于 page.rect 的 render-pages (--grid/--max-dim) 与 PDF/图片 crop-figure
│       ├── batch_planner.py             # 相对路径扫描、missing_datasheets 透传、通用复杂度分组与版本化断点续跑
│       ├── schemas.py                   # Pydantic v2 Schema v2（含立创EDA Pro 核对与 JLC DFM 字段）
│       ├── validator.py                 # 可机检 Error/Warning 两级硬校验引擎
│       ├── renderer.py                  # 确定性渲染 pins.csv / guides / manifest (含 audit_trail) + 清理 _work
│       └── project_index.py             # 双倒排索引 (by_designator/by_lcsc_id) + 4 张板级总表汇总
└── tests/
    ├── test_pua_normalize.py            # 覆盖 Symbol(\uf06c->λ) vs Wingdings(\uf06c->•) vs 未知字体([UNMAPPED])
    ├── test_inspector_and_repair.py     # 覆盖尾部损坏 PDF 修复、空密码加密 PDF、双类矢量页与表格提取
    ├── test_pdf_renderer_and_crop.py    # 覆盖 /Rotate=90 + 非零 CropBox 裁剪、留白、防 OOM 限幅与图片源裁剪
    ├── test_validator_gates.py          # 覆盖全部 E01-E10 & W01-W08（跳号豁免、EP一致性、rendered_pages 机检等）
    ├── test_renderer_and_cleanup.py     # 覆盖动态章节编号、红线置顶、audit_trail 固化与 _work 自动清理
    └── test_batch_and_project_index.py  # 覆盖历史绝对路径免疫、missing_datasheets、通用分组、双倒排索引与板级汇总
```

### `pyproject.toml` 极简依赖

```toml
[project]
name = "hw-ds-extractor"
version = "2.0.0"
description = "Zero-MCP, zero-JDK, visual-first hardware datasheet extractor CLI & Agent Skill for EasyEDA Pro"
requires-python = ">=3.11"
dependencies = [
    "pymupdf>=1.24.0",
    "pydantic>=2.7.0",
    "pillow>=10.0.0",
    "openpyxl>=3.1.0",
]

[project.optional-dependencies]
dev = ["pytest>=8.0.0"]

[project.scripts]
hw-ds = "hw_ds.cli:main"

[build-system]
requires = ["hatchling>=1.24.0"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/hw_ds"]
```

> [!TIP]
> 保持仅 4 个纯 Python / 预编译 Wheel 依赖，完全移除 `opendataloader-pdf`、`rapidocr`、`onnxruntime`、`mcp`、`lxml`、`python-docx`、`rich` 等重型依赖，`uvx` 首次拉起仅需数秒，无需 JDK 17，无后台进程状态管理，零耦合立创EDA Pro 运行态。

---

## 3. CLI 命令契约规范（7 个确定性子命令）

所有命令默认输出干净 JSON（stdout），错误写入 stderr 并返回明确退出码（`0` 成功、`1` 运行/IO 错误、`2` 校验 Error 阻断）。

| 命令 | 用途 | 关键参数与输出 |
|---|---|---|
| `hw-ds inspect <input...> -o <part_dir>` | 体检并建立工作区 `_work/` | 支持 1 或多个文件路径（PDF/图/XLSX/CSV/JSON）；`--part-name`、`--designator`、`--lcsc-id`、`--variant`（锁定具体型号/封装，可选）、`--package`（可选）、`--role-hint`（仅作参考提示）、`--auto-render-max-pages 12`；输出 `_work/inspect.json` + `_work/pages_text/pXXX.txt` + `_work/pages_tables/pXXX_tables.md` + `_work/rendered_pages.json`（若 PDF `<=12` 页自动渲染全部页面至 `_work/page_renders/`；纯图片自动规范化至 `_work/page_renders/`） |
| `hw-ds render-pages <pdf> -o <part_dir> --pages "1-5,10,26-28"` | 高清渲染选定 PDF 页 | `--dpi 200`（默认 200；高密引脚表/小字公差页可传 `300`）、`--max-dim 3600`（长边像素上限防 OOM，超限自动等比降 DPI 并在 JSON 中告警）、`--grid`（默认开启：四边外扩 28px `0–1000` 标尺边框 + 极淡网格）；每次渲染追加写入 `_work/rendered_pages.json` |
| `hw-ds crop-figure <source> -o <part_dir> --id fig_01 ...` | 归档核心图纸到 `figures/` | **同时支持 PDF 源与图片源（含 XLSX 提取图）**：PDF 源必填 `--page <int>`，图片源省略 `--page`；`--mode full\|crop`、`--bbox x0,y0,x1,y1`（`0–1000` 归一化坐标，基于 `page.rect` / 原图尺寸，自动外扩 `1.5%` 安全留白防切字）、`--rotate 0\|90\|180\|270`、`--dpi 220`（高密细图支持 `300`）、`--max-dim 3600`、`--trim`（可选去白边）、`--type <figure_type>`、`--title "..."`；立即写入 `figures/<id>_p<XX>.png`（图片源为 `figures/<id>.png`）并追加记录至 `_work/cropped_figures.json` |
| `hw-ds schemas [pins\|schematic\|pcb\|figures\|all]` | 打印 Schema v2 JSON 模板 | 输出精简 JSON Schema 与字段说明（含立创EDA Pro ERC/DFM 枚举值），供子 Agent 零猜错写 JSON |
| `hw-ds render <part_dir>` | 校验 + 渲染 + 固化审计轨迹 + 清理 `_work/` | 执行 Pydantic + 机检硬闸门校验；有 Error 时返回 exit code `2` 并打印逐条修复建议（**不清理 `_work/`**）；0 Error 时确定性渲染 `pins.csv`、`schematic_guide.md`、`pcb_guide.md`、`figures_index.json`、`manifest.json`（含轻量 `audit_trail`）并**自动删除 `_work/`**（加 `--keep-work` 保留） |
| `hw-ds batch-plan <src_dir> -o <out_dir>` | 扫描项目目录生成并行派发计划 | `--manifest <bom.json\|csv>`（自动探测 `<src_dir>/datasheets_manifest.json`）、`--force`（忽略断点重跑）、`--max-group-size 4`；强制按 `filename` 相对 `<src_dir>` 解析，全量保留 `missing_datasheets`，输出 `<out_dir>/batch_plan.json` |
| `hw-ds build-project-index <out_dir>` | 汇总所有已验证器件 + 板级总表 | 扫描 `<out_dir>/*/manifest.json` 与 `<out_dir>/batch_plan.json`（读取 `missing_datasheets`），生成 `<out_dir>/project_index.json`（含 `by_designator` / `by_lcsc_id` 双倒排索引）与 `<out_dir>/bom_hardware_summary.md`（含 4 张板级设计总表） |

---

## 4. 核心模块实现细节

### 4.1 损坏/加密 PDF 处理与统一 `inspector.py`

1. **权限加密自动解锁与受损 PDF 静默自修复**：
   - **加密处理**：使用 `pymupdf.open(str(pdf_path))` 打开后，若 `doc.is_encrypted` 或 `doc.needs_pass` 为真，自动尝试空密码 `doc.authenticate("")`（解决厂商禁止复制文本的权限加密 PDF）；若仍无法打开，返回退出码 `1` 及明确 `error: "PDF requires user password"`，并在 `inspect.json` 记录 `was_encrypted: true`。
   - **损坏自修复**（根治 `Q6_AO3400A` 尾部多 9,119 字节导致崩溃）：若 `doc.is_repaired` 为真，或直接读写失败，记录 `repaired: true` 并轻量转存到 `_work/repaired.pdf`（`doc.save(repaired_path, garbage=3, deflate=True)`），后续 `render-pages` / `crop-figure` 均自动优先读取修复版。
2. **全页元数据画像（零丢页、零删节、双类矢量检测）**：
   - 遍历 `1..N` 页，每页记录：
     - `page`（1-indexed）
     - `page_width_pt`、`page_height_pt`、`rotation`（`page.rotation`，便于审计）
     - `char_count`（清洗后有效字符数）
     - `vector_drawings_count`（`len(page.get_drawings())`，超大页超过 `20000` 条路径时截断计数并标记 `very_dense_vector: true` 防止卡死）
     - `non_axis_vector_count`（统计 `drawings` 中包含贝塞尔曲线 `c`、斜线段或圆弧的图元数，精准区分“真正的封装/原理图 CAD 矢量”与“普通横竖线表格边框”）
     - `image_count`（`len(page.get_images(full=True))`）
     - `is_scanned_like`（`char_count < 30 and image_count >= 1`）
     - `is_zero_text_vector_page`（`char_count < 80 and vector_drawings_count >= 80`，精准捕获 `TPS63020` p.26–28 这类纯矢量无文本 CAD 页）
     - `has_non_table_vector_graphics`（`non_axis_vector_count >= 40` 或 `vector_drawings_count >= 250 and non_axis_vector_count >= 15`，**捕获顶部带大段标题/公差表、底部带纯矢量封装图的混合页**，杜绝旧版 `char_count < 80` 漏判！）
     - `is_vector_cad_like`（`is_zero_text_vector_page or has_non_table_vector_graphics`）
     - `pua_chars_found` / `has_unmapped_glyphs`（见 4.2 节）
     - `first_lines`（清洗后的前 4 行非页眉文本，最多 260 字符）
     - `advisory_tags`（仅供参考的轻量标签：`toc` / `pinout` / `electrical` / `abs_max` / `schematic` / `package_pcb` / `register_map_likely` / `vector_cad`，**绝不作为删除依据**）
   - 同步提取 PDF 内置书签 `doc.get_toc(simple=True)` 写入 `inspect.json`。
   - **双栏防串行文本 + 结构化表格提取**：
     - 文本通道使用 `page.get_text("dict")` 按阅读块（blocks）输出经字体感知 PUA 清洗后的纯文本至 `_work/pages_text/p001.txt`（避免双栏排版用全局 `sort=True` 导致左右栏拼成一行）。
     - 对数字 PDF（非 `is_scanned_like`），同步调用 PyMuPDF 内置 `page.find_tables()`，若检测到表格则将其渲染为清晰 Markdown 表格写入 `_work/pages_tables/p001_tables.md`，作为子 Agent 核对高密引脚表与电性表的精确字符真值参考。
   - 初始化并维护 `_work/rendered_pages.json`（记录已实际落盘 PNG 的页码、文件路径、DPI、是否带 grid），供 `validator.py` 机检。
3. **非 PDF 输入适配**：
   - **纯图片（单/多张）**：规范化为 PNG/检查分辨率（`<800px` 宽打低分辨率警告），复制到 `_work/page_renders/img_001.png...`，并记录至 `_work/rendered_pages.json`，写 `inspect.json`（`source_type="image"`）。
   - **XLSX / CSV / JSON**：
     - `XLSX`：用 `openpyxl(data_only=True)` 还原合并单元格，每个 Sheet 导出为可读 Markdown 表 + CSV 放入 `_work/tables/`，内嵌图提取至 `_work/page_renders/` 并记录至 `_work/rendered_pages.json`。
     - `CSV`：自动探测 UTF-8 / UTF-8-SIG / GBK 编码，导出规范表。
     - `JSON`：递归展开并自动识别 LCSC `paramVOList` / DigiKey `Parameters` / Mouser `ProductAttributes` 参数数组，输出干净文本到 `_work/pages_text/json_001.txt`。

### 4.2 字体感知 Symbol / Wingdings PUA 清洗器（`pua_normalize.py`）

> [!CAUTION]
> **严禁不区分字体名全局硬替换 `U+F000–U+F0FF`！** 在 `Symbol` 字体中 `\uf06c` 是物理符号 **`λ`**，而在 `Wingdings` 中 `\uf06c` 是项目圆点 **`•`**；未知自定义子集字体中的 PUA 码位更是含义任意。硬替换会导致静默错译且逃过校验。

实现规范：
1. 在 `inspector.py` 解析 PDF 文本时，必须通过 `page.get_text("dict")` 遍历每个 `span`，将 `(span["text"], span["font"])` 传入 `normalize_span_text(text, font_name)`：
   - **当 `font_name` 匹配 `Symbol` / `MT-Extra`（大小写不敏感子串）**，同时应用 `SYMBOL_PUA_MAP` 与 **Adobe Symbol Encoding `SYMBOL_ASCII_MAP`**（处理老手册中 `m`→`µ`、`W`→`Ω`、`p`→`π`、`D`→`Δ` 等 ASCII 码位，避免 1000× 量级误读），并在 `inspect.json` 统计 `symbol_ascii_remapped`；`page.find_tables()` 表格单元格同样通过 span 坐标匹配走同一套字体感知清洗，Type3 字体页标记 `untrusted_text_font: true`。
   - **当 `font_name` 匹配 `Wingdings` / `Webdings`**，应用 `WINGDINGS_PUA_MAP`：
     ```python
     WINGDINGS_PUA_MAP: dict[str, str] = {
         "\uf06c": "•", "\uf075": "◆", "\uf0a7": "▪", "\uf0d8": "➢",
         "\uf0fc": "✓",
     }
     ```
   - **全字体通用安全标点**：仅转换 Unicode 全角标点（`\uff0e -> "."`, `\uff0d -> "-"`）。
   - **其余未知字体中的任意 `U+E000–U+F8FF`、`U+FFFD`、`U+FFFF`**（如 `ESP32-S3` 的 `50 \uffff`）：**绝不猜测映射**，统一替换为占位符 `[UNMAPPED:U+XXXX]`，并在 `inspect.json` 对应页标记 `has_unmapped_glyphs: true`，强制子 Agent 以该页视觉渲染图为准！

### 4.3 基于 `page.rect` 的高清渲染、防切字裁剪与防 OOM（`pdf_renderer.py`）

1. **统一视觉坐标系基准（根治 `/Rotate` 与非零 `CropBox` 偏移）**：
   - 在 PyMuPDF 中，`page.rect` 始终代表已应用页面自带 `/Rotate` 与 `CropBox` 之后的最终视觉矩形，且其左上角 `(rect.x0, rect.y0)` **不一定为 `(0, 0)`**。
   - **铁律**：`render-pages` 与 `crop-figure` 均严格以 `rect = page.rect` 为 `0–1000` 坐标映射基准：
     ```python
     pad_x = 0.015 * rect.width
     pad_y = 0.015 * rect.height
     rx0 = max(rect.x0, rect.x0 + (x0 / 1000.0) * rect.width - pad_x)
     ry0 = max(rect.y0, rect.y0 + (y0 / 1000.0) * rect.height - pad_y)
     rx1 = min(rect.x1, rect.x0 + (x1 / 1000.0) * rect.width + pad_x)
     ry1 = min(rect.y1, rect.y0 + (y1 / 1000.0) * rect.height + pad_y)
     clip_rect = pymupdf.Rect(rx0, ry0, rx1, ry1)
     ```
2. **防 OOM 像素限幅保护**：
   - 渲染前预估像素尺寸 `est_w = clip_rect.width * dpi / 72.0`、`est_h = clip_rect.height * dpi / 72.0`。
   - 若 `max(est_w, est_h) > max_dim`（默认 `3600px`），自动按比例下调 `effective_dpi` 使长边 `<= max_dim`，并在 CLI 返回 JSON 中记录 `dpi_clamped: true, effective_dpi: ...`，防止超大 A1/A0 工程图撑爆内存或导致多模态模型模糊缩图。
3. **`render-pages --grid`**：
   - 默认 `--dpi 200`（子 Agent 遇高密引脚表、4–5pt 公差小数点或模糊扫描页时，可主动重调 `--dpi 300` 精读）。
   - 开启 `--grid` 时，在页面图像**四周外扩 28px 浅灰标尺边框**（不覆盖原图正文），沿水平与垂直方向每 `100` 单位（0..1000）绘制短刻度线与数字标签，图内叠加极淡（alpha=18%）虚线网格。
   - 每次渲染成功必须同步更新 `_work/rendered_pages.json`。
4. **`crop-figure`（PDF 源与图片源统一契约）**：
   - 输入始终指向**原始 PDF（或 `_work/repaired.pdf`）或原始图片文件（含 XLSX 提取图）**，绝不从带 `--grid` 标尺的预览图二次截图！
   - **PDF 源**：需传 `--page <int>`，按上述 `page.rect` 映射并渲染 `220 DPI`（可选 `300 DPI`）PNG。
   - **图片源**：省略 `--page`，用 Pillow 打开原图，按 `(w, h)` 对 `0–1000` 坐标反算并自动外扩 `1.5%` 留白（clamp 到 `[0, w]` / `[0, h]`）裁剪。
   - `--mode full`：整页/整图无损导出（可选 `--trim` 去除纯白边距并保留 16px 呼吸边）。
   - `--rotate 0|90|180|270`：按顺时针旋转校正（如 `ES8311` / `ES7210` 竖排 90° QFN 封装图），保证 `figures/` 内每张图正向可读。
   - 按 `SHA-256` 去重检测：若同一目录重复裁出逐字节相同图片，拒绝写入并提示已有 `figure_id`；每次成功裁剪记录坐标、DPI、旋转角与哈希至 `_work/cropped_figures.json`（最终归档进 `manifest.json` 的 `audit_trail`）。

### 4.4 面向立创生态的批量计划与断点续跑（`batch_planner.py`）

1. **以 Manifest 为全量基准 + 相对路径解析铁律**：
   - 自动探测 `<src_dir>/datasheets_manifest.json`（或 `--manifest` 指定文件）。
   - **严禁信任 manifest 内的历史绝对路径 `path`**（如旧目录 `E:\My_Prj\...`），强制按 `Path(src_dir) / entry["filename"]` 解析本地文件！
   - **显式保留 `missing_datasheets`（防静默蒸发）**：若 manifest 中条目满足 `ok == false`、`filename` 为空、或 `<src_dir>/<filename>` 不存在（例如真实项目中的 `U6_PN5321A3HN` 404 失败与 `J3_THD05175-24CL-GF` 立创无 PDF），必须完整收入 `batch_plan.json` 的 `missing_datasheets` 列表（含 `designator`, `lcsc_id`, `model`, `role`, `error`），绝不静默丢弃！
   - 同步扫描 `<src_dir>` 下未出现在 manifest 中的其余支持格式文件（自动忽略 `README.md`、`datasheets_manifest.json` 及隐藏目录），按独立器件纳入计划。
   - `part_slug` 命名与冲突去重：若多个器件生成相同 slug，自动拼接 `lcsc_id` 或序号，杜绝相互覆盖输出目录。
   - 计算联合 `source_sha256`（单文件为文件哈希；单器件多文件混合输入为按相对名排序后所有文件哈希的组合 SHA-256）。
2. **版本化断点续跑与崩溃恢复**：
   - 检查 `<out_dir>/<part_slug>/manifest.json`：仅当 `status == "verified"` 且 `source_sha256` 一致且 `schema_version == CURRENT_SCHEMA_VERSION` 且未传 `--force` 时，标记 `action: "skip_verified"`；
   - 若 `<out_dir>/<part_slug>/_work/` 存在但无已验证 `manifest.json`，标记 `action: "resume_or_retry"`（上次中途中断，需重跑）。
3. **通用复杂度自动分组算法（去除特定项目料号硬编码）**：
   - 结合 BOM 元数据 + `pymupdf` 毫秒级预检判定，泛化至任意硬件项目：
     - **`complex_ic`（1 器件 = 1 子 Agent）**：满足以下任一条件 →
       1. BOM 位号含 `U` 前缀（如 `U1`, `U4`，绝大多数核心 IC/模组）；
       2. PDF 总页数 `> 8` 页；
       3. 扫描页数 `> 4` 页或高矢量 CAD 页数 `>= 3` 页；
       4. 型号/角色命中通用复杂器件品类词（`MCU|MPU|SoC|FPGA|PMIC|Buck|Boost|LDO|Charger|Codec|ADC|DAC|AMP|IMU|Sensor|RF|BLE|WiFi|NFC|Transceiver|Driver|Display|EPD|Module`）。
     - **`discrete_simple`（每组最多 `max_group_size=4` 颗，合并总页数 `<= 20` 页 = 1 子 Agent）**：满足上述之外的短手册分立/无源/机电件（如 `D*`/`Q*`/`Y*`/`SW*`/`J*`/`FB*`/`L*` 等 `<= 8` 页器件）。
   - 输出 `<out_dir>/batch_plan.json`，包含 `missing_datasheets` 及 `groups: [{group_id, group_type, parts: [{part_slug, input_paths, output_dir, designator, designator_list, lcsc_id, model, role_hint, source_sha256, total_pages, is_scanned, action}]}]`。

---

## 5. Schema v2（立创EDA Pro 增强版）与可机检校验闸门

### 5.1 核心 Pydantic v2 模型（`schemas.py`）

保留“按需渐进加载”的 4 份 JSON 交付结构（`pins.json`、`schematic_spec.json`、`pcb_spec.json`、`figures_notes.json`），全面补齐立创EDA Pro ERC/封装对账、嘉立创 DFM、视角基准及机检字段：

```python
DeviceClass = Literal[
    "ic", "module", "discrete", "passive_crystal",
    "electromechanical", "display", "connector"
]

CheckStatus = Literal["passed", "conflict_found", "not_applicable_no_source"]

class ProvenanceMixin(BaseModel):
    source_page: Optional[int] = None          # 1-indexed PDF页/图片序号
    source_location: str = ""                  # 如 "p.5 §6.2", "p.28 Fig.7", "sheet:Pins"

class MissingSourceItem(BaseModel):
    field: str                                 # 如 "pcb_land_pattern", "package_mechanical_outline", "abs_max_ratings"
    reason: str                                # 明确说明“源手册未提供，需查阅 IPC-7351 / 立创系统库核对”
    checked_pages: list[int] = Field(default_factory=list)

class SourceConflict(BaseModel):
    conflict_type: Literal[
        "datasheet_internal",                  # 手册自身表vs图/页间冲突（如 ES7210 Pin 3/4）
        "bom_vs_datasheet",                    # BOM/manifest 描述与原厂手册冲突（如 MK1-MK2 顶进音 vs Bottom-Port）
        "lceda_lib_vs_datasheet"               # 立创库/商城描述与原厂手册冲突
    ] = "datasheet_internal"
    topic: str                                 # 如 "Pin 3 / Pin 4 CDATA vs CCLK swap" 或 "Acoustic port orientation"
    location_a: str                            # 如 "datasheets_manifest.json role: 顶进音"
    location_b: str                            # 如 "p.1 & p.6 Datasheet: Bottom-Port acoustic hole"
    resolution: str                            # 明确“以原厂 Datasheet 为准”及工程处理建议

class PinEntry(ProvenanceMixin):
    pin_number: str                            # 单一管脚号（允许 A1, EP, MH1, S1-1 等合法脚号；严禁合并如 "3, 4" / "1-4"）
    pin_name: str
    io_type: Literal[
        "Power", "Ground", "Input", "Output", "Bidirectional",
        "Analog", "RF", "NC", "ThermalPad", "Mechanical", "Passive"
    ]
    driver_type: str = ""                      # 如 "Open-Drain", "Push-Pull", "Tri-State"（决定是否必加上拉）
    internal_pull: str = ""                    # 如 "100kΩ pull-up", "Weak pull-down", "None"
    max_voltage_or_5v_tolerant: str = ""       # 如 "5V tolerant", "VDDIO + 0.3V"
    unconnected_action: Literal[
        "", "mark_nc_x", "tie_to_gnd", "tie_to_vdd",
        "must_leave_floating", "see_note"
    ] = ""                                     # 直接映射立创EDA Pro ERC：悬空放 X 标志 / 必接 GND / 严禁接地等
    power_domain: str = ""
    default_state: str = ""
    function: str
    schematic_note: str = ""

class PinoutResult(BaseModel):
    schema_version: str = "2.0"
    part_number: str
    manufacturer: str = ""
    designator_hint: str = ""                  # 来自 BOM，如 "U4" 或 "Q3, Q4, Q5"
    lcsc_id: str = ""                          # 立创编号，如 "C2913202"
    selected_variant: str = ""                 # 锁定的具体订货型号/封装变体（如 "ESP32-S3-WROOM-1-N16R8"）
    available_variants_in_source: list[str] = Field(default_factory=list)
    device_class: DeviceClass
    package_or_connector: str                  # 如 "VSON-14 (DSJ) 4.0x3.0mm + PowerPAD"
    marking_code: str = ""                     # 丝印代码，如 "J3Y", "UL26", "T271"
    summary: str
    pin_count: int                             # 必须等于 len(pins)
    has_exposed_pad: bool = False
    omitted_pins: list[str] = Field(default_factory=list)  # 物理去脚显式声明（如高压隔离/去脚封装跳过的脚号）
    pins: list[PinEntry]
    missing_source_data: list[MissingSourceItem] = Field(default_factory=list)
    source_conflicts: list[SourceConflict] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)

class ElectricalLimit(ProvenanceMixin):        # 绝对最大额定值专用
    parameter: str                             # 如 "Supply Voltage VCC", "Storage Temperature", "ESD HBM", "TJ_max"
    symbol: str = ""
    min_val: str = ""
    max_val: str = ""
    unit: str
    condition: str = ""

class ElectricalCharacteristic(ProvenanceMixin): # 关键工作电性参数（含分立/晶振/MOS/DC逻辑电平）
    parameter: str                             # 如 "RDS(on)", "VGS(th)", "Load Capacitance", "VIH (5V)", "Active RF TX Peak"
    symbol: str = ""
    condition: str = ""
    min_val: str = ""
    typ_val: str = ""
    max_val: str = ""
    unit: str
    notes: str = ""

class DesignFormula(ProvenanceMixin):          # 关键计算公式专用，杜绝丢 π / 负号 / 分数线
    name: str
    formula: str
    variables_and_constraints: str
    example: str = ""

class PowerRail(ProvenanceMixin):
    rail_name: str
    voltage_min: str = ""
    voltage_typ: str = ""
    voltage_max: str = ""
    abs_max: str = ""
    max_current: str = ""
    decoupling_requirement: str = ""

class ExternalComponent(ProvenanceMixin):
    ref_or_role: str
    value_spec: str
    package_and_rating_hint: str = ""          # 如 "0402 X5R >=10V 1%", "Isat>=2.5A DCR<50mΩ"（便于选立创基础库）
    connected_pins: list[str] = Field(default_factory=list)
    purpose: str = ""
    formula_or_selection_rule: str = ""

class InterfaceSpec(ProvenanceMixin):
    interface_name: str
    signals: list[str] = Field(default_factory=list)
    logic_voltage: str = ""
    max_frequency_or_rate: str = ""
    address_or_id_config: str = ""             # 专门记录 I2C 地址表，如 "SA0=VDDIO->0x6A, SA0=GND->0x6B"
    pull_up_down_or_termination: str = ""
    timing_constraints: list[str] = Field(default_factory=list)

class DesignRule(ProvenanceMixin):
    severity: Literal["MUST", "RECOMMENDED", "WARNING"] = "MUST"
    topic: str
    rule: str

class CrossCheckAudit(BaseModel):              # 三态复核声明 + 配合 _work/rendered_pages.json 机检
    pinout_vs_schematic_status: CheckStatus
    dimensions_vs_drawing_status: CheckStatus
    units_and_magnitude_status: CheckStatus
    na_reasons: dict[str, str] = Field(default_factory=dict)  # 当任一项为 not_applicable_no_source 时必填原因
    pages_visually_inspected: list[int]        # 必须为 _work/rendered_pages.json 实际已渲染页的子集！
    notes: str = ""

class SchematicSpec(BaseModel):
    schema_version: str = "2.0"
    part_number: str
    absolute_maximum_ratings: list[ElectricalLimit] = Field(default_factory=list)
    power_rails: list[PowerRail] = Field(default_factory=list)
    key_electrical_characteristics: list[ElectricalCharacteristic] = Field(default_factory=list)
    thermal_parameters: list[ElectricalCharacteristic] = Field(default_factory=list)  # R_θJA, R_θJC, T_J_max 等热参数
    design_formulas: list[DesignFormula] = Field(default_factory=list)
    power_sequence: list[str] = Field(default_factory=list)
    external_components: list[ExternalComponent] = Field(default_factory=list)
    interfaces: list[InterfaceSpec] = Field(default_factory=list)
    strapping_and_boot_pins: list[str] = Field(default_factory=list)
    unused_pin_handling: list[str] = Field(default_factory=list)
    schematic_rules: list[DesignRule] = Field(default_factory=list)
    missing_source_data: list[MissingSourceItem] = Field(default_factory=list)
    source_conflicts: list[SourceConflict] = Field(default_factory=list)
    cross_check: CrossCheckAudit

class MechanicalDimension(ProvenanceMixin):
    feature: str
    min_val: str = ""
    nominal: str = ""
    max_val: str = ""
    tolerance: str = ""                        # 仅允许与 unit 同单位的公差（如 "±0.10"）
    unit: str = "mm"
    alt_unit_note: str = ""                    # 英制参考值独立存放（如 "150 mil"），绝不污染 tolerance

class PcbSpec(BaseModel):
    schema_version: str = "2.0"
    part_number: str
    package_or_connector_type: str
    pinout_view: Literal["top_view", "bottom_view", "unspecified"] = "unspecified"
    land_pattern_view: Literal["top_view", "bottom_view", "unspecified"] = "unspecified"
    pin1_location_and_order: str = ""          # 如 "Top View: Pin 1 bottom-left, CCW"（核对立创封装 0° 方向与 SMT 极性）
    pin1_and_polarity_marking: str = ""        # 如 "Pin 1 dot / Color band denotes cathode / Bottom-port acoustic hole"
    pitch_mm: str = ""                         # 关键引脚节距摘要，如 "0.50", "0.40", "1.27"
    body_size_mm: str = ""                     # 关键本体外形摘要，如 "4.0 x 3.0 x 0.90"
    max_height_mm: str = ""                    # 3D 装配限高，如 "1.10"
    mating_connector_recommendation: str = ""
    dimensions: list[MechanicalDimension] = Field(default_factory=list)
    pcb_cutouts_and_holes: list[str] = Field(default_factory=list)        # 明确区分器件本体孔 vs PCB 实际加工开孔/声孔/NPTH 定位孔/挖槽
    land_pattern_and_pad_notes: list[str] = Field(default_factory=list)
    stencil_and_solder_mask_notes: list[str] = Field(default_factory=list)
    thermal_and_via_requirements: list[str] = Field(default_factory=list)
    high_speed_or_impedance_rules: list[str] = Field(default_factory=list)
    keepout_and_mechanical_clearance: list[str] = Field(default_factory=list)
    lceda_footprint_verify_points: list[str] = Field(default_factory=list) # 立创EDA Pro 放置系统库后逐项差分核对清单
    jlc_dfm_alerts: list[str] = Field(default_factory=list)               # 嘉立创 PCB/SMT 工艺红线（盘中孔/钻孔径/钢网冲突/禁洗板）
    pcb_layout_rules: list[DesignRule] = Field(default_factory=list)
    soldering_and_msl_notes: list[str] = Field(default_factory=list)
    missing_source_data: list[MissingSourceItem] = Field(default_factory=list)
    source_conflicts: list[SourceConflict] = Field(default_factory=list)

class FigureNote(BaseModel):
    figure_id: str
    file_name: str                             # "figures/fig_01_p04.png"
    source_page: Optional[int] = None          # PDF 源为 1-indexed 页码；纯图片源可为图片序号
    figure_type: Literal[
        "pinout_diagram", "typical_application", "block_diagram",
        "mechanical_outline", "land_pattern", "stencil_pattern",
        "pcb_layout_example", "timing_diagram", "reflow_profile", "other"
    ]
    title: str
    summary: str
    key_observations: list[str] = Field(default_factory=list)
```

### 5.2 两级确定性可机检校验闸门（`validator.py`）

`hw-ds render <part_dir>` 执行以下确定性规则，分为 **Error（阻断通过，退出码 2，强制子 Agent 自修）** 与 **Warning（写入 `manifest.json` 并在指南置顶提示，不阻断）**：

| 级别 | 规则编号 | 校验逻辑 |
|---|---|---|
| **ERROR** | `E01_PROVENANCE` | 全部结构化项（`PinEntry`、`PowerRail`、`ElectricalLimit`、`ElectricalCharacteristic`、`thermal_parameters`、`ExternalComponent`、`InterfaceSpec`、`MechanicalDimension`、`DesignFormula`、`DesignRule` 及 `SourcedNote`）均须提供有效范围内的 `source_page`（`1..total_pages`）或具象 `source_location`（拒绝 `"datasheet"` 等空泛占位词） |
| **ERROR** | `E02_PIN_INTEGRITY` | `pins` 不能为空；`pin_count == len(pins)`；禁止重复 `pin_number`；**精准拦截单行合并多脚**（拦截含 `,` `/` 空白或纯数字范围 `^\d+\s*[-~]\s*\d+$`，**放行合法复合脚号**如 `S1-1`、`SH-1`、`A-1`、`A1..M12`）；**强制校验 `has_exposed_pad` 与 `io_type == "ThermalPad"` 一致性**（真则必有、假则必无）；纯数字跳号不再直接报 Error（见 `W06`），避免逼出假引脚 |
| **ERROR** | `E03_NO_PUA_GARBAGE` | 扫描 4 份 JSON 全部字符串，出现任何 `U+E000–U+F8FF`、`U+FFFD`、`U+FFFF` 或 `[UNMAPPED:...]` 直接阻断 |
| **ERROR** | `E04_UNIT_TOLERANCE_SANITY` | `MechanicalDimension` 的 `unit == "mm"` 时，若 `tolerance` 含 `mil` / `inch` / `in` 直接阻断；`min_val`/`nominal`/`max_val` 不可三者全空 |
| **ERROR** | `E05_ABS_MAX_REQUIRED` | 当 `device_class in ("ic", "module", "discrete")` 时，`absolute_maximum_ratings` 不能为空（除非 `missing_source_data` 显式声明 `abs_max_ratings` 且满足 `E12`） |
| **ERROR** | `E06_POWER_RAIL_BOUNDS` | 当 `device_class in ("ic", "module")` 时，`power_rails` 不能为空，且主供电轨 `voltage_min` 与 `voltage_max` 不可同时为空（除非在 `missing_source_data` 声明且满足 `E12`） |
| **ERROR** | `E07_ELECTRICAL_SPECS` | `key_electrical_characteristics` 不能为空（支持通过 `missing_source_data` 显式声明豁免且满足 `E12`） |
| **ERROR** | `E08_PCB_DIMS_OR_DECLARED` | `pcb_spec.dimensions` 为空时，必须在 `pcb_spec.missing_source_data` 中显式声明 `package_mechanical_outline` 且满足 `E12`，否则阻断 |
| **ERROR** | `E09_FIGURE_INTEGRITY` | `figures_notes.json` 中每个 `file_name` 必须在 `figures/` 实际存在且为有效非空 PNG；反向检查 `figures/` 内不能有未索引孤儿图；禁止 `figures/` 内存在两张 `SHA-256` 完全相同的重复图 |
| **ERROR** | `E10_CROSS_CHECK_GATE` | **机器可验证复核闸门**：① 三项状态必填，若为 `not_applicable_no_source` 则 `na_reasons` 必须给出对应原因；② 对 PDF/图片输入，读取 `_work/rendered_pages.json`，**强制校验 `pages_visually_inspected` 非空且必须是实际已渲染页的子集**；③ 任何被 `source_page` 引用的 `is_scanned_like` 页或 `has_unmapped_glyphs` 页必须已在 `_work/rendered_pages.json` 中真实渲染 |
| **ERROR** | `E11_VALUE_GROUNDING` | **数值落地校验**：对数字型可信页（非扫描、无未映射字形、非 Type3 字体），检查 Abs Max、供电轨、电性、热参数与机械尺寸的数值与符号是否真实出现在该页清洗后文本/表格中（不匹配报 Error；扫描/未映射/Type3 页降级为 `W09`） |
| **ERROR** | `E12_EXEMPTION_AUDIT` | **豁免口与品类锚定审计**：`E05–E08` 的 `missing_source_data` 豁免必须附已渲染的 `checked_pages` 并覆盖对应 `advisory_tags` 候选页；`ic`/`module` 不可同时豁免 ≥ 3 项核心闸门；从 `expected_device_class`（`ic`/`module`）降级 `device_class` 时必填 `class_override_reason`；`hw-ds render` 默认最多 3 轮重试，超限写 `status: "failed_validation"` 的 `manifest.json` 并保留 `_work/`，由 `build-project-index` 显式暴露于 `failed_or_unverified` |
| **WARNING** | `W01_UNINSPECTED_CAD_PAGE` | 对照 `_work/inspect.json`：若源 PDF 存在 `is_vector_cad_like == true` 的页，且该页既不在 `pages_visually_inspected` 中又未被任何 `source_page` 引用，发出高优先级告警 |
| **WARNING** | `W02_MISSING_LAND_PATTERN` | 若 `land_pattern_and_pad_notes` 为空且 `missing_source_data` 声明无焊盘图，在 `manifest.json` 和 `pcb_guide.md` 顶部生成醒目提醒 |
| **WARNING** | `W03_SOURCE_CONFLICTS` | 当存在任何 `source_conflicts` 时，写入 `manifest.json` 的 `critical_warnings` 并在 `schematic_guide.md` 与 `pcb_guide.md` 顶部以 `> [!WARNING]` 置顶展示 |
| **WARNING** | `W04_PART_NUMBER_FILENAME` | 检测到 `part_number` 包含源文件名修饰（如 `D1_..._C2687116`）时提醒规范化为纯器件型号 |
| **WARNING** | `W05_MULTI_VARIANT_AMBIGUITY` | 手册记录了多个变体（`len(available_variants_in_source) > 1`）但 `selected_variant` 与 `lcsc_id` 均为空时发出高危选型歧义告警 |
| **WARNING** | `W06_PIN_NUMBER_GAP` | 纯数字脚号存在跳号且跳过脚号未在 `omitted_pins` 中显式声明时，发出漏脚复查告警（绝不强报 Error 逼出假引脚） |
| **WARNING** | `W07_UNMATCHED_PIN_REF` | `external_components.connected_pins` 中引用的引脚号/引脚名未匹配到 `pins.json` 中任何条目时发出交叉引用不一致告警 |
| **WARNING** | `W08_VIEW_ORIENTATION_MISSING` | 对 `ic`/`module`/`display` 或 `is_polarized=true` / 底进音 / 极性器件，若 `pinout_view` 或 `land_pattern_view` 为 `unspecified`，发出防镜像封装告警 |
| **WARNING** | `W09_VALUE_GROUNDING_UNVERIFIED` | 扫描页、含未映射字形页或 Type3 字体页中无法通过文本层验证的提取数值，汇总提示人工/视觉复核 |
| **WARNING** | `W10_DEVICE_CLASS_OVERRIDE` | `pins.device_class` 与 `expected_device_class` 不一致时提示复核 |
| **WARNING** | `W11_OFFLINE_LCEDA_CONFLICT` | 离线阶段写入 `lceda_lib_vs_datasheet` 时提示须由下游立创EDA Pro Skill 实库复核；同时 `jlc_dfm_alerts` 由 `jlc_dfm.py`（版本化基线 `JLC-2026-Q4`）根据 `pcb_spec.dfm_facts` 确定性生成 |

### 5.3 确定性渲染、审计留存与板级总索引（`renderer.py` & `project_index.py`）

1. **单器件渲染（`renderer.py`）**：
   - **动态连续节号**：`schematic_guide.md` 与 `pcb_guide.md` 仅渲染非空章节，按实际渲染顺序动态编号 `## 1.`、`## 2.`...，杜绝跳号。
   - **顶部红线置顶**：若有 `source_conflicts`、`missing_source_data` 或 `jlc_dfm_alerts`，自动在 Markdown 顶部渲染 `> [!WARNING]` 提示块。
   - **自动关联图纸**：在 `schematic_guide.md` 和 `pcb_guide.md` 对应章节自动插入匹配类型的 `figures/*.png` 相对路径与摘要。
   - **固化 `audit_trail` 后再删 `_work/`**：在清理 `_work/` 之前，将极轻量的审计追踪块写入 `manifest.json`（包含 `total_pages`、`repaired`、`was_encrypted`、`rendered_pages`、`visually_inspected_pages`、`vector_cad_pages`、`pua_stats`、`cropped_figures` 参数），做到既省 99% 磁盘空间又不丧失事后溯源能力。
   - **最终单器件交付目录（自动删除 `_work/` 后）**：
     ```text
     <out_dir>/<part_slug>/
     ├── manifest.json          # ~2 KB：总入口、status=verified、lcsc_id、designators、冲突/DFM警告、audit_trail
     ├── pins.csv               # 完整逐脚表（含 io_type、driver_type、unconnected_action、source_page）
     ├── pins.json
     ├── schematic_spec.json
     ├── schematic_guide.md     # 含红线置顶、Abs Max、供电轨、热参数、电性表、公式、BOM建议、接口地址、时序
     ├── pcb_spec.json
     ├── pcb_guide.md           # 含红线置顶、Top/Bottom视角、Pin-1方向、本体vs PCB开孔、立创库核对清单、JLC DFM
     ├── figures_index.json
     └── figures/               # 仅含精裁/正向旋转后的核心图纸（通常 2-5 张）
     ```

2. **项目级总索引与 4 张板级总表（`project_index.py`）**：
   - `hw-ds build-project-index <out_dir>` 汇总所有 `<out_dir>/*/manifest.json` 及 `batch_plan.json` 的 `missing_datasheets`，输出：
     - **`<out_dir>/project_index.json`**：
       - `by_designator`：**拆开合并位号**（如把 `"Q3, Q4, Q5"` 拆成 `"Q3"`, `"Q4"`, `"Q5"` 三条独立键），全部精确指向对应 `<part_slug>` 目录，方便立创EDA Pro 下游按任意单个位号瞬时查询；
       - `by_lcsc_id`：按 `Cxxxxxx` 精确指向对应 `<part_slug>` 目录；
       - `missing_datasheets`：显式列出所有缺失手册器件（`U6`, `J3` 等），含报错原因与立创编号；
       - `critical_alerts`：汇总全部 `source_conflicts`、`jlc_dfm_alerts` 与高危 Warning。
     - **`<out_dir>/bom_hardware_summary.md`**（零额外 LLM 成本，纯 Python 聚合渲染 4 张板级设计总表）：
       1. **红线与缺失手册置顶区**：列出缺 PDF 器件清单、全部 `bom_vs_datasheet` / `datasheet_internal` 冲突；
       2. **全板电源域、上电时序与峰值电流预算表**；
       3. **全板共享总线（I2C/SPI/UART）地址与电平域矩阵**（一眼排查 I2C 地址冲突与电平转换需求）；
       4. **全板特殊 PCB 机械约束、立创封装复核项与嘉立创 DFM 工艺汇总表**（集中展示声孔、定位孔、板边伸出件、天线净空、盘中孔、钢网厚度冲突、禁洗板与 MSL）。

---

## 6. `skills/hw-ds/SKILL.md` 编排与立创EDA Pro 交接规范

供实现 Agent 编写 `skills/hw-ds/SKILL.md` 时严格落地以下 6 段协议：

1. **铁律一：原厂 Datasheet 唯一真值原则（防权威倒挂）**
   - `datasheets_manifest.json` 或 BOM 中的 `role` / `model` 仅作器件定位与选型参考，**绝不可盲信**；
   - 若发现 BOM/manifest 描述与原厂 Datasheet 实质矛盾（如 `MK1-MK2` manifest 误写“顶进音”而手册为 `Bottom-Port`），必须以原厂 Datasheet 为准，并强制写入 `source_conflicts`（`conflict_type="bom_vs_datasheet"`）。
2. **铁律二：主上下文零污染原则**
   - 当待处理器件 `≥ 2` 个或单份 PDF `> 12` 页，且当前宿主支持子 Agent 时，**主 Agent 严禁在主上下文中阅读任何 PDF 正文或页面 PNG**。
   - 主 Agent 只执行 `hw-ds batch-plan`、阅读轻量的 `batch_plan.json`（确认缺失手册清单）、按组并发派发子 Agent，最后执行 `hw-ds build-project-index`。
3. **子 Agent 能力与隔离约束**
   - 必须派生具备**多模态视觉读图 + 文件读写 + Shell 执行权限**的子 Agent；每个子 Agent 独占各自器件的输出子目录，完成后**仅允许回传 5–10 行极简文本回执**。
4. **子 Agent 内部 6 步闭环（放入 `references/subagent-prompt.md`）**
   1. 对本组每颗器件运行 `hw-ds inspect <input> -o <part_dir>`（透传 `--lcsc-id`、`--designator`、`--variant`、`--role-hint`）；
   2. 阅读 `_work/inspect.json`：
      - 若 `<= 12` 页：用 `read_file` 逐页查看已自动渲染的全部 PNG（同步对照 `_work/pages_text/` 与 `_work/pages_tables/`）；
      - 若 `> 12` 页：先看书签/TOC 页与全部 `is_vector_cad_like == true` 页，精准圈定**全部硬件页**（主动跳过纯软件寄存器位域和编带卷盘页），调用 `hw-ds render-pages --pages "..." --dpi 200 --grid` 后精读；
      - **超大手册防爆策略**：若单颗器件圈定的有效硬件页 `> 20` 页（如 100+ 页复杂 MCU），必须按 **“① 引脚与电源 / ② 电性与接口 / ③ 封装与 PCB”** 分 2–3 批依次渲染阅读并分段写 JSON，严禁一次性在上下文堆入 30+ 张图；
      - **高密细图精读策略**：若 200 DPI 下 4–5pt 公差小数点或高密 QFP/BGA 引脚表模糊，立即对目标页调用 `render-pages --dpi 300`（或局部裁剪 `crop-figure --dpi 300`）二次精读确认。
   3. 调用 `hw-ds crop-figure` 将关键图纸（引脚图、典型应用电路、封装外形、推荐焊盘/钢网、PCB Layout 示例）归档至 `figures/`，竖排图必须 `--rotate` 旋正，并立即 `read_file` 复查裁剪成品确保未切字；
   4. 执行**四项强制交叉核验**：① 引脚表 vs 引脚图/典型应用图（抓隐藏 `EP`/`PGND`、表图冲突、ERC 未连接动作）；② 机械尺寸表 vs 机械图（确认 **Top View / Bottom View**、Pin 1 方向、**区分器件本体孔 vs PCB 实际开孔**）；③ 数量级、负号、公式符号（`π`/`λ`/`µ`/`Ω`/`°C`）复核；④ BOM `role_hint` 与原厂手册一致性复核 + 嘉立创 DFM 红线（盘中孔、钻孔径、钢网厚度、禁洗板）核查；
   5. 按 `hw-ds schemas all` 写入 4 份 JSON（源手册缺失项明确写入 `missing_source_data`，物理去脚写入 `omitted_pins`，严禁脑补编造）；
   6. 运行 `hw-ds render <part_dir>`：若退出码为 `2`，逐条修复全部 Error 并重跑直至退出码 `0`（`audit_trail` 固化且 `_work/` 自动清理完成）。
5. **无子 Agent 宿主降级策略**
   - 若宿主不支持派生子 Agent：单次会话最多提取 1–2 颗器件，每完成 1 颗立即 `hw-ds render` 落盘，随后提示用户执行 `/compact` 或开新会话再继续（利用 `batch-plan` 断点续跑）。
6. **下游立创EDA Pro Skill 消费与核对协议（渐进式披露）**
   - **Step 1（整板启动）**：先读 `<out_dir>/bom_hardware_summary.md` 与 `project_index.json`，第一时间处理 `missing_datasheets`、电源/I2C 总线冲突与 `bom_vs_datasheet` 告警；
   - **Step 2（按位号/立创编号检索）**：用 `by_designator["Q4"]` 或 `by_lcsc_id["C5122001"]` 定位单器件目录；
   - **Step 3（立创系统库差分复核）**：在立创EDA Pro 按 `Cxxxxxx` 放置系统库器件后，对照 `pins.csv` 核对引脚号/热焊盘/未连接 `X` 标记，对照 `pcb_guide.md` 的 `lceda_footprint_verify_points` 与 `figures/` 核对封装焊盘数、Top/Bottom 视角、Pin 1 方向，并手动补全系统库常缺失的声孔、NPTH 定位孔、热过孔与天线净空区；
   - **Step 4（原理图连线与 Layout/DFM）**：画原理图/做 ERC 只读 `schematic_guide.md` + 对应图；画 PCB/做 DRC/嘉立创投板前核查只读 `pcb_guide.md` + `jlc_dfm_alerts`。

---

## 7. 实施路线与 17 器件黄金验收基准

### 7.1 分阶段实现顺序（供开发 Agent 依次推进）

1. **Phase 1 — 核心 Python CLI 骨架与单元单测**：实现 `pua_normalize.py`（字体感知映射）、`inspector.py`（解密、损坏修复、双类高矢量检测、分栏文本与 `find_tables()`、`rendered_pages.json`、Image/XLSX/CSV/JSON 适配）、`pdf_renderer.py`（基于 `page.rect` 的 `--grid` / `0–1000` 裁剪、防 OOM 限幅、旋转校正、图片源统一裁剪、SHA-256 防重），配套 `pytest` 全通过（含 `/Rotate=90 + 非零 CropBox` 与 `\uf06c` 字体分流单测）。
2. **Phase 2 — Schema v2、可机检校验闸门与确定性渲染**：实现 `schemas.py`（含立创EDA Pro 与 JLC DFM 字段）、`validator.py`（全部 `E01–E10` Error 与 `W01–W08` Warning，含 `rendered_pages.json` 子集校验与 `has_exposed_pad` 一致性）、`renderer.py`（动态章节编号、红线置顶、图链自动注入、`audit_trail` 固化与 `_work/` 清理），配套 `pytest` 覆盖每条规则边界。
3. **Phase 3 — 立创批量编排、双倒排总索引与 Skill 文档**：实现 `batch_planner.py`（相对 `filename` 解析、`missing_datasheets` 全量透传、通用复杂度分组、含 `schema_version` 断点续跑）、`project_index.py`（`by_designator` / `by_lcsc_id` + 4 张板级总表）、`cli.py`，撰写 `skills/hw-ds/SKILL.md` 及 `references/`。
4. **Phase 4 — 端到端真实立创数据手册验收**：使用用户提供的 `<datasheet-input-dir>` 和 `<extracted-output-dir>` 运行“主 Agent → 并行子 Agent → `hw-ds render` → `build-project-index`”全流程，逐项通过对应测试清单。

### 7.2 17+2 器件黄金回归验收断言表（硬通过标准）

新系统在本次指定的 `<datasheet-input-dir>` 跑完后，必须满足本次测试清单中的全局硬指标与逐器件断言：

* **全局硬指标**：
  1. 本次输入目录中的有效器件资料全部达到测试要求的 `status == "verified"`，且每份 `manifest.json` 含完整 `audit_trail`、无残留 `_work/` 目录；
  2. 输入清单中缺失的手册全部进入 `missing_datasheets`，绝不静默丢失；
  3. 忽略清单中的失效历史绝对路径，按输入目录中的相对文件名解析；
  4. `project_index.json` 的 `by_designator` 拆出全部独立位号（`Q3`/`Q4`/`Q5`、`D3`/`D4`/`D5`、`MK1`/`MK2`、`Q1`/`Q2` 等均可单点命中），`by_lcsc_id` 全部 `Cxxxxxx` 可单点命中；`bom_hardware_summary.md` 完整输出 4 张板级总表；
  5. **总交付磁盘体积 ≤ 15 MB**（旧版 72.68 MB）、**0 个 PUA/非法字符**。

| 器件 | 必须通过的黄金验收断言 |
|---|---|
| **`U1_CH340K`** | 5V 轨 `voltage_min=4.0V`, `voltage_max=5.3V`, `max_current` 含 `20mA (typ 7mA)`；Abs Max 含 `VCC -0.5~6.0V`、`TA -20~+70°C`；`pcb_spec.dimensions` 中 `150 mil`/`39 mil` 位于 `alt_unit_note` 而非 `tolerance`，且 `missing_source_data` 声明缺完整 ESSOP-10 外形与焊盘图 |
| **`U2_TP4056`** | Pin 6 = `STDBY#`（`Open-Drain`）、Pin 7 = `CHRG#`（`Open-Drain`）名称与驱动类型完整；`design_formulas` 含 `R_PROG = 1200 / I_BAT` 与稳定条件；`schematic_rules` 含 p.11 `VCC` 旁路 MLCC 串 `1.5Ω` 防热插拔过压警告；`figures/` 含 ESOP-8 引脚图与 p.13 封装尺寸图 |
| **`U3_TPS63020`** | `design_formulas` 含 Eq.4 `R1 = R2 * (Vout / Vfb - 1)`（`Vfb=0.5V`, `R2 ≤ 500kΩ`, 推荐 `200kΩ`）及含 `π` 的 `f_RHPZ`；`VINA` 标明内部电阻接 `VIN` 仅外接 `0.1μF` 电容；`pcb_spec` 完整收录 **p.26–28 VSON-14 外形（4.0×3.0mm）、热焊盘+8 侧翼、`15×Ø0.20mm` 过孔阵列、81% 钢网**及 p.19 `Figure 23` Layout 图；**`jlc_dfm_alerts` 标出 `Ø0.20mm` 盘中孔在嘉立创 2/4 层板的钻孔与树脂塞孔工艺提醒** |
| **`U4_ESP32-S3-WROOM-1-N16R8`** | `selected_variant` 锁定 `ESP32-S3-WROOM-1-N16R8`；41 脚（含 Pin 41 `EPAD`, `has_exposed_pad=true`）；明示 **`IO35/IO36/IO37` 被内部 Octal PSRAM 占用不可复用**；收录 **表 6 启动模式（GPIO0/46）、表 9 Abs Max、表 12 355mA TX 峰值、EN `10kΩ+1μF`、`8.1` MSL 3**；`figures/` 含 p.28 外围原理图、p.29 尺寸图、**正确标注的 p.30 `WROOM-1` 封装图**（绝不与 `WROOM-1U` 混淆）；`lceda_footprint_verify_points` 标出板边天线全层净空 Keepout |
| **`U5_QMI8658C`** | 14 脚完整；收录 **Table 5 Abs Max（3.6V / 10,000g / ESD ±2000V）**、**`3.3.2` 上电斜率 `> 95 V/s`**、**`3.3.3` 双电源 `VDDIO` 先于 `VDD` 上电**、I2C 地址 `SA0=1→0x6A / SA0=0→0x6B`、`RESV` 不可接地、`RESV-NC` 悬空（标注 `unconnected_action`）；`pcb_guide.md` 含 LGA-14 `2.5×3.0×0.86mm`、视角标注与 MSL 3；整包文本 `< 15 KB`（零 77 KB 寄存器垃圾） |
| **`U7_ES8311`** | 21 脚（含 Pin 21 `PGND`, `has_exposed_pad=true`）；p.8–9 推荐工作条件/ADC/DAC/DC 表无错位；`figures/` 含 p.4 典型应用图与**已旋正的** p.11 QFN-20 3×3mm 封装图；`missing_source_data` 声明无 Land Pattern |
| **`U8_NS4150B`** | 完整 8 脚（`1 CTRL`..`8 VoP`）；`design_formulas` 含 **`Avd = 240 kΩ / Rin`** 与 `fc = 1/(2π·Rin·Cin)`；`source_conflicts` 记录 2.2–5.0V vs 3.0–5.0V 差异；`figures/` 含典型应用与 MSOP-8 封装图 |
| **`U9_ES7210`** | 33 脚（含 Pin 33 `PGND`, `has_exposed_pad=true`）；接口含 **I2C 地址 `0x40/0x41/0x42/0x43`**；**`source_conflicts` 显式捕获源 PDF p.2 表格 vs 引脚图/原理图的 Pin 3/4 (`CDATA`/`CCLK`) 颠倒冲突**；`pcb_guide.md` 存在且含**旋正的** QFN-32 4×4mm 封装图 |
| **`D1_USBLC6-2SC6`** | 6 脚完整（`1,6=I/O1; 2=GND; 3,4=I/O2; 5=VBUS`）+ p.1 内部二极管/TVS 拓扑图归档；SOT-23-6 12 项机械尺寸与丝印 `UL26` 完整 |
| **`D2_SS34`** | 明确封装 `DO-214AC (SMA)`、色带为阴极；电性表含 `V_RRM=40V, I(AV)=3.0A, I_FSM=80A, V_F≤0.55V, I_R=0.5mA/5mA, C_J=250pF`，热参数含 `R_θJA=70°C/W`；`pcb_spec` 含 p.3 推荐焊盘（`1.68×1.52mm`, 中心距 `3.93mm`）及焊盘图；`lceda_footprint_verify_points` 提示核对立创库 `1/2` 脚阴极映射 |
| **`D3-D5_1N5819WS`** | SOD-323 电性与 11 项外形尺寸完整；**补齐 p.3 推荐焊盘 `0.7×0.7 mm @ 2.15 mm`** 及完整外形视图；`by_designator` 拆出 `D3`/`D4`/`D5` |
| **`MK1-MK2_SPU0410LR5H-QB`** | 完整 **6 脚**（含 Pin 5/6 接地/声孔密封环）；**强制在 `source_conflicts` 捕获 `bom_vs_datasheet` 冲突（manifest 误标“顶进音” vs 原厂手册 `Bottom-Port` 底进音）**；在 `pcb_cutouts_and_holes` 中**明确区分器件本体声孔 `AP Ø0.25±0.08mm` 与 PCB 推荐实际声孔/密封环尺寸**；归档 p.4 接口电路、p.6 焊盘与钢网图；`jlc_dfm_alerts` 标出禁洗板/禁超声波清洗与嘉立创 NPTH 最小钻孔提示 |
| **`Q1-Q2_S8050`** | 明确 `NPN` 与 **`1=B, 2=E, 3=C`**、丝印 `J3Y`、`V(BR)CEO ≥ 25V`（非 `"025"`）、`hFE` 分档；**补齐 SOT-23 推荐焊盘 `0.6×0.8mm @ 1.9 / 2.02mm`** |
| **`Q3-Q5_AO3401A`** | 全 6 页覆盖（**含 p.6 SOT-23 13 项机械尺寸**）；`RDS(on) 48/56/72mΩ` 正确位于 `typ_val`（非 `min_val`）；`tf` 与 `VSD` 符号正确；保留全部 P-MOS 负号；`by_designator` 拆出 `Q3`/`Q4`/`Q5` |
| **`Q6_AO3400A`** | 自动修复尾部脏数据零崩溃（`audit_trail.repaired == true`）；完整提取 SOT-23 `1=G/2=S/3=D`、`V_DS=30V`、`I_D=5.7A`、`V_GS(th)=0.65/1.05/1.45V`、`R_DS(on)` 各档、`missing_source_data` 声明源手册缺 SOT-23 尺寸表 |
| **`SW4_SIQ-02FVS3`** | 完整收录 p.3 引脚 `A/S/C/B`、内部电路、正交波形、`0.5mA/5V DC` 额定值、**拨轮 `ø14.5±0.1mm`、PCB 焊盘、`2-ø1.6(+0.05/0)` 定位孔（写入 `pcb_cutouts_and_holes`）、`t=150µm` 钢网**；零 p.4 编带噪声；**`jlc_dfm_alerts` 标出 `150µm` 钢网与整板标准 `120µm` 钢网的厚度冲突及板边伸出量提醒** |
| **`Y1_AZ27170001`** | 完整收录 p.4 **`CL=10pF`、`±30ppm`/`±50ppm`、`ESR≤60Ω`、`DL=100μW`**、p.5 引脚 **`1,3=XTAL; 2,4=GND`**、2520 外形与 **推荐焊盘 `1.00×0.90mm`（内距 `0.85/0.65mm`）**及丝印 `T271 / ■□□□□` |
