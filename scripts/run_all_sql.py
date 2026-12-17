"""Run the SQL analyses against the SQLite database and export each result as CSV."""
from __future__ import annotations

import csv
import logging
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "walmart_project.db"
SQL_DIR = ROOT / "sql"
EXPORT_DIR = ROOT / "dashboard" / "data"

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# (SQL file, exported CSV)
ANALYSES = [
    ("01_holiday_impact.sql", "holiday_impact.csv"),
    ("02_economic_sensitivity.sql", "economic_sensitivity.csv"),
    ("03_store_segmentation.sql", "store_segmentation.csv"),
    ("05_holiday_type_breakdown.sql", "holiday_type_breakdown.csv"),
]
# (view created by 04_views.sql, exported CSV)
VIEWS = [
    ("vw_weekly_kpi", "weekly_kpi.csv"),
    ("vw_store_segmentation", "store_segmentation_view.csv"),
]


def export(cursor: sqlite3.Cursor, filename: str) -> int:
    columns = [col[0] for col in cursor.description]
    rows = cursor.fetchall()
    with (EXPORT_DIR / filename).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)
    return len(rows)


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"{DB} not found; run scripts/build_db.py first")
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as conn:
        cur = conn.cursor()
        for sql_file, csv_name in ANALYSES:
            if sql_file.startswith("05"):
                # The governed reporting views are created between analysis 03 and 05.
                cur.executescript((SQL_DIR / "04_views.sql").read_text(encoding="utf-8"))
                logging.info("Created reporting views (04_views.sql)")
            cur.execute((SQL_DIR / sql_file).read_text(encoding="utf-8"))
            logging.info("%s -> %s (%d rows)", sql_file, csv_name, export(cur, csv_name))
        for view, csv_name in VIEWS:
            cur.execute(f"SELECT * FROM {view}")
            logging.info("%s -> %s (%d rows)", view, csv_name, export(cur, csv_name))
    conn.close()


if __name__ == "__main__":
    main()
