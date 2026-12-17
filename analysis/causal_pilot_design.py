"""Matched-control selection, placebo DiD, and power analysis for the Store 7 pilot recommendation.

The README and executive findings recommend a controlled pilot at Store 7 with matched comparison
stores and an explicit causal design, but no markdown pilot has actually run in this dataset. This
module makes that recommendation concrete and testable: it selects matched control stores, checks the
pre-period parallel-trends assumption those controls would rely on, runs an illustrative (not real)
retrospective difference-in-differences using the dataset's existing holiday flags as a stand-in event,
and reports the sample size a real pilot would need to detect a range of true effect sizes at 80% power.
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.power import TTestIndPower

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "Walmart.csv"
OUTPUT = ROOT / "dashboard" / "data"

TREATMENT_STORE = 7  # highest-lift descriptive candidate identified in statistical_tests.py
N_MATCHED_CONTROLS = 5
PRE_PERIOD_WEEKS = 12  # window before the first flagged week used for the parallel-trends placebo check
ALPHA = 0.05
TARGET_POWER = 0.80
CANDIDATE_LIFT_TARGETS_PCT = [5, 10, 15, 19.44, 20, 25]  # 19.44 = Store 7's observed descriptive lift

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def load_data() -> pd.DataFrame:
    df = pd.read_csv(INPUT, parse_dates=["Date"], dayfirst=True).rename(columns={
        "Store": "store_id", "Date": "date", "Weekly_Sales": "weekly_sales",
        "Holiday_Flag": "holiday_flag", "Fuel_Price": "fuel_price", "CPI": "cpi",
        "Unemployment": "unemployment"})
    return df.sort_values(["store_id", "date"]).reset_index(drop=True)


def select_matched_controls(df: pd.DataFrame, treatment_store: int, n: int) -> pd.DataFrame:
    """Rank candidate control stores by similarity to the treatment store's full-history sales path.

    Similarity combines the Pearson correlation of weekly sales trajectories (co-movement and shared
    seasonality, which is what the parallel-trends assumption actually needs) with the percent gap in
    mean weekly sales level (comparable store scale, so the pilot isn't matching a supercenter to a
    small-format store).
    """
    pivot = df.pivot(index="date", columns="store_id", values="weekly_sales").sort_index()
    treated_series = pivot[treatment_store]
    rows = []
    for store_id in pivot.columns:
        if store_id == treatment_store:
            continue
        corr = treated_series.corr(pivot[store_id])
        level_gap_pct = abs(pivot[store_id].mean() - treated_series.mean()) / treated_series.mean() * 100
        rows.append({"store_id": store_id, "trend_correlation": corr, "level_gap_pct": level_gap_pct})
    candidates = pd.DataFrame(rows)
    candidates["rank_score"] = candidates.trend_correlation - candidates.level_gap_pct / 100
    candidates = candidates.sort_values("rank_score", ascending=False).reset_index(drop=True)
    candidates.insert(0, "treatment_store", treatment_store)
    candidates["selected_control"] = candidates.index < n
    return candidates


def parallel_trends_check(df: pd.DataFrame, treatment_store: int, control_stores: list[int],
                           pre_period_weeks: int, min_clean_weeks: int = 4) -> pd.DataFrame:
    """Placebo test run against every flagged holiday event that has a clean pre-period before it.

    A real pilot's DiD estimate assumes the treatment store and its controls would have moved together
    absent treatment. For each holiday event, this regresses sales on time x treated using only the
    weeks strictly between the previous flagged week and this one (so the "pre-period" is never itself
    contaminated by another flagged week); a significant interaction means the stores were already
    trending apart, which would bias a DiD estimate even before a pilot starts.

    The very first flagged week in the dataset (2010-02-12) has only one clean week before it and is
    skipped -- with `min_clean_weeks` observations per store the regression has too few degrees of
    freedom to be meaningful, and is excluded rather than silently producing a degenerate fit.
    """
    all_dates = np.sort(df.date.unique())
    flagged_dates = np.sort(df.loc[df.holiday_flag.eq(1), "date"].unique())
    rows = []
    for i, event_date in enumerate(flagged_dates):
        prior_flag = flagged_dates[i - 1] if i > 0 else None
        mask = all_dates < event_date
        if prior_flag is not None:
            mask &= all_dates > prior_flag
        window_dates = all_dates[mask][-pre_period_weeks:]
        if len(window_dates) < min_clean_weeks:
            continue
        for control in control_stores:
            subset = df[df.date.isin(window_dates) & df.store_id.isin([treatment_store, control])].copy()
            subset["treated"] = (subset.store_id == treatment_store).astype(int)
            subset["t"] = (subset.date - subset.date.min()).dt.days
            model = smf.ols("weekly_sales ~ t * treated", data=subset).fit(cov_type="HC3")
            term = "t:treated"
            rows.append({
                "treatment_store": treatment_store, "control_store": control,
                "event_date": pd.Timestamp(event_date).date().isoformat(),
                "pre_period_weeks_used": len(window_dates),
                "interaction_coef": model.params.get(term, np.nan),
                "interaction_p_value": model.pvalues.get(term, np.nan),
                "parallel_trends_holds_05": bool(model.pvalues.get(term, 1.0) >= 0.05),
            })
    return pd.DataFrame(rows)


def placebo_diff_in_diff(df: pd.DataFrame, treatment_store: int, control_stores: list[int]) -> pd.DataFrame:
    """Retrospective DiD using the dataset's existing holiday flags as a stand-in ("placebo") event.

    This is NOT a real pilot outcome: no markdown intervention occurred in this dataset. It exists to
    demonstrate the estimator a real pilot would use and to sanity-check that matched controls behave
    like the treatment store outside of flagged weeks.
    """
    subset = df[df.store_id.isin([treatment_store, *control_stores])].copy()
    subset["treated"] = (subset.store_id == treatment_store).astype(int)
    subset["post"] = subset.holiday_flag
    model = smf.ols("weekly_sales ~ treated * post", data=subset).fit(cov_type="HC3")
    term = "treated:post"
    return pd.DataFrame([{
        "treatment_store": treatment_store,
        "control_stores": ",".join(str(s) for s in control_stores),
        "n_obs": int(model.nobs),
        "did_estimate": model.params.get(term, np.nan),
        "did_p_value": model.pvalues.get(term, np.nan),
        "did_ci_lower": model.conf_int().loc[term, 0] if term in model.params else np.nan,
        "did_ci_upper": model.conf_int().loc[term, 1] if term in model.params else np.nan,
        "r_squared": model.rsquared,
        "caveat": ("Illustrative retrospective placebo DiD using historical holiday flags as the event; "
                   "not a real markdown pilot outcome."),
    }])


def power_analysis(df: pd.DataFrame, treatment_store: int) -> pd.DataFrame:
    """Holiday-flagged-week sample size a pilot would need to detect a range of true lift effect sizes
    at 80% power, using the treatment store's observed regular-week sales SD as the noise baseline.

    Assumes equal-sized comparison arms, which is conservative: the actual regular-week pool (133 weeks
    per store) is far larger than the flagged-week pool, so a real analysis with an unbalanced design
    would need fewer flagged weeks than this table shows.
    """
    regular = df.loc[(df.store_id == treatment_store) & df.holiday_flag.eq(0), "weekly_sales"]
    baseline_mean, baseline_sd = regular.mean(), regular.std(ddof=1)
    current_n = int((df.store_id.eq(treatment_store) & df.holiday_flag.eq(1)).sum())
    analysis = TTestIndPower()
    rows = []
    for lift_pct in CANDIDATE_LIFT_TARGETS_PCT:
        effect_size = (baseline_mean * lift_pct / 100) / baseline_sd
        n_required = analysis.solve_power(effect_size=effect_size, alpha=ALPHA, power=TARGET_POWER,
                                           ratio=1.0, alternative="two-sided")
        rows.append({
            "treatment_store": treatment_store, "target_lift_pct": lift_pct,
            "baseline_mean": baseline_mean, "baseline_sd": baseline_sd, "cohens_d": effect_size,
            "alpha": ALPHA, "target_power": TARGET_POWER,
            "required_weeks_per_arm": int(np.ceil(n_required)),
            "current_flagged_weeks": current_n,
        })
    result = pd.DataFrame(rows)
    result["adequately_powered"] = result.required_weeks_per_arm <= result.current_flagged_weeks
    return result


def main() -> None:
    try:
        df = load_data()
        candidates = select_matched_controls(df, TREATMENT_STORE, N_MATCHED_CONTROLS)
        controls = candidates.loc[candidates.selected_control, "store_id"].tolist()
        trends = parallel_trends_check(df, TREATMENT_STORE, controls, PRE_PERIOD_WEEKS)
        did = placebo_diff_in_diff(df, TREATMENT_STORE, controls)
        power = power_analysis(df, TREATMENT_STORE)

        OUTPUT.mkdir(parents=True, exist_ok=True)
        candidates.to_csv(OUTPUT / "causal_pilot_design.csv", index=False, float_format="%.8g")
        trends.to_csv(OUTPUT / "parallel_trends_check.csv", index=False, float_format="%.8g")
        did.to_csv(OUTPUT / "placebo_diff_in_diff.csv", index=False, float_format="%.8g")
        power.to_csv(OUTPUT / "power_analysis.csv", index=False, float_format="%.8g")
        logging.info("Selected %d matched controls for Store %d: %s", len(controls), TREATMENT_STORE, controls)
        logging.info("Exported causal pilot design, parallel-trends check, placebo DiD, and power analysis.")
    except Exception as exc:
        logging.error("Causal pilot design failed: %s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
