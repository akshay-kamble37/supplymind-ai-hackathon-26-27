"""Safe, bounded spreadsheet ingestion and deterministic profiling.

CSV and XLSX are accepted. XLSX formulas are read as cached values only; this
module never evaluates workbook formulas or executes macros. Callers remain
responsible for tenant authorization and persistence.
"""
from __future__ import annotations

import csv
import io
import json
import math
import re
import zipfile
from collections import Counter
from datetime import datetime
from statistics import mean, median, pstdev
from pathlib import PurePosixPath
from typing import Any
from xml.etree import ElementTree as ET

MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 50_000
MAX_COLUMNS = 250
MAX_CELL_CHARS = 20_000


def _safe_text(value: Any) -> str:
    text = "" if value is None else str(value)
    if len(text) > MAX_CELL_CHARS:
        raise ValueError("Cell exceeds maximum supported length")
    return text.strip()


def _validate_matrix(rows: list[list[Any]]) -> list[dict[str, Any]]:
    if not rows:
        raise ValueError("The uploaded sheet is empty")
    if len(rows) > MAX_ROWS + 1:
        raise ValueError("Workbook exceeds the row limit")
    headers = [_safe_text(x) or f"column_{i+1}" for i, x in enumerate(rows[0])]
    if len(headers) > MAX_COLUMNS:
        raise ValueError("Workbook exceeds the column limit")
    seen: Counter[str] = Counter()
    unique = []
    for header in headers:
        seen[header] += 1
        unique.append(header if seen[header] == 1 else f"{header}_{seen[header]}")
    records = []
    for row_num, row in enumerate(rows[1:], start=2):
        if len(row) > MAX_COLUMNS:
            raise ValueError(f"Row {row_num} exceeds the column limit")
        row = row + [None] * (len(unique) - len(row))
        records.append({unique[i]: _safe_text(row[i]) for i in range(len(unique))})
    return records


def read_csv(data: bytes, delimiter: str | None = None) -> list[dict[str, Any]]:
    if len(data) > MAX_BYTES:
        raise ValueError("Upload exceeds the 8 MiB limit")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("CSV must be UTF-8 encoded") from None
    if delimiter is None:
        try:
            delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",;\t|").delimiter
        except csv.Error:
            delimiter = ","
    if delimiter not in (",", ";", "\t", "|"):
        raise ValueError("Unsupported CSV delimiter")
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    return _validate_matrix(rows)


def read_xlsx(data: bytes, sheet_name: str | None = None) -> list[dict[str, Any]]:
    if len(data) > MAX_BYTES:
        raise ValueError("Upload exceeds the 8 MiB limit")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("Invalid XLSX file") from None
    with archive:
        infos = archive.infolist()
        if sum(item.file_size for item in infos) > 32 * 1024 * 1024:
            raise ValueError("Expanded workbook exceeds the 32 MiB safety limit")
        names = set(archive.namelist())
        if any(name.endswith("vbaProject.bin") for name in names):
            raise ValueError("Macro-enabled workbooks are not supported")
        if "xl/workbook.xml" not in names:
            raise ValueError("Not a valid XLSX workbook")
        ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
              "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
              "rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {x.attrib["Id"]: x.attrib["Target"] for x in rels}
        sheets = workbook.findall("m:sheets/m:sheet", ns)
        if not sheets:
            raise ValueError("Workbook contains no worksheets")
        selected = next((x for x in sheets if x.attrib.get("name") == sheet_name), None) if sheet_name else sheets[0]
        if selected is None:
            raise ValueError("Requested worksheet was not found")
        target = targets[selected.attrib["{"+ns["r"]+"}id"]].lstrip("/")
        if not target.startswith("xl/"):
            target = str(PurePosixPath("xl") / target)
        if target not in names:
            raise ValueError("Worksheet XML is missing")
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared = ["".join(t.text or "" for t in item.findall(".//m:t", ns)) for item in root.findall("m:si", ns)]
        root = ET.fromstring(archive.read(target))
        rows = []
        for row in root.findall(".//m:sheetData/m:row", ns):
            values = []
            for cell in row.findall("m:c", ns):
                ref = cell.attrib.get("r", "")
                match = re.match(r"([A-Z]+)", ref)
                if not match:
                    continue
                col = 0
                for char in match.group(1):
                    col = col * 26 + ord(char) - 64
                while len(values) < col:
                    values.append(None)
                value_node = cell.find("m:v", ns)
                value = value_node.text if value_node is not None else None
                if cell.attrib.get("t") == "s" and value is not None:
                    value = shared[int(value)]
                elif cell.attrib.get("t") == "inlineStr":
                    value = "".join(t.text or "" for t in cell.findall(".//m:t", ns))
                values[col-1] = value
            rows.append(values)
            if len(rows) > MAX_ROWS + 1:
                raise ValueError("Workbook exceeds the row limit")
        return _validate_matrix(rows)


