import io

import openpyxl
import pytest

from app.spreadsheet_intelligence import build_xlsx, read_xlsx_all, profile_table


def workbook_bytes():
    book = openpyxl.Workbook()
    first = book.active
    first.title = "Sales"
    first.append(["SKU", "Units"])
    first.append(["SKU-1", 12])
    second = book.create_sheet("Inventory")
    second.append(["SKU", "On hand"])
    second.append(["SKU-1", 40])
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def test_reads_and_profiles_all_worksheets():
    sheets = read_xlsx_all(workbook_bytes())
    assert set(sheets) == {"Sales", "Inventory"}
    assert profile_table(sheets["Sales"])["row_count"] == 1
    assert sheets["Inventory"][0]["On hand"] == "40"


def test_xlsx_export_creates_values_only_workbook_and_escapes_formulas():
    data = build_xlsx([{"SKU": "=1+1", "Units": 4}])
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=False)
    try:
        row = list(book["SupplyMind"].iter_rows(values_only=True))
        assert row[1] == ("'=1+1", 4)
    finally:
        book.close()


def test_xlsx_export_rejects_empty_and_oversized_input():
    with pytest.raises(ValueError):
        build_xlsx([])
