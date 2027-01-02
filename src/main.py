from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.bom_parser import read_bom_csv
from src.comparator import compare_boms
from src.report import write_markdown
from src.rules import check_bom


def write_json(data: dict, output: str | None) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2)
    print(text)
    if output:
        Path(output).write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="RevGuard BOM 检查与对比工具")
    parser.add_argument("--bom", help="单份 BOM CSV 文件路径")
    parser.add_argument("--old", help="旧版 BOM CSV 文件路径")
    parser.add_argument("--new", help="新版 BOM CSV 文件路径")
    parser.add_argument("--output", help="JSON 结果输出路径")
    parser.add_argument("--markdown", help="Markdown 报告输出路径")
    args = parser.parse_args()

    if args.old and args.new:
        result = compare_boms(args.old, args.new)
    elif args.bom:
        bom = read_bom_csv(args.bom)
        result = {
            "file": bom["file"],
            "total_rows": len(bom["rows"]),
            "detected_columns": bom["columns"],
            "issue_count": len(check_bom(bom)),
            "issues": check_bom(bom),
        }
    else:
        parser.error("请使用 --bom，或同时提供 --old 和 --new")

    write_json(result, args.output)

    if args.markdown:
        write_markdown(result, args.markdown)
        print(f"\nMarkdown 报告已写入：{args.markdown}")


if __name__ == "__main__":
    main()
