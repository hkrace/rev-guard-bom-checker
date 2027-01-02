from __future__ import annotations

from pathlib import Path

from .bom_parser import get_value, read_bom_csv


def normalize_value(value: str | None) -> str:
    return (value or "").strip()


def build_component_info(row: dict, columns: dict) -> dict:
    return {
        "designator": get_value(row, columns, "designator"),
        "value": get_value(row, columns, "value"),
        "footprint": get_value(row, columns, "footprint"),
        "manufacturer_part": get_value(row, columns, "manufacturer_part"),
        "supplier_part": get_value(row, columns, "supplier_part"),
        "quantity": get_value(row, columns, "quantity"),
    }


def compare_boms(old_path: str | Path, new_path: str | Path) -> dict:
    old_bom = read_bom_csv(old_path)
    new_bom = read_bom_csv(new_path)

    old_rows = old_bom["rows"]
    new_rows = new_bom["rows"]
    old_columns = old_bom["columns"]
    new_columns = new_bom["columns"]

    old_map = {}
    new_map = {}

    for row in old_rows:
        designator = normalize_value(get_value(row, old_columns, "designator"))
        if designator:
            old_map[designator] = row

    for row in new_rows:
        designator = normalize_value(get_value(row, new_columns, "designator"))
        if designator:
            new_map[designator] = row

    changes = []

    for designator in sorted(set(new_map) - set(old_map)):
        info = build_component_info(new_map[designator], new_columns)
        changes.append(
            {
                "designator": designator,
                "change_type": "added",
                "severity": "high",
                "field": "all",
                "field_label": "器件",
                "old_value": "",
                "new_value": info,
                "message": f"{designator} 新增器件，需要确认其连接、封装和物料信息",
            }
        )

    for designator in sorted(set(old_map) - set(new_map)):
        info = build_component_info(old_map[designator], old_columns)
        changes.append(
            {
                "designator": designator,
                "change_type": "removed",
                "severity": "high",
                "field": "all",
                "field_label": "器件",
                "old_value": info,
                "new_value": "",
                "message": f"{designator} 已删除，需要确认是否影响电路功能",
            }
        )

    field_configs = [
        ("value", "参数/规格", "medium"),
        ("footprint", "封装", "high"),
        ("manufacturer_part", "厂家料号", "high"),
        ("supplier_part", "供应商料号", "medium"),
        ("quantity", "数量", "high"),
    ]

    for designator in sorted(set(old_map) & set(new_map)):
        old_row = old_map[designator]
        new_row = new_map[designator]

        for field, label, severity in field_configs:
            old_value = normalize_value(get_value(old_row, old_columns, field))
            new_value = normalize_value(get_value(new_row, new_columns, field))

            if old_value != new_value:
                changes.append(
                    {
                        "designator": designator,
                        "change_type": "changed",
                        "severity": severity,
                        "field": field,
                        "field_label": label,
                        "old_value": old_value,
                        "new_value": new_value,
                        "message": f"{designator} 的{label}由“{old_value}”变为“{new_value}”",
                    }
                )

    summary = {
        "added": sum(1 for item in changes if item["change_type"] == "added"),
        "removed": sum(1 for item in changes if item["change_type"] == "removed"),
        "changed": sum(1 for item in changes if item["change_type"] == "changed"),
        "high_risk": sum(1 for item in changes if item.get("severity") == "high"),
    }

    return {
        "old_file": str(old_path),
        "new_file": str(new_path),
        "old_total": len(old_rows),
        "new_total": len(new_rows),
        "change_count": len(changes),
        "summary": summary,
        "changes": changes,
    }
