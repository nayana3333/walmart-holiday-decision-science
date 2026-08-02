"""Unit tests for the statistical primitives in analysis/statistical_tests.py.

Synthetic data with a known ground-truth effect is used so a failure points at the formula, not at
whatever happens to be in Walmart.csv. Samples are built from deterministic quantile grids (not random
draws) so Shapiro-Wilk outcomes -- and therefore which test method gets selected -- don't depend on a
random seed.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import statistical_tests as st  # noqa: E402


def _normal_like(n: int, loc: float, scale: float) -> np.ndarray:
    """Deterministic normal-shaped sample: reliably passes Shapiro-Wilk."""
    return loc + scale * stats.norm.ppf(np.linspace(0.005, 0.995, n))


def _skewed_like(n: int, scale: float) -> np.ndarray:
    """Deterministic right-skewed sample: reliably fails Shapiro-Wilk."""
    return scale * stats.expon.ppf(np.linspace(0.005, 0.995, n))


def test_bootstrap_lift_ci_recovers_known_lift():
    regular = _normal_like(300, loc=1000.0, scale=50.0)
    holiday = _normal_like(300, loc=1100.0, scale=50.0)  # true lift = 10%
    lo, hi = st.bootstrap_lift_ci(holiday, regular, draws=2000)
    assert lo < hi
    assert lo < 10.0 < hi


def test_bootstrap_lift_ci_does_not_straddle_zero_for_a_clear_effect():
    regular = _normal_like(300, loc=1000.0, scale=20.0)
    holiday = _normal_like(300, loc=800.0, scale=20.0)  # true lift = -20%
    lo, hi = st.bootstrap_lift_ci(holiday, regular, draws=2000)
    assert hi < 0


def test_group_computes_correct_lift_and_picks_welch_for_normal_data():
    n = 300
    group = pd.DataFrame({
        "holiday_flag": [1] * n + [0] * n,
        "weekly_sales": np.concatenate([
            _normal_like(n, loc=1100.0, scale=50.0),
            _normal_like(n, loc=1000.0, scale=50.0),
        ]),
    })
    result = st.test_group("Synthetic", group)
    assert result["test_method"] == "Welch two-sample t-test"
    assert result["lift_pct"] == pytest.approx(10.0, abs=0.5)
    assert result["significant_05"] is True


def test_group_picks_mann_whitney_for_skewed_data():
    n = 300
    group = pd.DataFrame({
        "holiday_flag": [1] * n + [0] * n,
        "weekly_sales": np.concatenate([
            _skewed_like(n, scale=1000.0) + 1500.0,
            _skewed_like(n, scale=1000.0) + 1000.0,
        ]),
    })
    result = st.test_group("Synthetic", group)
    assert result["test_method"] == "Mann-Whitney U"


def test_group_reports_not_significant_when_groups_overlap_heavily():
    n = 300
    group = pd.DataFrame({
        "holiday_flag": [1] * n + [0] * n,
        "weekly_sales": np.concatenate([
            _normal_like(n, loc=1005.0, scale=200.0),
            _normal_like(n, loc=1000.0, scale=200.0),
        ]),
    })
    result = st.test_group("Synthetic", group)
    assert result["significant_05"] is False
