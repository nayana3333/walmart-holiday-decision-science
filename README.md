<div align="center">

# Walmart Holiday Sales Decision Science

### From 6,435 store-weeks to an evidence-qualified retail decision

[![CI](https://github.com/nayana3333/walmart-holiday-decision-science/actions/workflows/ci.yml/badge.svg)](https://github.com/nayana3333/walmart-holiday-decision-science/actions/workflows/ci.yml)

[**Live dashboard**](https://nayana3333.github.io/walmart-holiday-decision-science/) ·
[Offline copy](dashboard/Walmart_Dashboard.html) ·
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
    D --> E["Decision dashboard<br/>7 analytical views"]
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

## Method

- **Data layer** -- CSV validated and loaded into SQLite with explicit schema checks and indexes; five SQL files (CTEs, window ranking, quartile segmentation) build the reporting layer, exposed as two governed views.
- **Statistical testing** -- per-store and overall, a Shapiro-Wilk normality check selects between a Welch t-test and a Mann-Whitney U test; lift confidence intervals come from 5,000-draw bootstrap resampling; all 45 store-level p-values are corrected for multiple comparisons with both Bonferroni and Benjamini-Hochberg.
- **Regression** -- store-level and pooled HC3-robust OLS (heteroskedasticity-consistent standard errors), the pooled model adding store fixed effects.
- **Forecasting** -- a seasonal-naive baseline against a feature OLS model, scored on a strict chronological 20-week holdout (never shuffled) with MAPE and RMSE.
- **Causal pilot design** -- matched-control selection, a parallel-trends placebo check across nine historical holiday events, an illustrative retrospective difference-in-differences, and a power analysis quantifying the sample size a real pilot would need.
- **Reproducibility** -- independent recomputation scripts that don't import the project's own code, 34 pytest tests (19 pipeline and statistics checks plus 15 real-browser dashboard tests), and a GitHub Actions workflow that rebuilds everything from a clean clone, tests it, and deploys the dashboard to GitHub Pages on every push to `main`.

## Dashboard walkthrough

The dashboard is a single self-contained HTML file: Chart.js, fonts and data are inlined, so it works offline, from `file://`, and on any static host. It is published at **https://nayana3333.github.io/walmart-holiday-decision-science/**. Every view is keyboard accessible, deep-linkable (for example `#pilot`), and responsive down to phone width.

| View | What it answers |
|---|---|
| **Executive KPI** | What happened across all 45 stores and 143 weeks, and what is the decision summary? |
| **Holiday Impact** | Which stores show lift, how uncertain is it, and which survive multiple-testing correction? |
| **Holiday Types** | How do the four competition-defined weeks differ? |
| **Economic Sensitivity** | Which conditional macro associations (selectable term) are detectable, and how well do models fit? |
| **Forecast & Models** | Which model wins on unseen future weeks for each store and the aggregate? |
| **Store Recommendations** | Where is a pilot justified, directional, or unsupported? Filter, search, sort and export CSV. |
| **Pilot Design** | Which matched controls, how well do parallel trends hold, and how many flagged weeks would a real pilot need? |

## Statistical honesty

The strongest feature of this project is not a larger claim; it is a better-calibrated one.

- The overall comparison contains 450 holiday rows and 5,985 regular rows, but only **10 distinct holiday calendar weeks**.
- Each store has only 10 flagged observations versus 133 regular observations.
- Eight stores have unadjusted p<0.05; seven also have a positive bootstrap interval.
- After correcting 45 simultaneous store tests, **none survives Bonferroni or FDR control**.
- Store 7 remains useful as the highest-priority **experiment candidate**, not as a confirmed causal winner.

That distinction is carried consistently through the CSV outputs, dashboard labels, methodology, QA notes, and executive brief. Full test results: [dashboard/data/statistical_tests.csv](dashboard/data/statistical_tests.csv).

## Forecast design

Two models are evaluated on the same final 20 weeks (2012-06-15 to 2012-10-26):

1. **Seasonal naive:** sales from 52 weeks earlier.
2. **Feature OLS:** lag-52 sales, holiday flag, fuel price, CPI, unemployment, and trend.

No random shuffle is used. The seasonal baseline is retained even when OLS wins because it is transparent, difficult to overfit, and competitive across 22 of 46 scopes.

> [!NOTE]
> Feature OLS uses observed macro values in the historical holdout. A live deployment would require macro forecasts or scenarios.

Full results: [dashboard/data/forecast_metrics.csv](dashboard/data/forecast_metrics.csv).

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

Full results: [dashboard/data/causal_pilot_design.csv](dashboard/data/causal_pilot_design.csv).

## Executive Excel workbook

Not every stakeholder wants to open a Python environment or an HTML file. `scripts/build_excel_report.py` regenerates [dashboard/Walmart_Executive_Report.xlsx](dashboard/Walmart_Executive_Report.xlsx) alongside the dashboard: an Executive Summary sheet plus five data sheets (holiday impact, store segmentation, statistical tests, power analysis, forecast metrics), each with a styled header row, frozen header, autofilter, and conditional highlighting on the significance/power-adequacy flags -- built the way a business analyst would hand off a tracker, not just a data dump.

## Power BI Dashboard

The same data is also modelled in Power BI. [powerbi/](powerbi/) is a Power BI Project (`.pbip`) with a Power Query cleaning step, DAX measures and a two-page report. Open `powerbi/WalmartHolidaySales.pbip` in Power BI Desktop, click **Refresh**, and every visual fills in. Full guide: [powerbi/README.md](powerbi/README.md).

![Power BI Sales Overview page](powerbi/screenshots/sales-overview.png)

![Power BI Holiday Impact page](powerbi/screenshots/holiday-impact.png)

- **Sales Overview** -- Total Sales, Avg Weekly Sales, Holiday Lift % and Number of Stores; weekly sales over time with holiday weeks in amber; top 10 stores; slicers for Year, Store and Week Type.
- **Holiday Impact** -- average weekly sales by holiday against the regular-week average, and average weekly sales by month.
- **Measures** -- Total Sales, Avg Weekly Sales (per store-week), Holiday Avg, Regular Avg, Holiday Lift % and Number of Stores, plus one helper that marks holiday weeks on the line chart. There is no year-over-year growth because 2010 and 2012 are partial years.
- **Matches the Python pipeline** -- $6.74B total sales, 7.84% holiday lift, and a Thanksgiving week averaging $1.47M per store against $1.04M for a regular week. `python qa/powerbi_reconcile.py` re-derives these from the CSV.

## Run it yourself

### Requirements

- Python 3.13
- No external database server
- No web server for the dashboard
- Optional, for the browser tests: `python -m pip install -r requirements-dev.txt` and a Chrome or Chromium install

### Two-command setup

```bash
python -m pip install -r requirements.txt
python scripts/run_pipeline.py
```

Then open:

```text
dashboard/Walmart_Dashboard.html
```

The pipeline is deterministic: running it twice produces byte-identical outputs.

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
  -> complete pytest suite (including real-browser dashboard tests when Playwright is installed)
```

Expected final output (without Playwright the 15 browser tests are skipped and 19 run):

```text
..................................                                       [100%]
34 passed
Pipeline completed successfully.
```

## Deployment

Pushing to `main` runs `.github/workflows/ci.yml`: it rebuilds every output from the raw CSV, runs the full test suite, and publishes the dashboard (plus the Excel workbook and decision brief PDF) to GitHub Pages. Pull requests run the same checks without deploying. To host it elsewhere, upload `dashboard/Walmart_Dashboard.html` to any static host; it has no runtime dependencies.

## Repository structure

```text
walmart-holiday-decision-science/
├── analysis/              # Statistical inference, regression, forecasting and pilot design
├── dashboard/             # Generated offline dashboard, Excel workbook and governed CSV outputs
├── data/                  # Kaggle source CSV; SQLite DB is regenerated and ignored
├── docs/                  # Methodology, QA notes, pilot design and one-page decision brief
├── frontend/              # Dashboard source: HTML/JS template, vendored Chart.js, fonts
├── powerbi/               # Power BI Project (.pbip): data model, two-page report, screenshots
├── qa/                    # Independent result and presentation-contract checks
├── scripts/               # Load, orchestration, dashboard, PDF and Excel builders
├── sql/                   # CTE/window analyses and reporting views
├── tests/                 # Pipeline regression tests and e2e/ browser tests
├── requirements.txt       # Python 3.13-compatible pinned dependencies
├── requirements-dev.txt   # Browser-test dependency (Playwright)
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
- Seven dashboard tabs, eight chart canvases, and nine populated tables, checked statically and in a real browser
- Charts render at full width on every tab, tables sort, filters and selectors work, there are no console errors, and the page makes no network requests
- No horizontal overflow at phone width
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

## Tech stack

`Python` · `Pandas` · `SciPy` · `Statsmodels` · `SQL` · `SQLite` · `Pytest` · `Playwright` · `HTML` · `CSS` · `JavaScript` · `Chart.js` · `Power BI` · `DAX` · `Power Query` · `ReportLab` · `openpyxl` · `GitHub Actions` · `GitHub Pages`
