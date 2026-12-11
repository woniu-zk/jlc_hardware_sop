# 器件资料获取契约（Phase 0 · `hw-intake`）

本文是「查找顺序 + 落盘约定」的可执行形式。散文只描述取舍，顺序、命名、校验和记账由 `packages/hw-intake` 强制执行。

## 1. 定位与边界

| 层 | 负责 | 不负责 |
| --- | --- | --- |
| `hw-intake` | 候选发现、下载、身份核验、原子落盘、来源记账、负证据 | 选型、换料、规格判断 |
| `hw-design-intake`（Skill） | 需求、架构草案、初选 BOM、待决项 | 手工重复查找顺序 |
| `hw-ds` | 提取与校验（保持离线、可单测，不联网） | 获取资料 |
| `hw-arch-planner` | 规格冻结与 G1 | 获取资料 |

判定原则没有变：清单只是定位提示，**规格以适用的原厂手册为准**。`hw-intake` 只证明「这份 PDF 是这颗粒号、这个封装、这个版本」，不证明任何电气参数。

## 2. 命令与退出码

```powershell
# 仓库根目录
uv run --project packages/hw-intake hw-intake doctor
uv run --project packages/hw-intake hw-intake import-bom <src_dir> --bom <design_dir>/design_intake.bom.json
uv run --project packages/hw-intake hw-intake fetch <src_dir> [--designator U9] [--accept exact]
uv run --project packages/hw-intake hw-intake add <src_dir> --designator U9 --model ES7210 --url <url>
uv run --project packages/hw-intake hw-intake add <src_dir> --designator U9 --model ES7210 --file <pdf>
uv run --project packages/hw-intake hw-intake adopt <src_dir>
uv run --project packages/hw-intake hw-intake schema manifest
```

| 退出码 | 含义 |
| --- | --- |
| `0` | 全部 `resolved` / `cached` / `planned`，或 `import-bom` 正常写盘 |
| `1` | 环境、IO 或参数错误（未写坏清单） |
| `2` | BOM 或清单无法解析（契约错误） |
| `3` | 仍有 `needs_human` / `conflict`，或 `import-bom` 发现 BOM 中已消失的旧条目，报告已写出 |

`--dry-run` 只产出与真实运行同构的报告，不下载、不写盘。`--offline` 只用本地已有文件（`lcsc`/`vendor`/`search` 记为 unavailable）。

## 3. 查找顺序（代码内唯一顺序源：`providers.LOOKUP_ORDER`）

0. **已满足预检**：`<src_dir>/<filename>` 存在且记录 sha256 一致 → `cached`，不联网。
1. **`lcsc`（立创商城，免凭据）**：用 C 号读取公开商品页 `https://www.lcsc.com/product-detail/<C号>.html`，从页面内嵌的 Next.js 数据中取 `pdfUrl`（`datasheet.lcsc.com` 直链）以及 `productCode` / `productModel` / `brandNameEn` / `encapStandard` / `stockNumber` 作为目录证据；页面没有 `pdfUrl` 时退回解析页面链接。商品页报告的 `productCode` 与请求不一致会直接报错，避免拿错料。只有型号没有 C 号时该 provider 返回 `miss`：先由 §3.1 的可选前置尝试从系统库补 C 号，仍没有则改用 `add --url`（v1 不做免凭据关键词检索）。实测 `C2913202` → `ESP32-S3-WROOM-1-N16R8`，PDF 为 Espressif 原版规格书（37 页，版本 1.3）。
2. **`repo`（目标仓库）**：在 `<src_dir>` 与 `--extra-dir` 中按料号找已有文件；命中且直接位于 `<src_dir>` 时**原地采纳**，不改名、不复制。
3. **`vendor`（互联网）**：厂商直链规则表（默认 TI / ST，`--rules` 可扩展），不猜任意链接。
4. **`search`（web 检索）**：v1 标记 `deferred`。需要检索时由 agent 自行搜索，再用 `add --url` 走同一套校验与落盘。
5. **用户补充**：`add --file` / `adopt`。

### 3.1 C 号解析（可选前置，不改变上述顺序）

`lceda` 是 **Resolver 之前的元数据前置**，不是 datasheet provider，因此不出现在 `LOOKUP_ORDER` 里：

