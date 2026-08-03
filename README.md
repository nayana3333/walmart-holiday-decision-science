<div align="center">

# Walmart Holiday Sales Decision Science

### From 6,435 store-weeks to an evidence-qualified retail decision

[![Python 3.13](https://img.shields.io/badge/Python-3.13-0B1D33?logo=python&logoColor=white)](https://www.python.org/)
[![SQL](https://img.shields.io/badge/SQL-SQLite-0E7C7B?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/tests-19%20passing-0E7C7B)](tests/test_pipeline.py)
[![License: MIT](https://img.shields.io/badge/license-MIT-51606F)](LICENSE)
[![Forecast MAPE](https://img.shields.io/badge/aggregate%20MAPE-1.87%25-C97F0A)](dashboard/data/forecast_metrics.csv)
[![Source](https://img.shields.io/badge/source-Kaggle%20Walmart-51606F)](data/Walmart.csv)

**Python | SQL | Statistical inference | Robust regression | Forecasting | Automated QA | Chart.js**

[Explore the dashboard](dashboard/Walmart_Dashboard.html) ·
[Read the decision brief](docs/ONE_PAGER.pdf) ·
[Review the methodology](docs/METHODOLOGY.md) ·
[Inspect QA evidence](docs/QA_NOTES.md) ·
[Read the pilot design](docs/PILOT_DESIGN.md)

</div>

![Verified project overview](docs/assets/project-overview.svg)

> [!IMPORTANT]
> This dataset has no product price, markdown amount, margin, inventory, or SKU fields. The project estimates **holiday-week sales associations**, not price elasticity or causal markdown ROI.

## The decision

Walmart planners need to know where holiday-period demand is strong enough to justify a controlled commercial test, without confusing noisy historical correlations with proven markdown impact.

This project turns a small observational dataset into a governed decision workflow:

```mermaid
flowchart LR
    A["Walmart.csv<br/>6,435 store-weeks"] --> B["SQLite + SQL<br/>quality and reporting layer"]
    B --> C["Statistical validation<br/>tests, bootstrap CIs, OLS"]
    C --> D["Forecast evaluation<br/>20-week time holdout"]
    B --> G["Pilot design<br/>matched controls, power analysis"]
    D --> E["Decision dashboard<br/>6 analytical views"]
    E --> F["Controlled pilot<br/>Store 7, not auto-rollout"]
    G --> F
```

## Executive findings

| Finding | Verified result | Decision interpretation |
|---|---:|---|
| Overall flagged-week lift | **7.84%** | Positive association; 95% CI **2.08% to 13.67%**, Mann-Whitney p=0.0259 |
| Store-level evidence | **7 / 45 nominal screens** | Exploratory only; **0 / 45** survive Bonferroni or FDR correction |
| Strongest descriptive store | **Store 7: 19.44% lift** | Candidate for a controlled pilot, not an automatic rollout |
| Aggregate forecast | **1.87% MAPE** | Feature OLS beats seasonal naive at 2.24% on the final 20 weeks |
| Model wins across scopes | **OLS 24 / Naive 22** | Complexity is not universally better; retain a store-specific baseline |
| Data-quality finding | **December flag is post-Christmas** | The two flagged weeks average 7.7% below regular weeks and should not be labelled Christmas demand |

## Why this is a decision-science project

The work goes beyond descriptive charts by connecting each technical step to a business decision and an evidence threshold.

| Capability | Implementation | Business value |
|---|---|---|
| Data engineering | Validated CSV-to-SQLite load, indexes, reporting views, clear failures | Reproducible and auditable analytical base |
| SQL analytics | CTEs, window ranking, quartiles, segmentation, governed views | Store-level prioritization and reusable BI outputs |
| Statistical inference | Normality diagnostics, Welch/Mann-Whitney selection, 5,000-draw bootstrap CIs | Quantifies uncertainty instead of reporting lift alone |
| Multiplicity control | Bonferroni and Benjamini-Hochberg FDR across 45 tests | Prevents nominal false positives from becoming rollout claims |
| Regression | Store-level HC3-robust OLS and pooled store fixed effects | Measures conditional macro associations with fit diagnostics |
| Forecasting | Seasonal-naive baseline versus feature OLS | Tests whether complexity improves future-period accuracy |
| Model evaluation | Chronological 20-week holdout, MAPE and RMSE | Avoids shuffled time-series validation and benchmark-free claims |
| Causal pilot design | Matched-control selection, parallel-trends placebo check, retrospective DiD, power analysis | Makes the "controlled pilot" recommendation testable instead of asserted |
| Communication | Six-tab dashboard and one-page decision brief | Translates uncertainty into an executive recommendation |
| Engineering QA | Independent recomputation, DOM/data contracts, fresh-clone test | Makes every headline claim traceable and repeatable |

## Dashboard walkthrough

The generated dashboard is a self-contained offline HTML file using the repository's bundled Chart.js asset.

| View | What it answers |
|---|---|
| **Executive KPI** | What happened across all 45 stores and 143 weeks? |
| **Holiday Impact** | Which stores show lift, and how uncertain is it? |
| **Holiday Type Breakdown** | How do the four competition-defined weeks differ? |
| **Economic Sensitivity** | Which conditional macro associations are detectable, and how well do models fit? |
| **Forecast & Model Evaluation** | Which model wins on unseen future weeks for each store and aggregate? |
| **Store Recommendations** | Where is a pilot justified, directional, or unsupported? |

## Statistical honesty

The strongest feature of this project is not a larger claim; it is a better-calibrated one.

- The overall comparison contains 450 holiday rows and 5,985 regular rows, but only **10 distinct holiday calendar weeks**.
- Each store has only 10 flagged observations versus 133 regular observations.
- Eight stores have unadjusted p<0.05; seven also have a positive bootstrap interval.
- After correcting 45 simultaneous store tests, **none survives Bonferroni or FDR control**.
- Store 7 remains useful as the highest-priority **experiment candidate**, not as a confirmed causal winner.

That distinction is carried consistently through the CSV outputs, dashboard labels, methodology, QA notes, and executive brief.

## Forecast design

Two models are evaluated on the same final 20 weeks (2012-06-15 to 2012-10-26):

1. **Seasonal naive:** sales from 52 weeks earlier.
2. **Feature OLS:** lag-52 sales, holiday flag, fuel price, CPI, unemployment, and trend.

No random shuffle is used. The seasonal baseline is retained even when OLS wins because it is transparent, difficult to overfit, and competitive across 22 of 46 scopes.

> [!NOTE]
> Feature OLS uses observed macro values in the historical holdout. A live deployment would require macro forecasts or scenarios.

## Causal pilot design

The README and methodology recommend a controlled pilot at Store 7 with matched comparison stores. `analysis/causal_pilot_design.py` makes that concrete instead of leaving it as a stated intention:

| Step | Result |
|---|---|
| Matched controls | Top 5 of 44 stores by trend correlation + sales-level similarity: Stores 16, 9, 29, 15, 25 |
| Parallel-trends check | 42 / 45 checks (5 controls x 9 eligible holiday events) hold at p >= 0.05; 3 fail, concentrated on the weakest-matched control (Store 25) |
| Placebo DiD | Retrospective estimate using historical holiday flags as a stand-in event: not significant (p = 0.38) -- the correct result, since this is a diagnostic, not a real pilot outcome |
| Power analysis | Detecting Store 7's observed 19.44% lift at 80% power needs ~16 flagged weeks; the data has 10 -- quantifying why no store survives multiple-comparison correction |

> [!IMPORTANT]
> The placebo DiD is a diagnostic on historical data, not a pilot result. No markdown intervention exists in this dataset. See [docs/PILOT_DESIGN.md](docs/PILOT_DESIGN.md) for the full method and caveats.

## Executive Excel workbook

Not every stakeholder wants to open a Python environment or an HTML file. `scripts/build_excel_report.py` regenerates [dashboard/Walmart_Executive_Report.xlsx](dashboard/Walmart_Executive_Report.xlsx) alongside the dashboard: an Executive Summary sheet plus five data sheets (holiday impact, store segmentation, statistical tests, power analysis, forecast metrics), each with a styled header row, frozen header, autofilter, and conditional highlighting on the significance/power-adequacy flags -- built the way a business analyst would hand off a tracker, not just a data dump.

## Run it yourself

### Requirements

- Python 3.13
- No external database server
- No web server for the dashboard

### Two-command setup

```bash
python -m pip install -r requirements.txt
python scripts/run_pipeline.py
```

Then open:

```text
dashboard/Walmart_Dashboard.html
```

On macOS/Linux, the wrapper is also available:

```bash
sh scripts/run_pipeline.sh
```

### What the pipeline rebuilds

```text
CSV validation and SQLite load
  -> SQL analyses and reporting views
  -> statistical tests and robust regressions
  -> forecast predictions and evaluation metrics
  -> causal pilot design: matched controls, parallel trends, placebo DiD, power analysis
  -> dashboard data and offline HTML
  -> print-ready one-page PDF
  -> formatted Excel executive workbook
  -> complete pytest suite
```

Expected final output:

```text
...................                                                     [100%]
19 passed
Pipeline completed successfully.
```

## Repository structure

```text
walmart-holiday-decision-science/
├── analysis/              # Statistical inference, regression, forecasting and pilot design
├── dashboard/             # Generated offline dashboard and governed CSV outputs
├── data/                  # Kaggle source CSV; SQLite DB is regenerated and ignored
├── docs/                  # Methodology, QA notes, pilot design and one-page hiring brief
├── qa/                    # Independent result and presentation-contract checks
├── scripts/               # Load, orchestration, dashboard and PDF builders
├── sql/                   # CTE/window analyses and reporting views
├── tests/                 # Pipeline regression tests
├── requirements.txt       # Python 3.13-compatible pinned dependencies
└── README.md
```

## Reproducibility and QA

The project has been verified in a fresh Python 3.13 environment and a clean local clone with no prebuilt SQLite database.

Automated checks cover:

- 6,435-row database load
- Non-null key columns and expected schema types
- Exactly 10 distinct flagged holiday weeks
- SQL lift recomputation from raw data
- Independent 7.839713% lift and 2.079147%-13.666078% bootstrap interval
- Statistical, regression, and forecast artifact contracts
- Six dashboard tabs, seven chart canvases, and five populated table targets
- Independent presentation-data and headline contracts
- Bootstrap CI and test-selection logic verified against synthetic data with a known injected lift
- Matched-control ranking, parallel-trends windows, and power-analysis monotonicity for the pilot design

See [docs/QA_NOTES.md](docs/QA_NOTES.md) for the full evidence trail.

## Business recommendation

Run a controlled holiday-markdown pilot at Store 7 with:

- matched comparison stores;
- predefined margin-aware success metrics;
- inventory and stockout monitoring;
- pre/post analysis with an explicit causal design;
- seasonal naive retained as the forecast governance baseline.

The next data investment should add SKU-level price, units, markdown depth, margin, inventory, and control-group information. Only then can the analysis estimate true markdown ROI or price elasticity.

## Portfolio artifacts

- [Interactive offline dashboard](dashboard/Walmart_Dashboard.html)
- [Executive one-page PDF](docs/ONE_PAGER.pdf)
- [Technical methodology](docs/METHODOLOGY.md)
- [Quality-assurance notes](docs/QA_NOTES.md)
- [Causal pilot design](docs/PILOT_DESIGN.md)
- [Executive Excel workbook](dashboard/Walmart_Executive_Report.xlsx)
- [Forecast evaluation data](dashboard/data/forecast_metrics.csv)
- [Statistical test data](dashboard/data/statistical_tests.csv)
- [Matched-control and power-analysis data](dashboard/data/causal_pilot_design.csv)

## Technology

`Python` · `Pandas` · `SciPy` · `Statsmodels` · `SQL` · `SQLite` · `Pytest` · `HTML` · `CSS` · `JavaScript` · `Chart.js` · `ReportLab` · `openpyxl` · `Excel` · `GitHub Actions`

---

<div align="center">
Built as a decision-science portfolio project: rigorous enough to defend technically, clear enough to present to a client, and honest enough to distinguish evidence from ambition.
</div>
