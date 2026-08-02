from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "dashboard" / "Walmart_Executive_Report.xlsx"

EXPECTED_SHEETS = [
    "Executive Summary", "Holiday Impact by Store", "Store Segmentation",
    "Statistical Tests", "Power Analysis", "Forecast Metrics",
]


def test_workbook_exists_and_has_expected_sheets():
    assert WORKBOOK.exists() and WORKBOOK.stat().st_size > 1000
    wb = openpyxl.load_workbook(WORKBOOK)
    assert wb.sheetnames == EXPECTED_SHEETS


def test_each_sheet_has_a_styled_header_and_data_rows():
    wb = openpyxl.load_workbook(WORKBOOK)
    for name in EXPECTED_SHEETS:
        ws = wb[name]
        assert ws.max_row > 1, f"{name} has no data rows"
        header_cell = ws["A1"]
        assert header_cell.font.bold
        assert ws.freeze_panes == "A2"


def test_flagged_sheets_have_conditional_highlighting():
    wb = openpyxl.load_workbook(WORKBOOK)
    flag_columns = {"Statistical Tests": "significant_bonferroni_05", "Power Analysis": "adequately_powered"}
    for name, flag_column in flag_columns.items():
        ws = wb[name]
        headers = [cell.value for cell in ws[1]]
        col_idx = headers.index(flag_column) + 1
        fills = {ws.cell(row=r, column=col_idx).fill.fgColor.rgb for r in range(2, ws.max_row + 1)}
        assert fills & {"00C6EFCE", "00FFC7CE"}
