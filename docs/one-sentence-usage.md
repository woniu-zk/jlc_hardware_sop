# 一句话使用 lceda-design（项目级安装）

本文是“安装一次、之后一句话启动”的使用契约。安装脚本会把工具仓库的绝对路径
写进项目配置，技能启动时只读配置，不依赖当前目录，也不要求把整个工具仓库复制进项目。

## 0. 通过 GitHub 获取并安装

为其他用户配置本项目时，可让 agent 从 GitHub 获取仓库并运行安装脚本。可以直接向 agent 提出以下要求：

> 请从 `https://github.com/woniu-zk/jlc_hardware_sop.git` 获取 `docs/one-sentence-usage.md`，在本机尚未克隆仓库时先克隆，然后按下方 PowerShell 说明运行安装脚本。将实际硬件项目目录传给 `-Project`，并报告执行的命令和安装结果。

在 Windows PowerShell 中（需先安装 Git），将 `$toolRoot` 设置为适合本机的存放路径：

```powershell
$toolRoot = Join-Path $HOME 'tools\jlc_hardware_sop'
git clone https://github.com/woniu-zk/jlc_hardware_sop.git $toolRoot
& (Join-Path $toolRoot 'scripts\install.ps1') -Project 'E:\fw\my-board' -Reviewer 'Your Name'
```

如果 `$toolRoot` 已存在，使用 `git -C $toolRoot pull` 更新，不必重复克隆。请将示例项目路径和审核人替换为用户实际值。需要为当前用户全局安装时，可酌情将 `-Project` 改为 `-Global`。
## 1. 一次性安装

在工具仓库根目录执行：

```powershell
# 安装到指定项目（推荐）
& .\scripts\install.ps1 -Project E:\fw\my-board -Reviewer "张三"

# 或安装到当前用户，所有项目共用
& .\scripts\install.ps1 -Global -Reviewer "张三"
```

安装脚本会：

1. 校验工具仓库、模板和三个 Python 包是否完整；
2. 在目标项目写 `.lceda-design.json`（全局安装写 `$HOME\.dsh\lceda-design.json`）；
3. 在 `<项目>/.agents/skills/lceda-design/SKILL.md` 生成项目级技能（全局安装写 `$HOME\.dsh\skills\lceda-design\SKILL.md`）；
4. 默认跑一次 `hw-intake doctor`，打印 `lcsc` / `lceda` / 写权限状态。

可选项：`-DesignRoot hardware`（设计目录父级）、`-Force`（覆盖已有安装）、`-SkipDoctor`（跳过预检）。

> 不要把工具仓库本身当作安装目标；在工具仓库里直接使用仓库内的
> `.agents/skills/lceda-design` 即可。
>
> 工具仓库建议放在目标项目内（如 `<项目>\tools\jlc_hardware_sop`）；放在项目外时，
> agent 的 workspace-write 沙箱可能无法写它的 `.venv`、`__pycache__`，需要更宽权限。

## 2. 配置字段

`.lceda-design.json`：

| 字段 | 说明 |
| --- | --- |
| `version` | 配置版本，当前为 `1` |
| `tool_root` | 工具仓库绝对路径 |
| `hw` | 统一命令入口 `bin/hw.ps1` 的绝对路径 |
| `design_root` | 设计目录父级，默认 `hardware` |
| `defaults.scope` | `phase0-1`（默认）或包含 `draw` |
| `defaults.stop_at` | `g1`（默认） |
| `defaults.network` | 是否允许联网获取手册 |
| `defaults.ask_policy` | `batch`（默认）：待确认项攒到 G1 |
| `defaults.reviewer` | G1 默认批准人；为空时在 G1 前问一次 |
| `installed_at` / `installed_by` | 安装时间与安装命令，便于重装 |

## 3. 一句话提示词

安装完成后，在目标项目里说：

> **使用 lceda-design，从零做一块 ESP32-S3 最小系统板，做到 G1 待批准。**

