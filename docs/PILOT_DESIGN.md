# Pilot Design: Matched Controls, Parallel Trends, and Power Analysis

`analysis/causal_pilot_design.py` operationalizes the business recommendation stated in the README and
`docs/METHODOLOGY.md`: run a controlled pilot at Store 7 with matched comparison stores and an explicit
causal design, rather than an automatic rollout. No markdown pilot has actually run in this dataset --
this module makes the design concrete and checks whether the data could support it, using only the
historical fields already available (`sql/`, `analysis/statistical_tests.py`).

> [!IMPORTANT]
> The difference-in-differences estimate in this document is a **retrospective placebo test**, not a
> pilot result. It substitutes the dataset's existing holiday flags for a real markdown event so the
> estimator and its assumptions can be demonstrated and checked. Treat every number here as evidence
> about whether a pilot is well-designed, not as evidence that a markdown pilot would work.

## 1. Matched control selection

Every other store is scored on similarity to Store 7's full-history weekly sales path:

- **Trend correlation** -- Pearson correlation of the two stores' weekly sales series. This is what the
  parallel-trends assumption actually needs: co-movement and shared seasonality, not just a similar
  average.
- **Level gap** -- percent difference in mean weekly sales, so the pilot doesn't match a supercenter to a
  small-format store.

`rank_score = trend_correlation - level_gap_pct / 100`. The top 5 stores by this score are selected as
matched controls:

| Control store | Trend correlation | Level gap vs. Store 7 |
|---:|---:|---:|
| 16 | 0.881 | 9.0% |
| 9 | 0.587 | 4.7% |
| 29 | 0.584 | 5.5% |
| 15 | 0.574 | 9.2% |
| 25 | 0.559 | 23.9% |

Full ranking of all 44 candidates: `dashboard/data/causal_pilot_design.csv`.

## 2. Parallel-trends check

A DiD estimate is only credible if treatment and control stores were already moving together before
treatment. This is checked directly: for each of the 10 flagged holiday weeks in the dataset, take the
clean (non-flagged) weeks strictly between the previous flagged week and this one -- capped at 12 weeks,
skipped if fewer than 4 are available -- and regress `weekly_sales ~ t * treated` within that window. A
significant `t:treated` interaction means the stores were trending apart even before the event.

The first flagged week (2010-02-12) is skipped: it is the second week in the entire dataset, leaving only
one clean week before it, which is too few to fit the interaction model. The remaining 9 events x 5
controls give 45 checks:

- **42 / 45 hold parallel trends at p >= 0.05.**
- **3 / 45 fail**: Store 9 and Store 25 ahead of 2010-11-26 (p = 0.046, p = 0.002), and Store 25 ahead of
  2011-11-25 (p = 0.005).

Store 25 is the weakest match on both checks -- consistent with it also having the largest level gap
(23.9%) of the five selected controls. A real pilot should either drop Store 25 or add a lead/lag
robustness check around the November event specifically.

Full results: `dashboard/data/parallel_trends_check.csv`.

## 3. Placebo difference-in-differences

Using Store 7 as "treated" and the 5 matched controls as "control", with the dataset's own
`holiday_flag` as the placebo "post" indicator:

| n_obs | DiD estimate | p-value | 95% CI | R² |
|---:|---:|---:|---|---:|
| 858 | $50,083 | 0.376 | [-$60,767, $160,932] | 0.025 |

The estimate is not statistically distinguishable from zero. That is the expected and correct result: the
existing holiday flag is a heterogeneous mix of four unrelated calendar events (Super Bowl, Labor Day,
Thanksgiving, post-Christmas) with no markdown attached to any of them, so there is no reason a single
"treated x post" term should pick up a consistent effect. This placebo does **not** predict what a real
markdown pilot would find -- it confirms the estimator runs cleanly on real data and that the matched
controls don't already differ from Store 7 in some way that would mechanically bias the term.

Full result row: `dashboard/data/placebo_diff_in_diff.csv`.

## 4. Power analysis

Given Store 7's regular-week sales (mean $562,964, SD $106,151), how many flagged pilot weeks would be
needed to detect a range of true lift effect sizes at alpha = 0.05, power = 0.80, assuming (conservatively)
equal-sized treatment and control arms:

| Target lift | Cohen's d | Weeks needed per arm | Currently have | Adequately powered? |
|---:|---:|---:|---:|:---:|
| 5% | 0.27 | 225 | 10 | No |
| 10% | 0.53 | 57 | 10 | No |
| 15% | 0.80 | 26 | 10 | No |
| 19.44% (Store 7's observed descriptive lift) | 1.03 | 16 | 10 | No |
| 20% | 1.06 | 15 | 10 | No |
| 25% | 1.33 | 10 | 10 | Yes |

This is the quantitative version of what `docs/QA_NOTES.md` already found by simulation: at the current
sample size of 10 flagged weeks, the analysis is only powered to reliably detect a true lift of roughly
25% or more. Store 7's observed 19.44% descriptive lift falls just short of that threshold, which is
consistent with -- and helps explain -- why no store's result survives Bonferroni or FDR correction across
45 simultaneous tests. A real pilot should plan for at least 16 comparable weeks (or a proportionally
larger control pool to shrink the required treatment-arm size) before treating a null result as evidence
of no effect.

Full table: `dashboard/data/power_analysis.csv`.

## What a real pilot still needs

This module reuses the fields already in `data/Walmart.csv`. It cannot substitute for what a real pilot
requires: randomized or matched pre-registration of the treatment window, actual markdown depth and
inventory data, a margin-aware success metric, and enough flagged weeks (or a wider control pool) to reach
the power thresholds above. See the README's "Business recommendation" section for the full list.
