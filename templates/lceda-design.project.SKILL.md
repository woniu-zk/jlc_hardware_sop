---
name: lceda-design
description: 从零做一块立创 EDA 板：需求→初选 BOM→手册获取→提取→规格冻结（Phase 0+1），默认停在 G1 待批准。Use when the user asks 从零做板 / 硬件前置工作 / 原理图与 PCB 的前置规格，or explicitly invokes lceda-design.
---

# 立创 EDA 从零做板（项目级启动协议）

> 本文件由安装脚本生成。工具仓库固定在 `__TOOL_ROOT__`；重新安装：`__INSTALL_CMD__`。
> 本文件只在当前项目生效；工具仓库内的 `.agents/skills/lceda-design/SKILL.md` 是另一份。

## 0. 定位配置（先做，缺配置就停）

按顺序读取，取第一个存在的：

1. `<当前项目根>/.lceda-design.json`
2. `$HOME/.dsh/lceda-design.json`

| 字段 | 用途 |
| --- | --- |
| `tool_root` | 工具仓库绝对路径 |
| `hw` | 统一命令入口（绝对路径），所有命令都用它 |
| `design_root` | 设计目录父级，默认 `hardware` |
| `defaults` | `scope` / `stop_at` / `network` / `ask_policy` / `reviewer` |

命令一律通过 `hw` 调用，例如：

```powershell
& "<hw>" doctor
& "<hw>" intake import-bom <src_dir> --bom <design_dir>/design_intake.bom.json
& "<hw>" intake fetch <src_dir> --accept exact
& "<hw>" ds batch-plan <src_dir> -o <extracted>
& "<hw>" lint check --project <design_dir> --extracted <extracted>
& "<hw>" bom audit --project <design_dir> --extracted <extracted>
```

不要用 `uv run --project ...`，也不要依赖当前目录；不要把工具仓库当设计目录。

## 1. 默认范围与停止点

- `scope=phase0-1`：需求 → 初选 BOM → 手册获取 → 提取 → 规格冻结，**停在 G1 待批准**。
- 不启动、不修改立创 EDA 工程；只有 `scope` 明确包含 `draw` 时才走绘制段。
- `ask_policy=batch`：待确认项攒进 G1 的 `human_review.md`，不要反复打断。
- `reviewer` 为空时，在 G1 前问一次批准人姓名。
- 除 G1 外不要写 `g1_review.json`；登记批准必须拿到“继续 + 评审编号”的明确回复。

## 2. 设计目录

`<项目根>/<design_root>/<board-slug>/`，不存在则创建。所有产物只写这里：

```text
requirements.md
design_intake.md
design_intake.bom.json
datasheet/            # hw-intake 落盘
extracted/            # hw-ds 提取
netlist_spec.json
pcb_constraints.json
spec_lint_report.json
bom_audit_report.json
human_review.md
g1_review.html         # G1 审核内容与本轮架构图
```

`requirements.md` 不存在时，先生成模板并把用户描述原样写入、标注可逆假设；只有阻塞选型的
决策才合并到 G1 一次问，其余按假设推进。

## 3. 执行顺序

1. `& "<hw>" doctor`，记录 `lcsc`、`lceda`、写权限。
2. 读 `__TOOL_ROOT__/skills/hw-design-intake/SKILL.md`，按它产出 `design_intake.md` 与 `design_intake.bom.json`。
3. `import-bom` → `fetch`；`fetch` 退出 3 时按报告 `attempts` 处理 `needs_human`。
4. 读 `__TOOL_ROOT__/skills/hw-ds/SKILL.md`，按它派发提取并 `build-project-index`。
5. 读 `__TOOL_ROOT__/packages/hw-spec-core/skills/hw-arch-planner/SKILL.md`，完成 Phase 1 与两份审计。
6. 写 `human_review.md`，按 Phase 1 技能生成并检查 `g1_review.html`。给用户发 HTML 文件链接，提醒用户打开页面查看审核事项和电路框图，再等待本轮回复。

## 4. 失败处理

- `hw-intake` 退出 3：报告里逐个 `attempts` 说明缺哪颗、缺什么；等用户给 URL/文件，不要用相似型号顶替。
- 没有 `lceda-pro`：C 号解析不可用；用 BOM 里已有的 C 号或 `add --url`。
- 没有网络：`--offline` 只复用本地文件；禁止编造引脚或封装。
- 任何一步缺证据：写入 `gaps`，让审计把它标成 `incomplete`，不要“先绿后补”。
