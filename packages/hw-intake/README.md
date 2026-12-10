# hw-intake

Phase 0 的资料获取 CLI：把「查找顺序 + 落盘约定」变成可执行能力。

```powershell
uv run --project packages/hw-intake hw-intake doctor
uv run --project packages/hw-intake hw-intake fetch  <src_dir> --accept exact
uv run --project packages/hw-intake hw-intake add    <src_dir> --designator U9 --model ES7210 --package QFN-32 --url <url>
uv run --project packages/hw-intake hw-intake add    <src_dir> --designator U9 --model ES7210 --file <pdf>
uv run --project packages/hw-intake hw-intake adopt  <src_dir>
uv run --project packages/hw-intake hw-intake schema manifest
uv run --project packages/hw-intake --extra dev pytest packages/hw-intake
```

契约（provider 顺序、manifest v2、命名、失败码、网络与版权边界）见
[`docs/design-intake/datasheet-acquisition.md`](../../docs/design-intake/datasheet-acquisition.md)；
JSON Schema 在 [`schema/`](schema/)。

## 边界

- 只做获取与核验：候选发现、下载、料号/封装/版本比对、原子落盘、来源记账。选型与换料仍归 `hw-design-intake`。
- `hw-ds` 不联网；本包只写 `<src_dir>/<filename>`、`datasheets_manifest.json`、`.intake/acquisition_report.json`、`_superseded/`。
- 身份不符的下载不会落进 `<src_dir>`；失败原因以 `code: detail` 写入清单，自动进入 `hw-ds` 的 `missing_datasheets` 与板级摘要。

## 布局

```text
src/hw_intake/
  cli.py         # doctor / fetch / add / adopt / schema
  executor.py    # 单条目状态机：discovery -> download -> probe -> decide -> persist
  manifest.py    # v2 读写，按 (designator, model) 更新并保留未知字段
  identity.py    # 前 3 页文本探针：料号 / 封装 / 版本 / 加密 / 扫描件
  naming.py      # <位号>_<料号>_<C号>.pdf
  transport.py   # 手动重定向、大小上限、%PDF- 魔数、重试与节流（opener 可注入）
  providers/     # lcsc（免凭据商品页）/ repo / vendor / search（顺序唯一来源）
  vendors.py     # 厂商域名与直链规则表（--rules 可扩展）
  storage.py     # sha256、原子替换、归档
```
