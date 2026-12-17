"""Cross-platform, one-command project pipeline: data -> SQL -> analysis -> dashboard/reports -> tests."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    ["scripts/build_db.py"],
    ["scripts/run_all_sql.py"],
    ["analysis/statistical_tests.py"],
    ["analysis/forecast.py"],
    ["analysis/causal_pilot_design.py"],
    ["scripts/build_dashboard.py"],
    ["scripts/build_one_pager.py"],
    ["scripts/build_excel_report.py"],
    ["-m", "pytest", "-q"],
]


def main() -> None:
    for step in STEPS:
        print(f"\n>>> python {' '.join(step)}", flush=True)
        subprocess.run([sys.executable, *step], cwd=ROOT, check=True)
    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
