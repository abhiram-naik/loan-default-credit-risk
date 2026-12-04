import numpy as np
import pandas as pd
import pytest

from credit_risk import stats


def test_cramers_v_perfect_and_none():
    assert stats.cramers_v(np.array([[50, 0], [0, 50]]), chi2=100.0) == pytest.approx(1.0)
    assert stats.cramers_v(np.array([[25, 25], [25, 25]]), chi2=0.0) == 0.0


def test_woe_by_hand():
    # Group A: 80 repaid, 20 defaults. Group B: 20 repaid, 80 defaults.
    df = pd.DataFrame({"g": ["A"] * 100 + ["B"] * 100,
                       "is_default": [0] * 80 + [1] * 20 + [0] * 20 + [1] * 80})
    w = stats.woe_table(df, "g").set_index("value")
    good_a, bad_a = 80.5 / 101, 20.5 / 101
    assert w.loc["A", "woe"] == pytest.approx(np.log(good_a / bad_a))
    assert w.loc["A", "woe"] > 0 > w.loc["B", "woe"]          # A safer, B riskier
    assert w.loc["A", "woe"] == pytest.approx(-w.loc["B", "woe"])
    assert w["iv_contribution"].sum() > 0.5
    assert w.loc["B", "default_rate_pct"] == 80


def test_woe_is_finite_for_a_group_without_defaults():
    df = pd.DataFrame({"g": ["A"] * 10 + ["B"] * 10, "is_default": [0] * 10 + [1] * 5 + [0] * 5})
    assert np.isfinite(stats.woe_table(df, "g")["woe"]).all()


def test_useless_factor_has_tiny_iv():
    df = pd.DataFrame({"g": ["A", "B"] * 100, "is_default": [0, 0, 1, 1] * 50})
    assert stats.woe_table(df, "g")["iv_contribution"].sum() < 0.001


@pytest.mark.parametrize("iv,label", [(0.01, "Not useful"), (0.05, "Weak"), (0.2, "Medium"),
                                      (0.4, "Strong"), (0.66, "Very strong")])
def test_iv_strength(iv, label):
    assert stats.iv_strength(iv) == label


def test_factor_significance_covers_every_factor(loans):
    out = stats.factor_significance(loans)
    assert set(out["factor"]) == set(stats.FACTORS)
    assert out["information_value"].is_monotonic_decreasing
    assert out["p_value"].between(0, 1).all()
    assert (out["lowest_default_rate_pct"] <= out["highest_default_rate_pct"]).all()


def test_all_woe_covers_every_group(loans):
    w = stats.all_woe(loans)
    assert (w.groupby("factor")["loans"].sum() == len(loans)).all()
