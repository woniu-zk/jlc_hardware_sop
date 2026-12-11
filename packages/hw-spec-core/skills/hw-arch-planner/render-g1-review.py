# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown-it-py>=4,<5"]
# ///

"""Build the G1 reading page from the current review and verified diagram."""

import argparse
import hashlib
import json
import tempfile
from html import escape
from pathlib import Path

from markdown_it import MarkdownIt


def verified_diagram(project: Path) -> str:
    receipt = json.loads((project / "arch_plan.delivery.json").read_text(encoding="utf-8-sig"))
    if receipt.get("status") != "current":
        raise ValueError("架构图的发布凭证未标记为当前版本。")
    diagram = (project / "arch_plan.html").read_bytes()
    specification = (project / "arch_plan.architecture.json").read_bytes()
    for name, key, data in (
        ("arch_plan.architecture.json", "specification", specification),
        ("arch_plan.html", "artifact", diagram),
    ):
        if hashlib.sha256(data).hexdigest() != receipt[key]["sha256"]:
            raise ValueError(f"{name} 与发布凭证不一致，请重新生成本轮架构图。")
    return diagram.decode("utf-8-sig")


def render(project: Path, diagram_unavailable: str | None) -> Path:
    review = (project / "human_review.md").read_text(encoding="utf-8-sig")
    if not review.strip():
        raise ValueError("human_review.md 为空。")
    review_html = MarkdownIt("commonmark", {"html": False}).enable("table").render(review)
    if diagram_unavailable:
        diagram_html = f'<p role="status">本轮架构图暂不可用。{escape(diagram_unavailable)}</p>'
    else:
        diagram = escape(verified_diagram(project), quote=True)
        diagram_html = (
            '<p>本轮架构图已生成并通过发布校验。'
            '<a href="arch_plan.html">单独打开架构图</a></p>'
            f'<iframe title="本轮电路架构图" sandbox="allow-scripts" srcdoc="{diagram}"></iframe>'
        )

    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>G1 设计审核</title>
  <style>
    body {{ margin: 0; background: #f4f6f8; color: #172639; font: 16px/1.65 system-ui, sans-serif; }}
    main {{ max-width: 72rem; margin: auto; padding: clamp(1rem, 4vw, 3rem); }}
    article, section {{ background: white; padding: clamp(1rem, 3vw, 2rem); margin-bottom: 1.25rem;
                        border: 1px solid #d6dfe8; border-radius: .75rem; }}
    h1, h2 {{ line-height: 1.3; margin-top: 0; }}
    a {{ color: #13559c; }}
    table {{ display: block; overflow-x: auto; border-collapse: collapse; }}
    th, td {{ text-align: left; vertical-align: top; border: 1px solid #d6dfe8; padding: .55rem .75rem; }}
    th {{ background: #eef3f9; }}
    pre {{ overflow: auto; background: #eef3f9; padding: .75rem; }}
    iframe {{ display: block; width: 100%; height: min(75vh, 48rem); min-height: 24rem;
              box-sizing: border-box; border: 1px solid #d6dfe8; }}
  </style>
</head>
<body>
  <main>
    <article aria-label="G1 审核内容">{review_html}</article>
    <section aria-labelledby="diagram-heading">
      <h2 id="diagram-heading">电路架构图</h2>
      {diagram_html}
    </section>
  </main>
</body>
</html>
"""
    output = project / "g1_review.html"
    draft = tempfile.NamedTemporaryFile(dir=project, delete=False)
    draft_path = Path(draft.name)
    try:
        with draft:
            draft.write(page.encode("utf-8"))
        draft_path.replace(output)
    finally:
        draft_path.unlink(missing_ok=True)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--diagram-unavailable", help="本轮架构图生成失败时，填写具体原因。")
    args = parser.parse_args()
    try:
        print(render(args.project.resolve(), args.diagram_unavailable))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"G1 HTML 生成失败：{error}\n")


if __name__ == "__main__":
    main()
