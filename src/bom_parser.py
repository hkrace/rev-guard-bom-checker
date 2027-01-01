from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List


FIELD_ALIASES = {
    "designator": ["designator", "reference", "ref", "位号", "标号", "元件位号"],
    "value": ["value", "comment", "参数", "值", "规格", "标称值"],
    "footprint": ["footprint", "package", "封装", "封装名称"],
    "manufacturer_part": [
        "manufacturer part",
        "manufacturer part number",
        "mpn",
        "厂家料号",
        "制造商料号",
    ],
    "supplier_part": [
        "supplier part",
        "supplier part number",
        "spn",
        "供应商料号",
        "立创料号",
    ],
    "quantity": ["quantity", "qty", "数量"],
}


def normalize_name(name: str) -> str:
    return name.strip().lower().replace(" ", "").replace("_", "")


def detect_columns(fieldnames: List[str]) -> Dict[str, str]:
    normalized = {normalize_name(name): name for name in fieldnames}
    mapping: Dict[str, str] = {}

    for standard, aliases in FIELD_ALIASES.items():
        for alias in aliases:
            key = normalize_name(alias)
            if key in normalized:
                mapping[standard] = normalized[key]
                break

    return mapping


def read_bom_csv(path: str | Path) -> Dict:
    path = Path(path)

    # 嘉立创导出的 CSV 常见为 UTF-8 BOM；这里兼容 GBK。
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            with path.open("r", encoding=encoding, newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                fieldnames = reader.fieldnames or []
            break
        except UnicodeDecodeError:
            continue
    else:
        raise UnicodeDecodeError("无法识别 CSV 编码，请另存为 UTF-8 后重试。")

    columns = detect_columns(fieldnames)
    return {
        "file": str(path),
        "fieldnames": fieldnames,
        "columns": columns,
        "rows": rows,
    }
