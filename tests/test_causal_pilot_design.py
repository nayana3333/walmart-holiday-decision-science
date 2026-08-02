from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "dashboard" / "data"


def test_exactly_five_matched_controls_are_the_top_five_by_rank():
    df = pd.read_csv(EXPORT / "causal_pilot_design.csv")
    assert df.selected_control.sum() == 5
    ranked = df.sort_values("rank_score", ascending=False).reset_index(drop=True)
    assert list(ranked.loc[:4, "selected_control"]) == [True] * 5
    assert list(ranked.loc[5:, "selected_control"]) == [False] * (len(ranked) - 5)


def test_parallel_trends_check_has_no_degenerate_windows():
    df = pd.read_csv(EXPORT / "parallel_trends_check.csv")
    assert not df.empty
    assert df.interaction_p_value.notna().all()
    assert (df.pre_period_weeks_used >= 4).all()


def test_power_analysis_required_weeks_shrink_as_target_lift_grows():
    df = pd.read_csv(EXPORT / "power_analysis.csv").sort_values("target_lift_pct")
    assert df.required_weeks_per_arm.is_monotonic_decreasing


def test_placebo_did_is_labelled_as_illustrative_not_a_real_pilot_result():
    df = pd.read_csv(EXPORT / "placebo_diff_in_diff.csv")
    assert len(df) == 1
    caveat = df.loc[0, "caveat"]
    assert "not a real markdown pilot outcome" in caveat
