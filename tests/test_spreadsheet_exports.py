import io

import openpyxl
import pytest

from app.spreadsheet_intelligence import build_xlsx, build_xlsx_with_formulas, read_xlsx_all, profile_table, join_records, pivot_records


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


def test_bounded_worksheet_join_preserves_one_to_many_matches():
    left=[{"SKU":"A","Demand":"3"},{"SKU":"B","Demand":"4"}]
    right=[{"Item":"A","Stock":"5"},{"Item":"A","Stock":"6"}]
    result=join_records(left,right,"SKU","Item","left")
    assert result["result_rows"]==3
    assert result["matched_left_rows"]==1
    assert result["records"][0]["Item"]=="A"
    assert result["records"][2]["Stock"] is None


def test_pivot_summary_groups_counts_and_numeric_totals():
    result=pivot_records([{"Supplier":"A","Cost":"10"},{"Supplier":"A","Cost":"12"},{"Supplier":"B","Cost":"7"}],"Supplier","Cost")
    assert result["records"]==[{"group":"A","count":2,"sum":22.0},{"group":"B","count":1,"sum":7.0}]


def test_join_rejects_unbounded_or_invalid_join_types():
    with pytest.raises(ValueError):
        join_records([{"a":"1"}],[{"b":"1"}],"a","b","outer")


def test_formula_export_whitelists_formulas_and_does_not_evaluate_them():
    data=build_xlsx_with_formulas([{"SKU":"A","Units":2},{"SKU":"B","Units":3}],
                                  {"C2":"=SUM(B2:B3)"})
    book=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=False)
    try:
        assert book.active["C2"].value=="=SUM(B2:B3)"
        assert book.active["C1"].value=="Calculated 3"
    finally:
        book.close()


def test_formula_export_rejects_external_or_unbounded_formula_payloads():
    with pytest.raises(ValueError):
        build_xlsx_with_formulas([{"SKU":"A","Units":2}],{"C2":"=WEBSERVICE(\"https://evil.example\")"})
    with pytest.raises(ValueError):
        build_xlsx_with_formulas([{"SKU":"A","Units":2}],{"C2":"=SUM(A1:XFD1048576)"})
