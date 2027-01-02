from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List


FIELD_ALIASES = {
    "designator": [
        "designator",
        "reference",
        "ref",
        "refdes",
        "位号",
        "标号",
        "元件位号",
    ],
    "value": [
        "value",
        "comment",
        "parameter",
        "spec",
        "description",
        "参数",
        "规格",
        "标称值",
    ],
    "footprint": [
        "footprint",
        "package",
        "package name",
        "封装",
        "封装形式",
        "封装名称",
    ],
    "manufacturer_part": [
        "manufacturer part",
        "manufacturer_part",
        "manufacturer part number",
        "mpn",
        "part number",
        "厂家料号",
        "厂商料号",
        "物料编码",
    ],
    "supplier_part": [
        "supplier part",
        "supplier_part",
        "supplier part number",
        "supplier part no",
        "供应商料号",
        "供应商编号",
    ],
    "quantity": [
        "quantity",
        "qty",
        "count",
        "数量",
        "用量",
    ],
}


def normalize_header(value: str) -> str:
    return " ".join(str(value or "").strip().lower().split())


def detect_columns(fieldnames: List[str]) -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    normalized_headers = {
        normalize_header(name): name
        for name in fieldnames
        if name is not None
    }

    for standard, aliases in FIELD_ALIASES.items():
        for alias in aliases:
            normalized_alias = normalize_header(alias)
            if normalized_alias in normalized_headers:
                mapping[standard] = normalized_headers[normalized_alias]
                break

    return mapping


def read_bom_csv(path: str | Path) -> Dict:
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"BOM 文件不存在：{path}")

    if not path.is_file():
        raise IsADirectoryError(f"路径不是文件：{path}")

    rows: List[Dict] = []
    fieldnames: List[str] = []
    used_encoding = ""

    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            with path.open("r", encoding=encoding, newline="") as f:
                reader = csv.DictReader(f)
                fieldnames = reader.fieldnames or []
                rows = list(reader)
                used_encoding = encoding
                break
        except UnicodeDecodeError:
            continue

    if not used_encoding:
        raise UnicodeDecodeError(
            "unknown",
            b"",
            0,
            1,
            f"无法识别 CSV 编码，请另存为 UTF-8 后重试：{path}",
        )

    if not fieldnames:
        raise ValueError(f"BOM 文件为空或缺少表头：{path}")

    columns = detect_columns(fieldnames)

    if "designator" not in columns:
        raise ValueError(
            f"未找到位号列。请确认表头包含 Designator、Reference、RefDes 或“位号”：{path}"
        )

    # 去掉完全为空的行，避免 CSV 末尾空行影响统计。
    rows = [
        row
        for row in rows
        if any(str(value or "").strip() for value in row.values())
    ]

    return {
        "file": str(path),
        "encoding": used_encoding,
        "fieldnames": fieldnames,
        "columns": columns,
        "rows": rows,
    }


def get_value(row: dict, columns: dict, field: str) -> str:
    column = columns.get(field)
    if not column:
        return ""
    value = row.get(column, "")
    return str(value or "").strip()