def load_table(filename: str, data: bytes, sheet_name: str | None = None) -> list[dict[str, Any]]:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix == "csv":
        return read_csv(data)
    if suffix == "xlsx":
        return read_xlsx(data, sheet_name)
    raise ValueError("Only CSV and XLSX files are supported")


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        result = float(str(value).replace(",", ""))
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def profile_table(records: list[dict[str, Any]]) -> dict[str, Any]:
    if not records:
        raise ValueError("No records to profile")
    columns = list(records[0])
    profile = []
    for column in columns:
        values = [row.get(column) for row in records]
        nonempty = [x for x in values if x not in (None, "")]
        numeric = [_number(x) for x in nonempty]
        numeric_count = sum(x is not None for x in numeric)
        profile.append({
            "column": column,
            "rows": len(values),
            "missing": len(values) - len(nonempty),
            "distinct": len(set(nonempty)),
            "inferred_type": "number" if nonempty and numeric_count == len(nonempty) else "text",
            "numeric_min": min((x for x in numeric if x is not None), default=None),
            "numeric_max": max((x for x in numeric if x is not None), default=None),
            "numeric_mean": round(mean([x for x in numeric if x is not None]), 4) if numeric_count else None,
            "numeric_median": round(median([x for x in numeric if x is not None]), 4) if numeric_count else None,
            "numeric_stddev": round(pstdev([x for x in numeric if x is not None]), 4) if numeric_count else None,
            "top_values": [{"value": value, "count": count} for value, count in Counter(nonempty).most_common(5)],
        })
    serialized = [json.dumps(row, sort_keys=True, ensure_ascii=False) for row in records]
    duplicate_count = len(serialized) - len(set(serialized))
    return {"row_count": len(records), "column_count": len(columns),
            "duplicate_rows": duplicate_count, "columns": profile}


def suggest_supply_chain_columns(records: list[dict[str, Any]]) -> dict[str, str | None]:
    if not records:
        raise ValueError("No records available")
    aliases = {
        "sku": ("sku", "product_id", "item_code", "product_code", "item"),
        "date": ("date", "order_date", "sales_date", "transaction_date"),
        "quantity": ("quantity", "qty", "units", "sales", "demand"),
        "warehouse": ("warehouse", "location", "site", "store"),
        "unit_price": ("unit_price", "price", "rate", "cost"),
        "supplier": ("supplier", "vendor", "supplier_name"),
    }
    normalized = {re.sub(r"[^a-z0-9]+", "_", key.casefold()).strip("_"): key for key in records[0]}
    result = {}
    for field, candidates in aliases.items():
        result[field] = next((normalized[c] for c in candidates if c in normalized), None)
    return result


def clean_records(records: list[dict[str, Any]], drop_empty_rows: bool = True) -> dict[str, Any]:
    cleaned = []
    removed = 0
    for row in records:
        normalized = {str(k).strip(): (None if v is None or str(v).strip() == "" else str(v).strip())
                      for k, v in row.items()}
        if drop_empty_rows and not any(v is not None for v in normalized.values()):
            removed += 1
        else:
            cleaned.append(normalized)
    return {"records": cleaned, "removed_empty_rows": removed,
            "remaining_rows": len(cleaned)}


