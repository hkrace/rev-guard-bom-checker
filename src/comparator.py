from __future__ import annotations

from typing import Dict, List

from src.bom_parser import read_bom_csv
from src.rules import get_value


def normalize_value(value: str) -> str:
    return " ".join(str(value or "").strip().split()).lower()


def build_designator_map(bom: Dict) -> Dict[str, Dict]:
    columns = bom["columns"]
    result: Dict[str, Dict] = {}

    for row in bom["rows"]:
        designator = get_value(row, columns, "designator")
        if designator:
            result[designator] = row

    return result


def compare_boms(old_path: str, new_path: str) -> Dict:
    old_bom = read_bom_csv(old_path)
    new_bom = read_bom_csv(new_path)

    old_map = build_designator_map(old_bom)
    new_map = build_designator_map(new_bom)

    changes: List[Dict] = []

    fields = [
        ("value", "参数/规格"),
        ("footprint", "封装"),
        ("manufacturer_part", "厂家料号"),
        ("supplier_part", "供应商料号"),
        ("quantity", "数量"),
    ]

    for designator in sorted(set(old_map) | set(new_map)):
        old_row = old_map.get(designator)
        new_row = new_map.get(designator)

        if old_row and not new_row:
            changes.append({
                "designator": designator,
                "change_type": "removed",
                "severity": "high",
                "field": "all",
                "field_label": "器件",
                "old_value": old_row,
                "new_value": "",
                "message": f"{designator} 已删除，需要确认电路是否仍需要该器件",
            })
            continue

        if new_row and not old_row:
            changes.append({
                "designator": designator,
                "change_type": "added",
                "severity": "medium",
                "field": "all",
                "field_label": "器件",
                "old_value": "",
                "new_value": new_row,
                "message": f"{designator} 新增器件，需要确认其连接、封装和物料信息",
            })
            continue

        for field, label in fields:
            old_value = get_value(old_row, old_bom["columns"], field)
            new_value = get_value(new_row, new_bom["columns"], field)

            if normalize_value(old_value) != normalize_value(new_value):
                severity = "medium"
                if field in {"footprint", "manufacturer_part", "supplier_part"}:
                    severity = "high"

                changes.append({
                    "designator": designator,
                    "change_type": "changed",
                    "severity": severity,
                    "field": field,
                    "field_label": label,
                    "old_value": old_value,
                    "new_value": new_value,
                    "message": (
                        f"{designator} 的{label}由“{old_value}”变为“{new_value}”"
                    ),
                })

    summary = {
        "added": sum(c["change_type"] == "added" for c in changes),
        "removed": sum(c["change_type"] == "removed" for c in changes),
        "changed": sum(c["change_type"] == "changed" for c in changes),
        "high_risk": sum(c["severity"] == "high" for c in changes),
    }

    return {
        "old_file": old_path,
        "new_file": new_path,
        "old_columns": old_bom["columns"],
        "new_columns": new_bom["columns"],
        "summary": summary,
        "changes": changes,
    }