- **触发**：条目缺 `lcsc_id`、有 `model`，且尚未 `ok: true`（`--refresh` 时包括已解析条目）；`--offline` 或 `--no-lceda` 时不触发。没有候选条目时连 CLI 都不探测。
- **数据来源**：`lceda-pro invoke` 调用编辑器系统库 API `eda.lib_Device.search(<model>)`，C 号读自 `otherProperty['Supplier Part']`（顶层 `supplierId` 已废弃）。
- **接受规则**：`Manufacturer Part` 必须与型号精确相等（大小写不敏感）；C 号必须形如 `C` + 3–8 位数字；社区伪编号（`C99xxxxxxx`，10 位）一律拒绝；多个不同 C 号记为 `ambiguous`，不猜。
- **依赖**：`lceda-pro` 已安装、编辑器在运行（`doctor.connected: true`）、至少一个 alive 会话、运行模式不是全离线（`HALF_OFFLINE` 可用）。任一不满足即 `unavailable` 并跳过，`fetch` 走原有的 `lcsc` miss → `needs_human`。
- **只读**：只做检索，不打开或修改文档、不创建会话。系统库里的 C 号仍要经 `lcsc` 商品页 `productCode` 校验，资料本身仍以厂商手册为准。
- **落盘**：结果写入条目 `lcsc_id`（用于文件名）与 `lcsc_id_source`（见 §4）；本次运行汇总写进 `acquisition_report.json` 的 `lcsc_id_resolution`，`doctor` 的 `lcsc_id_source` 段报告可用性。
- **失败处理**：`provider_unavailable` / `not_found` / `ambiguous` / `error` 只影响是否补 C 号，不写坏清单；真值仍由后续下载与身份核验决定。

## 4. `datasheets_manifest.json` v2

JSON Schema：`packages/hw-intake/schema/datasheets_manifest.v2.schema.json`。

```json
{
  "schema_version": "2",
  "items": [
    {
      "designator": "U9",
      "model": "ES7210",
      "manufacturer": "Everest Semiconductor",
      "lcsc_id": "C365743",
      "lcsc_id_source": {
        "provider": "lceda",
        "status": "resolved",
        "lcsc_id": "C365743",
        "model": "ES7210",
        "manufacturer_part": "ES7210",
        "supplier_footprint": "QFN-32-EP(4x4)",
        "jlcpcb_part_class": "Extended Part",
        "library": "system",
        "retrieved_at": "2026-12-10T10:00:00Z",
        "detail": "resolved: exact Manufacturer Part match in the LCEDA Pro system library",
        "candidates": []
      },
      "role": "audio codec",
      "package": "QFN-32",
      "category": "ic",
      "filename": "U9_ES7210_C365743.pdf",
      "ok": true,
      "error": "",
      "source": {
        "provider": "lcsc",
        "url": "https://…pdf",
        "retrieved_at": "2026-12-10T10:00:00Z",
        "sha256": "…",
        "size_bytes": 1234567,
        "content_type": "application/pdf",
        "doc_rev": "Rev 1.2",
        "page_count": 47,
        "is_manufacturer_host": false
      },
      "identity": {"match": "exact", "mpn": "ES7210", "package": "QFN-32", "doc_rev": "Rev 1.2", "evidence": ["mpn: ES7210"]},
      "attempts": [{"provider": "lcsc", "status": "available", "detail": "…"}]
    }
  ]
}
```

- 向后兼容：仍可读裸数组和 `datasheets|items|parts|entries` 包装；写入统一升级为 v2。`hw-ds batch-plan` 只读固定键，新增字段被忽略。
- 新增 `package` 作为身份核验的比对靶。
- 新增可选 `lcsc_id_source`：记录 C 号从哪里来（`provider`/`status`/`lcsc_id`/`manufacturer_part`/`supplier_footprint`/`jlcpcb_part_class`/`retrieved_at`），`not_found` 与 `ambiguous` 时也写入并保留候选，`lcsc_id` 留空。`hw-ds batch-plan` 不读该字段。
- 未知字段与手写备注在往返中保留；条目按 `(designator, model)` 更新。
- 写入为 UTF-8 无 BOM + LF，先写临时文件再原子替换。

### 4.1 从 BOM 生成清单（`import-bom`）

`design_intake.md` 保持散文；机器输入是 BOM v1，JSON Schema 为 `packages/hw-intake/schema/bom.v1.schema.json`，可用 `hw-intake schema bom` 打印。字段：

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `designators` | 是 | 位号数组，如 `["U5"]`；元素可写 `"D3-D5"`，工具展开为显式 token |
| `model` | 是 | 制造商完整订购型号（含后缀），禁止换行与路径分隔符 |
| `manufacturer` | 否 | 制造商 |
| `lcsc_id` | 否 | 立创 C 号，形如 `C365743`；社区伪编号 `C99xxxxxxx` 被拒绝 |
| `package` | 否 | 封装，作为身份核验的比对靶 |
| `role` / `category` | 否 | 用途与类别；同型号组内去重后以 `; ` 连接 |
| `assembly` | 否 | `jlc_smt`（默认）/`lcsc_purchase`/`self_supplied`/`dnp`；与 Phase 1 的 `Assembly` 一致 |
| `needs_datasheet` | 否 | 默认 `true`；通用无源件等不需要手册时显式写 `false` |
| `notes` | 否 | 给人看的备注，不进入清单 |

CSV 版本使用相同列名（`designators` 单元格用逗号/分号分隔），未知列报错。规则：