def read_xlsx_all(data: bytes) -> dict[str, list[dict[str, Any]]]:
    """Read every worksheet with openpyxl in read-only/data-only mode."""
    if len(data) > MAX_BYTES:
        raise ValueError("Upload exceeds the 8 MiB limit")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(item.file_size for item in archive.infolist()) > 32 * 1024 * 1024:
                raise ValueError("Expanded workbook exceeds the 32 MiB safety limit")
            if any(name.lower().endswith("vbaproject.bin") for name in archive.namelist()):
                raise ValueError("Macro-enabled workbooks are not supported")
            if "xl/workbook.xml" not in archive.namelist():
                raise ValueError("Not a valid XLSX workbook")
        import openpyxl
        workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True, keep_links=False)
    except Exception:
        raise ValueError("Invalid or unsupported XLSX workbook") from None
    result = {}
    try:
        if len(workbook.sheetnames) > 20:
            raise ValueError("Workbook exceeds the 20 worksheet limit")
        for name in workbook.sheetnames:
            sheet = workbook[name]
            rows = []
            for row in sheet.iter_rows(values_only=True):
                rows.append(list(row))
                if len(rows) > MAX_ROWS + 1:
                    raise ValueError("Worksheet exceeds the row limit")
            if rows and any(any(value is not None for value in row) for row in rows):
                result[name[:120]] = _validate_matrix(rows)
        if not result:
            raise ValueError("Workbook contains no non-empty worksheets")
        return result
    finally:
        workbook.close()


