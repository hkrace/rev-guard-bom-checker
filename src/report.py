from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from src.rules import get_value


RISK_LABEL = {
    "high": "高风险",
    "medium": "中风险",
    "low": "低风险",
}

CHANGE_LABEL = {
    "added": "新增",
    "removed": "删除",
    "changed": "修改",
}

FIELD_LABELS = [
    ("value", "参数"),
    ("footprint", "封装"),
    ("manufacturer_part", "厂家料号"),
    ("supplier_part", "供应商料号"),
    ("quantity", "数量"),
]


def escape_md(value: object) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ").strip()


def pick_value(row: Dict, columns: Dict[str, str], field: str) -> str:
    value = get_value(row, columns, field)
    if value:
        return str(value).strip()

    aliases = {
        "value": ["value", "comment", "parameter", "spec", "参数", "规格"],
        "footprint": ["footprint", "package", "封装", "封装形式"],
        "manufacturer_part": [
            "manufacturer part",
            "manufacturer_part",
            "mpn",
            "part number",
            "厂家料号",
            "物料编码",
        ],
        "supplier_part": [
            "supplier part",
            "supplier_part",
            "supplier part number",
            "供应商料号",
        ],
        "quantity": ["quantity", "qty", "数量"],
    }

    lower_row = {str(k).strip().lower(): v for k, v in row.items()}
    for alias in aliases.get(field, []):
        key = alias.lower()
        if key in lower_row and lower_row[key] not in (None, ""):
            return str(lower_row[key]).strip()

    return ""


def summarize_component(row: Dict, columns: Dict[str, str]) -> str:
    parts = []

    for field, label in FIELD_LABELS:
        value = pick_value(row, columns, field)
        if value:
            parts.append(f"{label}:{value}")

    return "；".join(parts) if parts else "无可用字段"


def render_markdown(result: Dict) -> str:
    summary = result.get("summary", {})
    changes: List[Dict] = result.get("changes", [])

    lines = [
        "# RevGuard BOM 变更分析报告",
        "",
        "## 1. 概览",
        "",
        f"- 旧版文件：`{result.get('old_file', '')}`",
        f"- 新版文件：`{result.get('new_file', '')}`",
        f"- 新增器件：{summary.get('added', 0)}",
        f"- 删除器件：{summary.get('removed', 0)}",
        f"- 字段变更：{summary.get('changed', 0)}",
        f"- 高风险项：{summary.get('high_risk', 0)}",
        "",
        "## 2. 变更明细",
        "",
        "| 位号 | 变更类型 | 风险等级 | 字段 | 旧值 | 新值 | 说明 |",
        "|---|---|---|---|---|---|---|",
    ]

    if not changes:
        lines.append("| - | - | - | - | - | - | 未发现差异 |")
    else:
        for item in changes:
            field = item.get("field_label") or item.get("field") or "全部"

            old_value = item.get("old_value")
            new_value = item.get("new_value")

            if isinstance(old_value, dict):
                old_value = summarize_component(
                    old_value,
                    result.get("old_columns", {}),
                )

            if isinstance(new_value, dict):
                new_value = summarize_component(
                    new_value,
                    result.get("new_columns", {}),
                )

            lines.append(
                "| {designator} | {change_type} | {severity} | {field} | {old} | {new} | {message} |".format(
                    designator=escape_md(item.get("designator")),
                    change_type=CHANGE_LABEL.get(
                        item.get("change_type"),
                        item.get("change_type"),
                    ),
                    severity=RISK_LABEL.get(
                        item.get("severity"),
                        item.get("severity"),
                    ),
                    field=escape_md(field),
                    old=escape_md(old_value),
                    new=escape_md(new_value),
                    message=escape_md(item.get("message")),
                )
            )

    lines.extend([
        "",
        "## 3. 人工复核建议",
        "",
    ])

    high_risk = [c for c in changes if c.get("severity") == "high"]
    if high_risk:
        for item in high_risk:
            lines.append(
                f"- **{item.get('designator')}**：{item.get('message')}。"
                "请核对封装、料号、引脚定义、电源域和实际电路连接。"
            )
    else:
        lines.append(
            "- 未发现高风险字段变更，但仍建议结合网表、原理图和 ERC/DRC 结果复核。"
        )

    lines.extend([
        "",
        "## 4. 数据限制",
        "",
        "本报告仅依据输入的 BOM 字段和规则结果生成。若缺少网表、原理图、引脚定义、器件数据手册或 ERC/DRC 报告，不能判断实际电气兼容性。",
        "",
    ])

    return "\n".join(lines)


def write_markdown(result: Dict, output_path: str | Path) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(result), encoding="utf-8")