- `import-bom` 只写定位字段；新条目与换料条目一律 `ok:false` + `error:"pending acquisition"`，`filename`/`source`/`identity`/`attempts` 仍只由 `fetch` 写。
- 按 `model` 对账：同型号保留已核验字段，只更新位号组与非空元数据；型号变化视为换料，旧条目的手册移到 `_superseded/` 后重建条目。
- 位号在清单里写成显式逗号列表（`D3,D4,D5`），因为 `fetch --designator` 只按 token 匹配范围两端。
- 位号从 BOM 消失的条目默认保留并告警（退出码 3）；`--prune` 才删除并归档。无位号的历史条目不参与 prune。
- `dnp` 与 `needs_datasheet:false` 的行不进入清单，只在运行摘要里计数。
- `--dry-run` 只输出对账计划，不写清单、不移动文件；写盘前先归档，归档失败则清单保持不变，重跑幂等。
- `import-bom` 不写 `acquisition_report.json`，避免覆盖 `fetch` 的获取证据；对账摘要只打印到 stdout。

## 5. 目录、命名与隔离

- **目录**：`<src_dir>`，默认即设计目录的 `datasheet/`；已存在 `datasheets/` 时沿用。必须显式传入，不猜。
- **命名**：`<首位号>_<完整料号>_<C号>.pdf`，缺项省略，非法字符转 `_`，冲突加 `_2`。
- **报告**：`<src_dir>/.intake/acquisition_report.json`。隐藏子目录不会被 `batch-plan` 扫描，因此 `.json` 报告不会被当成一颗器件。
- **隔离**：`_rejected/`（默认不落盘，仅记录）与 `_superseded/`（`--force` 覆盖前归档旧文件）。
- **写前日志顺序**：先把条目标为 `ok:false` + `pending`，再落文件，最后写 `ok:true` + `source`。中途崩溃时下一次 `batch-plan` 看到的是「文件缺失」，而不是一份无名 PDF 被当成新器件。

## 6. 身份核验与接受策略

探针只读前 3 页文本：页数、是否加密、是否无文本（扫描件）、料号整词匹配、封装族、文档版本。

| 等级 | 判据 | 默认 |
| --- | --- | --- |
| `exact` | 料号整词命中，且封装（若清单给出）一致 | 自动接受 |
| `partial` | 仅前缀/子串命中，或封装不一致 | 需 `--accept partial` 明确接受 |
| `mismatch` | 文本中找不到请求的料号 | 永不自动接受 |
| `unknown` | 无文本（扫描件）、加密锁定或未提供料号 | 需 `--accept unknown` |

`--accept` 支持逗号组合，例如 `--accept exact,partial`。被拒绝的下载不会留在 `<src_dir>`。

## 7. 失败码

`provider_unavailable` `not_found` `http_401/403/404/429/5xx` `timeout` `not_pdf` `too_large` `encrypted` `identity_mismatch` `identity_unknown` `conflict_existing_file` `write_failed` `needs_manual_url`

失败的 `error` 会写入清单条目，并被 `hw-ds batch-plan` 透传到 `missing_datasheets[].error`，最终出现在 `bom_hardware_summary.md` 的缺失手册表里——负证据不需要人工转抄。

## 8. 网络与版权边界

- 只从制造商官网、授权分销商和立创商城取文件；记录完整跳转链与最终 URL，`is_manufacturer_host` 如实标记（未知为 `null`，不猜）。
- 只把文件保存到本地设计目录，不再分发；不绕过登录、验证码或反爬，遇到即 `needs_human`。
- 默认超时 20 s、单文件上限 50 MB、同域请求间隔 ≥ 0.5 s、重定向 ≤ 5 跳、只接受 http(s) 与 `%PDF-` 魔数。
- 实测 `C2913202`：`pdfUrl` 位于 `datasheet.lcsc.com`，`is_manufacturer_host=false`（Espressif 的厂商域名是 `espressif.com`），按规则只告警、不阻断。

## 9. 已知限制

1. 免凭据路径依赖国际站商品页结构：国内专属料可能没有国际站页面（HTTP 404），此时用 `add --url` 提供链接；页面改版导致 `pdfUrl` 提取失效时，按 `doctor` 输出与失败码定位。
2. 不实现 headless 浏览器，JS 渲染或登录墙后的页面必须人工提供 URL/文件。
3. `adopt` 依赖文件名可解析出料号；无法解析时记 `identity_unknown`，应改用 `add --file --model`。
4. 扫描件无法做文本身份核验，只能显式 `--accept unknown` 后交由 `hw-ds` 视觉流程。
5. 只有型号、没有 C 号时，先尝试 §3.1 的系统库解析（需编辑器在线）；解析失败或候选被拒时仍不做免凭据关键词检索，由 agent 检索后 `add --url`。
6. `import-bom` 只认 BOM v1 JSON 与规范 CSV；不解析 `design_intake.md`，不支持 XLSX，也没有立创 EDA / 嘉立创导出格式的适配器（列名不同时先转换成规范 BOM）。
7. 程序不判断料号、封装、C 号是否选对；同型号/同 C 号冲突会以退出码 2 拦下，但语义是否正确仍以选型和后续身份核验为准。通用无源件没有可整词匹配的 MPN，身份探针给不出 `exact`，应在 BOM 中显式 `needs_datasheet: false` 或接受 `needs_human`。