def build_xlsx(records: list[dict[str, Any]], sheet_name: str = "SupplyMind") -> bytes:
    """Create a bounded values-only workbook; never writes formulas."""
    if not records or len(records) > MAX_ROWS:
        raise ValueError("Export must contain between 1 and 50,000 rows")
    columns = list(records[0])
    if not columns or len(columns) > MAX_COLUMNS:
        raise ValueError("Export has an invalid column count")
    try:
        import openpyxl
        from openpyxl import Workbook
        workbook = Workbook(write_only=True)
        sheet = workbook.create_sheet(title=re.sub(r"[^A-Za-z0-9 _-]", "", sheet_name)[:31] or "SupplyMind")
        safe_columns=[("'"+str(column) if str(column).startswith(("=","+","-","@","\\t","\\r")) else str(column))[:MAX_CELL_CHARS] for column in columns]
        sheet.append(safe_columns)
        for record in records:
            values = []
            for key in columns:
                value = record.get(key)
                if value is None:
                    values.append(None)
                elif isinstance(value, (int, float, bool)):
                    values.append(value)
                else:
                    text = str(value)[:MAX_CELL_CHARS]
                    values.append("'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text)
            sheet.append(values)
        output = io.BytesIO()
        workbook.save(output)
        workbook.close()
        data = output.getvalue()
        if len(data) > MAX_BYTES:
            raise ValueError("Generated workbook exceeds the 8 MiB export limit")
        return data
    except ValueError:
        raise
    except Exception:
        raise ValueError("Could not generate XLSX export") from None


def join_records(left: list[dict[str, Any]], right: list[dict[str, Any]],
                 left_key: str, right_key: str, how: str = "left") -> dict[str, Any]:
    """Bounded deterministic one-to-many join; duplicate matches are preserved."""
    if how not in {"left","inner"}:
        raise ValueError("Join type must be left or inner")
    if not left or not right or len(left)>MAX_ROWS or len(right)>MAX_ROWS:
        raise ValueError("Both join sheets must contain 1 to 50,000 rows")
    if left_key not in left[0] or right_key not in right[0]:
        raise ValueError("Join key column was not found")
    right_columns=list(right[0])
    index={}
    for row in right:
        key=str(row.get(right_key,"")).strip()
        if key:
            index.setdefault(key,[]).append(row)
    output=[]
    for row in left:
        key=str(row.get(left_key,"")).strip()
        matches=index.get(key,[]) if key else []
        if not matches and how=="left":
            matches=[{column:None for column in right_columns}]
        for match in matches:
            merged=dict(row)
            for column,value in match.items():
                target=column if column not in merged else "right_"+column
                if target in merged:
                    raise ValueError("Join creates duplicate output columns; rename a source column")
                merged[target]=value
            output.append(merged)
            if len(output)>MAX_ROWS:
                raise ValueError("Join result exceeds 50,000 rows")
    return {"join_type":how,"left_key":left_key,"right_key":right_key,
            "left_rows":len(left),"right_rows":len(right),
            "matched_left_rows":sum(1 for row in left if str(row.get(left_key,"")).strip() in index),
            "result_rows":len(output),"records":output}


def pivot_records(records: list[dict[str, Any]], group_by: str,
                  sum_column: str | None = None) -> dict[str, Any]:
    """Create a deterministic grouped count/sum summary without formulas."""
    if not records or len(records)>MAX_ROWS or group_by not in records[0]:
        raise ValueError("Valid records and a group-by column are required")
    if sum_column is not None and sum_column not in records[0]:
        raise ValueError("Sum column was not found")
    groups={}
    for row in records:
        key=str(row.get(group_by) or "(blank)")
        bucket=groups.setdefault(key,{"group":key,"count":0,"sum":0.0})
        bucket["count"]+=1
        if sum_column:
            number=_number(row.get(sum_column))
            if number is not None:bucket["sum"]+=number
    output=[]
    for key in sorted(groups):
        item=groups[key]
        output.append({"group":item["group"],"count":item["count"],
                       "sum":round(item["sum"],4) if sum_column else None})
    return {"group_by":group_by,"sum_column":sum_column,"groups":len(output),"records":output}


SAFE_FORMULA_PATTERNS=(
    re.compile(r"^=(?:SUM|AVERAGE|MIN|MAX|COUNT|COUNTA)\([A-Z]{1,3}[1-9][0-9]*:[A-Z]{1,3}[1-9][0-9]*\)$",re.I),
    re.compile(r"^=ROUND\([A-Z]{1,3}[1-9][0-9]*,[0-6]\)$",re.I),
)


def build_xlsx_with_formulas(records: list[dict[str, Any]],
                             formulas: dict[str, str],
                             sheet_name: str = "SupplyMind") -> bytes:
    """Write explicitly whitelisted Excel formulas; never evaluate them server-side."""
    if not records or len(records)>MAX_ROWS or not formulas or len(formulas)>500:
        raise ValueError("Provide 1 to 50,000 rows and 1 to 500 formulas")
    if len(records[0])>MAX_COLUMNS:
        raise ValueError("Export has too many columns")
    try:
        import openpyxl
        from openpyxl import Workbook
        from openpyxl.utils.cell import coordinate_to_tuple
        workbook=Workbook(write_only=False)
        sheet=workbook.active
        sheet.title=re.sub(r"[^A-Za-z0-9 _-]","",sheet_name)[:31] or "SupplyMind"
        columns=list(records[0])
        safe_columns=[("'"+str(column) if str(column).startswith(("=","+","-","@","\\t","\\r")) else str(column))[:MAX_CELL_CHARS] for column in columns]
        sheet.append(safe_columns)
        for record in records:
            safe_values=[]
            for key in columns:
                value=record.get(key)
                if isinstance(value,str) and value.startswith(("=","+","-","@","\\t","\\r")):
                    value="'"+value[:MAX_CELL_CHARS]
                elif isinstance(value,str):
                    value=value[:MAX_CELL_CHARS]
                safe_values.append(value)
            sheet.append(safe_values)
        max_row=len(records)+1
        target_columns=[]
        for cell in formulas:
            if not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]*",cell or ""):
                raise ValueError("Formula target must be a valid cell coordinate")
            target_columns.append(coordinate_to_tuple(cell)[1])
        max_column=max([len(columns),*target_columns])
        if max_column>MAX_COLUMNS:
            raise ValueError("Formula export exceeds the 250-column limit")
        for column in range(len(columns)+1,max_column+1):
            sheet.cell(1,column).value="Calculated "+str(column)
        for cell,formula in formulas.items():
            if not isinstance(formula,str):
                raise ValueError("Formula target must be a valid cell coordinate")
            row,column=coordinate_to_tuple(cell)
            if row<2 or row>max_row or column>max_column:
                raise ValueError("Formula target must be inside the exported data range")
            if not any(pattern.fullmatch(formula) for pattern in SAFE_FORMULA_PATTERNS):
                raise ValueError("Only SUM, AVERAGE, MIN, MAX, COUNT, COUNTA and ROUND formulas over cell ranges are allowed")
            refs=re.findall(r"[A-Z]{1,3}[1-9][0-9]*",formula.upper())
            for ref in refs:
                ref_row,ref_column=coordinate_to_tuple(ref)
                if ref_row>max_row or ref_column>max_column:
                    raise ValueError("Formula references must stay inside the exported data range")
            sheet[cell]=formula
        workbook.calculation.fullCalcOnLoad=True
        workbook.calculation.forceFullCalc=True
        output=io.BytesIO()
        workbook.save(output)
        workbook.close()
        data=output.getvalue()
        if len(data)>MAX_BYTES:
            raise ValueError("Generated workbook exceeds the 8 MiB export limit")
        return data
    except ValueError:
        raise
    except Exception:
        raise ValueError("Could not generate formula workbook") from None
