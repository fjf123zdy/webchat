#!/usr/bin/env python3
"""Deterministic helpers for the carbon-policy-wechat Cursor skill."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path


ROOT = Path("outputs/carbon-policy-wechat")
SOURCE_HEADING_RE = re.compile(r"^(#{1,6}\s*)?(原文来源|来源|参考来源)[:：]?\s*$", re.M)
URL_RE = re.compile(r"https?://[^\s)）>]+")


def timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def init_run(_: argparse.Namespace) -> None:
    run_dir = ROOT / timestamp()
    run_dir.mkdir(parents=True, exist_ok=False)

    (run_dir / "candidates.json").write_text(
        json.dumps(
            {
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "rule": "Only verified news from the most recent 72 hours may be used.",
                "candidates": [],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (run_dir / "article-01.md").write_text(
        "# 在这里填写引人注目的标题\n\n"
        "导语：\n\n"
        "## 政策背景\n\n"
        "## 核心信号\n\n"
        "## 影响解读\n\n"
        "## 结语\n\n"
        "## 原文来源\n\n"
        "- \n",
        encoding="utf-8",
    )
    log(run_dir, "Initialized run folder.")
    print(run_dir)


def log(run_dir: Path, message: str) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().isoformat(timespec="seconds")
    with (run_dir / "run.log").open("a", encoding="utf-8") as handle:
        handle.write(f"[{stamp}] {message}\n")


def check_article(args: argparse.Namespace) -> None:
    article_path = Path(args.article)
    text = article_path.read_text(encoding="utf-8")
    errors: list[str] = []

    if not SOURCE_HEADING_RE.search(text):
        errors.append("Missing a final source section such as '## 原文来源'.")

    source_urls = URL_RE.findall(text)
    if not source_urls:
        errors.append("No source URLs found. Every article must cite original sources.")

    source_section_index = max(
        text.rfind("原文来源"),
        text.rfind("参考来源"),
        text.rfind("来源"),
    )
    if source_section_index >= 0 and not URL_RE.search(text[source_section_index:]):
        errors.append("Source heading exists, but no URL appears after it.")

    if errors:
        run_dir = article_path.parent
        for error in errors:
            log(run_dir, f"CHECK FAILED for {article_path.name}: {error}")
        raise SystemExit("\n".join(errors))

    print("OK")


def export_docx(args: argparse.Namespace) -> None:
    try:
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Pt
    except ImportError as exc:
        raise SystemExit("Missing dependency: python-docx. Run `python -m pip install python-docx`.") from exc

    article_path = Path(args.article)
    text = article_path.read_text(encoding="utf-8")
    check_article(argparse.Namespace(article=str(article_path)))

    output_path = Path(args.output) if args.output else article_path.with_suffix(".docx")
    doc = Document()
    styles = doc.styles
    styles["Normal"].font.name = "Microsoft YaHei"
    styles["Normal"].font.size = Pt(11)

    lines = text.splitlines()
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            paragraph = doc.add_heading(line[2:].strip(), level=0)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=1)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=2)
        elif line.startswith("- "):
            doc.add_paragraph(line[2:].strip(), style="List Bullet")
        else:
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.first_line_indent = Pt(22)
            paragraph.paragraph_format.line_spacing = 1.4
            paragraph.add_run(line)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)
    log(article_path.parent, f"Exported DOCX: {output_path.name}")
    print(output_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Helpers for carbon policy WeChat article workflows.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a timestamped output folder.")
    init_parser.set_defaults(func=init_run)

    check_parser = subparsers.add_parser("check-article", help="Validate required article source section.")
    check_parser.add_argument("article", help="Markdown article path.")
    check_parser.set_defaults(func=check_article)

    export_parser = subparsers.add_parser("export-docx", help="Export a Markdown article to DOCX.")
    export_parser.add_argument("article", help="Markdown article path.")
    export_parser.add_argument("-o", "--output", help="DOCX output path.")
    export_parser.set_defaults(func=export_docx)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
