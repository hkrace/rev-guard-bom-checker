from pathlib import Path

import pytest

from src.bom_parser import read_bom_csv
from src.comparator import compare_boms
from src.report import render_markdown
from src.rules import check_bom, get_value


def write_csv(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def test_read_bom_csv_and_detect_columns(tmp_path: Path):
    bom_path = tmp_path / "bom.csv"
    write_csv(
        bom_path,
        "Designator,Value,Footprint,Manufacturer Part,Quantity\n"
        "R1,10k,0603,RES-10K,1\n",
    )

    bom = read_bom_csv(str(bom_path))

    assert len(bom["rows"]) == 1
    assert get_value(bom["rows"][0], bom["columns"], "designator") == "R1"
    assert get_value(bom["rows"][0], bom["columns"], "value") == "10k"
    assert get_value(bom["rows"][0], bom["columns"], "footprint") == "0603"


def test_missing_file_raises_file_not_found(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        read_bom_csv(str(tmp_path / "missing.csv"))


def test_duplicate_designator_is_detected(tmp_path: Path):
    bom_path = tmp_path / "duplicate.csv"
    write_csv(
        bom_path,
        "Designator,Value,Footprint,Manufacturer Part,Quantity\n"
        "R1,10k,0603,RES-10K,1\n"
        "R1,10k,0603,RES-10K,1\n",
    )

    bom = read_bom_csv(str(bom_path))
    issues = check_bom(bom)

    assert any("重复位号" in item.get("message", "") for item in issues)


def test_missing_footprint_is_detected(tmp_path: Path):
    bom_path = tmp_path / "missing_footprint.csv"
    write_csv(
        bom_path,
        "Designator,Value,Footprint,Manufacturer Part,Quantity\n"
        "R1,10k,,RES-10K,1\n",
    )

    bom = read_bom_csv(str(bom_path))
    issues = check_bom(bom)

    assert any("封装" in item.get("message", "") for item in issues)


def test_compare_detects_added_removed_and_changed(tmp_path: Path):
    old_path = tmp_path / "old.csv"
    new_path = tmp_path / "new.csv"

    write_csv(
        old_path,
        "Designator,Value,Footprint,Manufacturer Part,Quantity\n"
        "C1,100nF,0603,CL10B104KB8NNNC,1\n"
        "D1,1N4148,SOD-123,DIODE-001,1\n",
    )

    write_csv(
        new_path,
        "Designator,Value,Footprint,Manufacturer Part,Quantity\n"
        "C1,1uF,0603,CL10A105MP8NNNC,1\n"
        "C3,100nF,0603,CL10B104KB8NNNC,1\n",
    )

    result = compare_boms(str(old_path), str(new_path))

    assert result["summary"]["added"] == 1
    assert result["summary"]["removed"] == 1
    assert result["summary"]["changed"] >= 2

    messages = [item["message"] for item in result["changes"]]
    assert any("C1" in message and "100nF" in message for message in messages)
    assert any("D1" in message and "删除" in message for message in messages)


def test_markdown_contains_added_component_summary(tmp_path: Path):
    old_path = tmp_path / "old.csv"
    new_path = tmp_path / "new.csv"

    write_csv(
        old_path,
        "Designator,Value,Footprint,Manufacturer Part,Quantity\n"
        "C1,100nF,0603,CL10B104KB8NNNC,1\n",
    )

    write_csv(
        new_path,
        "Designator,Value,Footprint,Manufacturer Part,Quantity\n"
        "C1,100nF,0603,CL10B104KB8NNNC,1\n"
        "C3,100nF,0603,CL10B104KB8NNNC,1\n",
    )

    result = compare_boms(str(old_path), str(new_path))
    markdown = render_markdown(result)

    assert "C3" in markdown
    assert "参数:100nF" in markdown
    assert "封装:0603" in markdown
    assert "厂家料号:CL10B104KB8NNNC" in markdown


def test_empty_file_raises_value_error(tmp_path: Path):
    bom_path = tmp_path / "empty.csv"
    bom_path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="缺少表头"):
        read_bom_csv(str(bom_path))


def test_header_without_designator_raises_value_error(tmp_path: Path):
    bom_path = tmp_path / "no_designator.csv"
    write_csv(
        bom_path,
        "Value,Footprint,Manufacturer Part,Quantity\n"
        "10k,0603,RES-10K,1\n",
    )

    with pytest.raises(ValueError, match="位号列"):
        read_bom_csv(str(bom_path))


def test_gbk_encoded_bom_is_read(tmp_path: Path):
    bom_path = tmp_path / "gbk.csv"
    bom_path.write_bytes(
        "位号,参数,封装,厂家料号,数量\n"
        "R1,10k,0603,RES-10K,1\n".encode("gb18030")
    )

    bom = read_bom_csv(str(bom_path))

    assert bom["encoding"] == "gb18030"
    assert get_value(bom["rows"][0], bom["columns"], "designator") == "R1"
    assert get_value(bom["rows"][0], bom["columns"], "value") == "10k"
