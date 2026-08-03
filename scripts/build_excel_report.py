"""Executive Excel workbook: the same headline findings as the HTML dashboard, in a format a
business stakeholder can filter, sort, and forward without opening a browser or a Python environment."""
from __future__ import annotations

import logging
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dashboard" / "data"
OUTPUT = ROOT / "dashboard" / "Walmart_Executive_Report.xlsx"

# Fixed, not datetime.now(): openpyxl stamps created/modified on every save, which would otherwise
# make the workbook differ byte-for-byte between reproducible pipeline runs with identical data.
BUILD_TIMESTAMP = datetime(2026, 1, 1, tzinfo=timezone.utc)

HEADER_FILL = PatternFill(start_color="0B1D33", end_color="0B1D33", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)
GOOD_FILL = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
BAD_FILL = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
MAX_COLUMN_WIDTH = 40

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

DATA_SHEETS = [
    ("Holiday Impact by Store", "holiday_impact.csv"),
    ("Store Segmentation", "store_segmentation.csv"),
    ("Statistical Tests", "statistical_tests.csv"),
    ("Power Analysis", "power_analysis.csv"),
    ("Forecast Metrics", "forecast_metrics.csv"),
]

# Highlight a boolean-flag column per sheet so a non-technical reader can scan pass/fail at a glance.
FLAG_COLUMNS = {
    "Statistical Tests": "significant_bonferroni_05",
    "Power Analysis": "adequately_powered",
}

EXECUTIVE_SUMMARY = pd.DataFrame([
    {"Finding": "Overall flagged-week lift", "Result": "7.84%",
     "Interpretation": "95% CI 2.08%-13.67%; a positive association, not a proven causal effect"},
    {"Finding": "Store-level evidence", "Result": "7 / 45 nominal screens",
     "Interpretation": "0 / 45 survive Bonferroni or FDR correction across 45 simultaneous tests"},
    {"Finding": "Strongest descriptive store", "Result": "Store 7: 19.44% lift",
     "Interpretation": "Recommended controlled-pilot candidate, not an automatic rollout"},
    {"Finding": "Pilot power check", "Result": "16 weeks needed vs. 10 available",
     "Interpretation": "Explains why the Store 7 result did not survive correction"},
    {"Finding": "Aggregate forecast accuracy", "Result": "1.87% MAPE",
     "Interpretation": "Feature OLS beats seasonal naive (2.24%) on a 20-week holdout"},
])


def _style_sheet(ws: Worksheet, df: pd.DataFrame) -> None:
    for col_idx, column in enumerate(df.columns, start=1):
        header_cell = ws.cell(row=1, column=col_idx)
        header_cell.fill = HEADER_FILL
        header_cell.font = HEADER_FONT
        header_cell.alignment = Alignment(horizontal="center")
        content_width = df[column].astype(str).map(len).max() if len(df) else 0
        ws.column_dimensions[get_column_letter(col_idx)].width = min(
            max(len(str(column)), content_width) + 2, MAX_COLUMN_WIDTH)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def _highlight_flag_column(ws: Worksheet, df: pd.DataFrame, column_name: str) -> None:
    col_idx = df.columns.get_loc(column_name) + 1
    for row_idx, value in enumerate(df[column_name], start=2):
        ws.cell(row=row_idx, column=col_idx).fill = GOOD_FILL if bool(value) else BAD_FILL


def _freeze_zip_entry_timestamps(path: Path, date_time: tuple[int, int, int, int, int, int],
                                  iso_timestamp: str) -> None:
    """xlsx is a zip archive; each internal entry carries its own last-modified timestamp
    independent of the workbook's created/modified XML properties -- and openpyxl's own save() call
    re-stamps docProps/core.xml's <dcterms:modified> to datetime.now() regardless of what was set
    beforehand. Rewriting every entry's date_time and patching that one XML value is what makes two
    pipeline runs with identical data produce a byte-identical file.
    """
    with zipfile.ZipFile(path, "r") as zin:
        entries = [(info, zin.read(info.filename)) for info in zin.infolist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout:
        for info, data in entries:
            info.date_time = date_time
            if info.filename == "docProps/core.xml":
                data = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*(</dcterms:(?:created|modified)>)",
                               lambda m: m.group(1) + iso_timestamp.encode() + m.group(2), data)
            zout.writestr(info, data)


def main() -> None:
    try:
        frames = {"Executive Summary": EXECUTIVE_SUMMARY}
        for sheet_name, filename in DATA_SHEETS:
            path = DATA / filename
            if not path.exists():
                raise FileNotFoundError(f"Missing pipeline output: {path}. Run the pipeline before this script.")
            frames[sheet_name] = pd.read_csv(path)

        with pd.ExcelWriter(OUTPUT, engine="openpyxl") as writer:
            for sheet_name, df in frames.items():
                df.to_excel(writer, sheet_name=sheet_name, index=False)
            for sheet_name, df in frames.items():
                _style_sheet(writer.sheets[sheet_name], df)
            for sheet_name, column_name in FLAG_COLUMNS.items():
                _highlight_flag_column(writer.sheets[sheet_name], frames[sheet_name], column_name)
            writer.book.properties.created = BUILD_TIMESTAMP
            writer.book.properties.modified = BUILD_TIMESTAMP

        _freeze_zip_entry_timestamps(OUTPUT, (2026, 1, 1, 0, 0, 0), "2026-01-01T00:00:00Z")
        logging.info("Built executive Excel workbook (%d sheets) -> %s", len(frames), OUTPUT)
    except Exception as exc:
        logging.error("Excel workbook build failed: %s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