技能会按启动协议：

1. 读配置，定位 `hw` 与 `design_root`；
2. 建 `<项目>/hardware/<board-slug>/`，从 `requirements.md` 读取需求；
3. 依次执行 Phase 0（BOM → `import-bom` → `fetch` → 提取）与 Phase 1（网表、PCB 约束、两份审计）；
4. 写 `human_review.md` 并交付可直接打开的 `g1_review.html`。页面包含本轮审核内容和已验证的架构图，随后等待用户回复。

如果需求还没落成文件，技能会先生成 `requirements.md` 模板，把你的描述和可逆假设写进去，
再继续推进；只有阻塞选型的决策会合并到 G1 一次问，不会反复打断。

## 4. 目录布局

```text
<项目>/
├─ .lceda-design.json                  # 安装生成
├─ .agents/skills/lceda-design/SKILL.md # 安装生成（项目级）
└─ hardware/<board-slug>/
   ├─ requirements.md
   ├─ design_intake.md
   ├─ design_intake.bom.json
   ├─ datasheet/                       # hw-intake 落盘（可 gitignore）
   ├─ extracted/                       # hw-ds 提取
   ├─ netlist_spec.json
   ├─ pcb_constraints.json
   ├─ spec_lint_report.json
   ├─ bom_audit_report.json
   ├─ human_review.md
   └─ g1_review.html
```

## 5. 执行链与命令

所有命令都通过 `hw` 入口执行（脚本内部会切到工具仓库根，因此不依赖当前目录）：

```powershell
& "<hw>" doctor
& "<hw>" intake import-bom <src_dir> --bom <design_dir>/design_intake.bom.json
& "<hw>" intake fetch <src_dir> --accept exact
& "<hw>" ds batch-plan <src_dir> -o <extracted>
& "<hw>" lint check --project <design_dir> --extracted <extracted>
& "<hw>" bom audit --project <design_dir> --extracted <extracted>
& "<hw>" review-html --project <design_dir>
```

## 6. 停止点与失败码

| 情况 | 行为 |
| --- | --- |
| Phase 0 完成、Phase 1 待评审 | 打开 `g1_review.html` 阅读审核内容与架构图。待补齐时按题号回复，待批准时回复“继续 + 评审编号” |
| `hw-intake` 退出 3（`needs_human` / `conflict`） | 按报告 `attempts` 列出缺哪颗、缺什么，等 URL/文件 |
| 没有 `lceda-pro` | C 号解析不可用，退回 BOM 中已有 C 号或 `add --url` |
| 没有网络 | 只用 `--offline` 复用本地文件；禁止编造 |
| 没有 `uv` | 安装脚本预检会告警；先装 Python 3.11+ 与 uv |

G1 是设计上的人工门禁，一句话只能把它带到“待批准”，不能替你签字。

## 7. 范围边界

- 默认只做 Phase 0 + Phase 1，**不画原理图/PCB**；需要绘制时在配置里把 `scope` 改成包含 `draw`，并确保 `lceda-pro` 已连接。
- 不修改工具仓库内的示例、交付物或源码；设计产物只写到目标项目的 `hardware/` 下。
- 不把厂商 PDF 提交进项目；`datasheet/` 建议加入目标项目的 `.gitignore`。

## 8. 重装与卸载

```powershell
# 覆盖重装
& E:\tools\jlc_hardware_sop\scripts\install.ps1 -Project E:\fw\my-board -Force

# 卸载：删除项目内的两个路径即可
Remove-Item E:\fw\my-board\.agents\skills\lceda-design -Recurse
Remove-Item E:\fw\my-board\.lceda-design.json
```

## 9. 最小验收

```powershell
& "<hw>" doctor
& "<hw>" intake schema bom
& "<hw>" lint schema netlist
```

三条命令都返回 0，且 `doctor` 能报告 `lcsc` 可用，即视为安装成功。
