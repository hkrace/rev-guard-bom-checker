from __future__ import annotations

from collections import Counter
from typing import Dict, List


def get_value(row: Dict, columns: Dict[str, str], field: str) -> str:
    actual = columns.get(field)
    if not actual:
        return ""
    return str(row.get(actual, "")).strip()


def check_bom(bom: Dict) -> List[Dict]:
    rows = bom["rows"]
    columns = bom["columns"]
    issues: List[Dict] = []

    designators = []
    for index, row in enumerate(rows, start=2):
        designator = get_value(row, columns, "designator")
        if designator:
            designators.append(designator)

        if not designator:
            issues.append({
                "rule": "missing_designator",
                "severity": "high",
                "row": index,
                "designator": "",
                "message": "存在缺少位号的 BOM 行",
            })

        if not get_value(row, columns, "footprint"):
            issues.append({
                "rule": "missing_footprint",
                "severity": "medium",
                "row": index,
                "designator": designator,
                "message": "缺少封装信息",
            })

        if not get_value(row, columns, "value"):
            issues.append({
                "rule": "missing_value",
                "severity": "medium",
                "row": index,
                "designator": designator,
                "message": "缺少参数或规格信息",
            })

    counts = Counter(designators)
    for designator, count in counts.items():
        if count > 1:
            issues.append({
                "rule": "duplicate_designator",
                "severity": "high",
                "row": "",
                "designator": designator,
                "message": f"重复位号：{designator} 出现 {count} 次",
            })

    return issues
