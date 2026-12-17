"""Assemble the self-contained dashboard HTML.

Reads the governed CSV outputs in ``dashboard/data``, coerces them to typed JSON, and inlines that
JSON together with Chart.js and the web fonts into ``frontend/template.html``. The result is a single
file that works offline, from ``file://``, and on any static host (for example GitHub Pages).
"""
from __future__ import annotations

import base64
import csv
import json
import logging
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "dashboard" / "data"
FRONTEND = ROOT / "frontend"
OUTPUT = ROOT / "dashboard" / "Walmart_Dashboard.html"

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# dataset key in the page -> (CSV file, columns the page does not need and that are dropped to keep the file small)
DATASETS: dict[str, tuple[str, set[str]]] = {
    "weekly_kpi": ("weekly_kpi.csv", set()),
    "holiday_impact": ("holiday_impact.csv", set()),
    "holiday_type_breakdown": ("holiday_type_breakdown.csv", set()),
    "store_segmentation": ("store_segmentation.csv", set()),
    "statistical_tests": ("statistical_tests.csv", {"caveat", "normality_p_holiday", "normality_p_regular", "statistic"}),
    "regression_results": ("regression_results.csv", set()),
    "forecast_predictions": ("forecast_predictions.csv", set()),
    "forecast_metrics": ("forecast_metrics.csv", {"interpretation"}),
    "pilot_controls": ("causal_pilot_design.csv", set()),
    "pilot_parallel_trends": ("parallel_trends_check.csv", set()),
    "pilot_did": ("placebo_diff_in_diff.csv", {"caveat"}),
    "pilot_power": ("power_analysis.csv", set()),
}

FONTS = {
    "__FONT_PLEX_SANS_400__": "ibm-plex-sans-latin-400-normal.woff2",
    "__FONT_PLEX_SANS_600__": "ibm-plex-sans-latin-600-normal.woff2",
    "__FONT_PLEX_MONO_400__": "ibm-plex-mono-latin-400-normal.woff2",
    "__FONT_PLEX_MONO_600__": "ibm-plex-mono-latin-600-normal.woff2",
    "__FONT_ZILLA_600__": "zilla-slab-latin-600-normal.woff2",
}


def coerce(value: str):
    """CSV text -> int / float / bool / None / str, so the page never has to parse strings."""
    if value == "":
        return None
    if value in ("True", "False"):
        return value == "True"
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value


def load_dataset(filename: str, drop: set[str]) -> list[dict]:
    path = DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing; run scripts/run_pipeline.py first")
    with path.open(encoding="utf-8", newline="") as handle:
        rows = [{k: coerce(v) for k, v in row.items() if k not in drop} for row in csv.DictReader(handle)]
    if not rows:
        raise ValueError(f"{filename} is empty")
    return rows


def font_data_uri(filename: str) -> str:
    return "data:font/woff2;base64," + base64.b64encode((FRONTEND / "fonts" / filename).read_bytes()).decode("ascii")


def main() -> None:
    data = {key: load_dataset(*spec) for key, spec in DATASETS.items()}
    # "</" inside inline JSON could terminate the <script> element early.
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")

    html = (FRONTEND / "template.html").read_text(encoding="utf-8")
    chartjs = (FRONTEND / "vendor" / "chart.umd.js").read_text(encoding="utf-8")
    chartjs = re.sub(r"^//# sourceMappingURL=.*$", "", chartjs, flags=re.M)  # the .map file is not shipped
    for placeholder, filename in FONTS.items():
        html = html.replace(placeholder, font_data_uri(filename))
    html = html.replace("__DASHBOARD_DATA__", payload).replace("__CHARTJS_INLINE__", chartjs)

    leftover = [token for token in ("__DASHBOARD_DATA__", "__CHARTJS_INLINE__", *FONTS) if token in html]
    if leftover:
        raise RuntimeError(f"Unreplaced template placeholders: {leftover}")

    OUTPUT.write_text(html, encoding="utf-8", newline="\n")
    logging.info("Built %s (%d bytes)", OUTPUT.relative_to(ROOT), len(html.encode("utf-8")))


if __name__ == "__main__":
    main()
