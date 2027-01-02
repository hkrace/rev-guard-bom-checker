from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.bom_parser import read_bom_csv
from src.comparator import compare_boms
from src.report import write_markdown
from src.rules import check_bom


def write_json(data: dict, output: str | None) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2)
    print(text)

    if output:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_text(text, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="RevGuard BOM 检查与新旧版本对比工具"
    )
    parser.add_argument("--bom", help="单份 BOM CSV 文件路径")
    parser.add_argument("--old", help="旧版 BOM CSV 文件路径")
    parser.add_argument("--new", help="新版 BOM CSV 文件路径")
    parser.add_argument("--output", help="JSON 结果输出路径")
    parser.add_argument("--markdown", help="Markdown 报告输出路径")
    return parser


def run(args: argparse.Namespace) -> int:
    if args.old and args.new:
        result = compare_boms(args.old, args.new)
    elif args.bom:
        bom = read_bom_csv(args.bom)
        issues = check_bom(bom)
        result = {
            "file": bom["file"],
            "encoding": bom.get("encoding"),
            "total_rows": len(bom["rows"]),
            "detected_columns": bom["columns"],
            "issue_count": len(issues),
            "issues": issues,
        }
    else:
        print("错误：请使用 --bom，或同时提供 --old 和 --new。", file=sys.stderr)
        return 2

    write_json(result, args.output)

    if args.markdown:
        write_markdown(result, args.markdown)
        print(f"\nMarkdown 报告已写入：{args.markdown}")

    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        return run(args)
    except FileNotFoundError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    except IsADirectoryError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"错误：CSV 编码无法识别，请另存为 UTF-8 后重试。{exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"错误：文件读写失败：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
