"""Validate Walmart.csv and load it into a local SQLite database."""
from __future__ import annotations

import csv
import logging
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SOURCE = DATA_DIR / "Walmart.csv"
DB = DATA_DIR / "walmart_project.db"
REQUIRED = {"Store", "Date", "Weekly_Sales", "Holiday_Flag", "Temperature", "Fuel_Price", "CPI", "Unemployment"}

SCHEMA = """
DROP TABLE IF EXISTS sales;
CREATE TABLE sales (
    store_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    week_of_year INTEGER,
    year INTEGER,
    weekly_sales REAL NOT NULL,
    holiday_flag INTEGER NOT NULL CHECK (holiday_flag IN (0, 1)),
    temperature REAL,
    fuel_price REAL,
    cpi REAL,
    unemployment REAL
);
"""

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def read_rows() -> list[tuple]:
    rows = []
    with SOURCE.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{SOURCE.name} is missing columns: {sorted(missing)}")
        for line, row in enumerate(reader, start=2):
            try:
                day = datetime.strptime(row["Date"], "%d-%m-%Y")
                rows.append((
                    int(row["Store"]), day.strftime("%Y-%m-%d"), day.isocalendar()[1], day.year,
                    float(row["Weekly_Sales"]), int(row["Holiday_Flag"]),
                    float(row["Temperature"]), float(row["Fuel_Price"]),
                    float(row["CPI"]), float(row["Unemployment"]),
                ))
            except (KeyError, ValueError) as exc:
                raise ValueError(f"Malformed {SOURCE.name} row {line}: {exc}") from exc
    return rows


def main() -> None:
    rows = read_rows()
    with sqlite3.connect(DB) as conn:
        conn.executescript(SCHEMA)
        conn.executemany("INSERT INTO sales VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        conn.execute("CREATE INDEX idx_store ON sales(store_id)")
        conn.execute("CREATE INDEX idx_date ON sales(date)")
    conn.close()
    logging.info("Loaded %d rows -> %s", len(rows), DB.name)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        logging.error("Database build failed: %s", exc)
        raise SystemExit(1) from exc
