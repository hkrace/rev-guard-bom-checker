from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.bom_parser import read_bom_csv
from src.rules import check_bom


def main() -> None:
    parser = argparse.ArgumentParser(description="RevGuard BOM 检查工具")
    parser.add_argument("--bom", required=True, help="BOM CSV 文件路径")
    parser.add_argument("--output", help="检查结果 JSON 输出路径")
    args = parser.parse_args()

    bom = read_bom_csv(args.bom)
    issues = check_bom(bom)

    result = {
        "file": bom["file"],
        "total_rows": len(bom["rows"]),
        "detected_columns": bom["columns"],
        "issue_count": len(issues),
        "issues": issues,
    }

    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)

    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
