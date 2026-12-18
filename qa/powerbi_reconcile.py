"""Reconcile the Power BI dashboard numbers against the CSV.

Re-implements the Power Query steps and DAX measures from powerbi/ in pandas and asserts the
headline figures, so the numbers shown in Power BI Desktop can be checked line by line.

Run:  python qa/powerbi_reconcile.py
"""
from pathlib import Path
import re
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TMDL = ROOT / "powerbi" / "WalmartHolidaySales.SemanticModel" / "definition" / "tables" / "Walmart.tmdl"

# --- Power Query replica -------------------------------------------------------------------
df = pd.read_csv(ROOT / "data" / "Walmart.csv")
df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y")  # Date.FromText(..., "dd-MM-yyyy")
df["Year"] = df["Date"].dt.year
df["Month"] = df["Date"].dt.month
df["Month Name"] = df["Date"].dt.month_name()
df["Week Type"] = df["Holiday_Flag"].map({1: "Holiday"}).fillna("Regular")
HOLIDAY_BY_MONTH = {2: "Super Bowl", 9: "Labor Day", 11: "Thanksgiving", 12: "Week after Christmas"}
df["Holiday Name"] = [
    "None" if flag != 1 else HOLIDAY_BY_MONTH.get(month, "Other holiday")
    for flag, month in zip(df["Holiday_Flag"], df["Month"])
]


# --- DAX replica ---------------------------------------------------------------------------
def total_sales(d):
    return d["Weekly_Sales"].sum()                                    # SUM ( Weekly_Sales )


def avg_weekly_sales(d):
    return d["Weekly_Sales"].mean()                                   # AVERAGE ( Weekly_Sales )


def holiday_avg(d):
    return avg_weekly_sales(d[d["Week Type"] == "Holiday"])           # CALCULATE ( ..., Week Type = "Holiday" )


def regular_avg(d):
    return avg_weekly_sales(d[d["Week Type"] == "Regular"])           # CALCULATE ( ..., Week Type = "Regular" )


def holiday_lift(d):
    return (holiday_avg(d) - regular_avg(d)) / regular_avg(d)         # DIVIDE ( Holiday Avg - Regular Avg, Regular Avg )


def number_of_stores(d):
    return d["Store"].nunique()                                       # DISTINCTCOUNT ( Store )


checks = []


def check(label, actual, expected, tol):
    ok = abs(actual - expected) <= tol
    checks.append(ok)
    print(f"{'OK  ' if ok else 'FAIL'} {label}: {actual:,.4f}  (expected {expected:,.4f} +/- {tol})")


print("== Page 1 cards (no slicers) ==")
check("Total Sales ($B)", total_sales(df) / 1e9, 6.74, 0.005)
check("Avg Weekly Sales ($M)", avg_weekly_sales(df) / 1e6, 1.05, 0.005)
check("Holiday Lift (%)", holiday_lift(df) * 100, 7.84, 0.005)
check("Number of Stores", number_of_stores(df), 45, 0)

print("\n== Page 2 ==")
by_holiday = {n: holiday_avg(g) for n, g in df[df["Week Type"] == "Holiday"].groupby("Holiday Name")}
for name, value in sorted(by_holiday.items(), key=lambda kv: -kv[1]):
    print(f"     {name:<22} {value:>14,.0f}")
check("Thanksgiving avg ($M)", by_holiday["Thanksgiving"] / 1e6, 1.47, 0.005)
check("Regular-week avg ($M)", regular_avg(df) / 1e6, 1.04, 0.005)
checks.append("Other holiday" not in by_holiday)
print(f"{'OK  ' if checks[-1] else 'FAIL'} every flagged week has a holiday name: {sorted(by_holiday)}")

print("\n== Avg weekly sales by month ($, per store-week) ==")
by_month = df.groupby(["Month", "Month Name"])["Weekly_Sales"].mean()
for (_, name), value in by_month.items():
    print(f"     {name:<10} {value:>14,.0f}")

print("\n== Top 10 stores by total sales ==")
for store, value in df.groupby("Store")["Weekly_Sales"].sum().nlargest(10).items():
    print(f"     Store {store:<3} {value:>16,.0f}")

print("\n== Model file ==")
tmdl = TMDL.read_text(encoding="utf-8")
required = ["Total Sales", "Avg Weekly Sales", "Holiday Avg", "Regular Avg", "Holiday Lift %", "Number of Stores"]
for measure in required:
    present = f"measure '{measure}' =" in tmdl
    checks.append(present)
    print(f"{'OK  ' if present else 'FAIL'} measure defined: {measure}")
yoy = re.search(r"year.?over.?year|SAMEPERIODLASTYEAR|DATEADD|PARALLELPERIOD", tmdl, flags=re.I) is not None
checks.append(not yoy)
print(f"{'OK  ' if not yoy else 'FAIL'} no year-over-year measure (2010 and 2012 are partial years)")

print(f"\n{sum(map(bool, checks))}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
