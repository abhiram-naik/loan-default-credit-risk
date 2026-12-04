import pandas as pd
import pytest

from credit_risk import load, queries

# Fake scores: loans 1-3 (the defaults) score low, the rest high.
SCORES = [450, 470, 490, 510, 530, 550, 570, 590]


@pytest.fixture
def results(loans):
    scores = pd.DataFrame({
        "loan_id": loans["loan_id"],
        "pd_sample": [0.8, 0.7, 0.6, 0.4, 0.3, 0.2, 0.1, 0.05],
        "pd_population": [0.4, 0.3, 0.2, 0.1, 0.07, 0.04, 0.02, 0.01],
        "score": SCORES,
        "risk_decile": [1, 2, 3, 4, 5, 6, 7, 8],
        "risk_grade": list("EEDDCCBA"),
    })
    con = load.build_warehouse({"loans": loans, "loan_scores": scores}, ":memory:")
    out = queries.run_all(con, out_dir=None)
    con.close()
    return out


def test_every_query_runs_and_returns_rows(results):
    assert len(results) == len(queries.query_files()) == 15
    for name, df in results.items():
        assert len(df) > 0, name


def test_portfolio_kpis(results):
    k = results["01_portfolio_kpis"].iloc[0]
    assert k["loans"] == 8 and k["defaults"] == 3
    assert k["default_rate_pct"] == 37.5
    assert k["defaulted_amount"] == 9000 + 3500 + 6500
    assert k["avg_amount_defaults"] == pytest.approx(19000 / 3, abs=0.1)


@pytest.mark.parametrize("name,col", [("02_default_by_checking_account", "checking_account"),
                                      ("03_default_by_credit_history", "credit_history"),
                                      ("04_default_by_purpose", "purpose"),
                                      ("05_default_by_duration", "duration_band"),
                                      ("06_default_by_amount", "amount_band"),
                                      ("07_default_by_savings", "savings"),
                                      ("08_default_by_employment", "employment_duration")])
def test_breakdowns_add_up(results, name, col):
    df = results[name]
    assert df["loans"].sum() == 8 and df["defaults"].sum() == 3
    assert df["loan_share_pct"].sum() == pytest.approx(100, abs=0.05)
    assert df["default_share_pct"].sum() == pytest.approx(100, abs=0.05)
    assert df[col].is_unique


def test_checking_account(results):
    c = results["02_default_by_checking_account"].set_index("checking_account")
    assert c.loc["1. No checking account", "loans"] == 3
    assert c.loc["1. No checking account", "defaults"] == 2


def test_long_tables_cover_everyone(results):
    for name, key in [("10_guarantees_property_housing", "factor"), ("11_demographics", "attribute")]:
        assert (results[name].groupby(key)["loans"].sum() == 8).all(), name
    assert results["09_duration_amount_matrix"]["loans"].sum() == 8
    assert results["15_checking_by_history"]["loans"].sum() == 8


def test_lift_capture_reaches_100(results):
    df = results["12_model_lift_by_decile"].set_index("risk_decile")
    assert df["cumulative_default_capture_pct"].iloc[-1] == pytest.approx(100)
    assert df.loc[1, "lift"] == pytest.approx(1 / 0.375, abs=0.01)


def test_risk_grades(results):
    g = results["13_risk_grade_summary"].set_index("risk_grade")
    assert g["loans"].sum() == 8
    assert g.loc["E", "actual_default_rate_pct"] == 100
    assert g["amount_share_pct"].sum() == pytest.approx(100, abs=0.05)


def test_cutoff_strategy_by_hand(results):
    c = results["14_cutoff_strategy"].set_index("cutoff")
    # Cut-off 500: approves loans 4-8 (all repaid), rejects 1-3 (all defaults): zero cost.
    assert c.loc[500, "approved"] == 5
    assert c.loc[500, "cost_per_100_sample"] == 0
    assert c.loc[500, "good_borrowers_rejected_pct"] == 0
    # Cut-off 440: approves everyone -> 3 defaults approved x cost 5, per 8 applicants.
    assert c.loc[440, "cost_per_100_sample"] == pytest.approx(100 * 15 / 8, abs=0.05)
    assert c.loc[440, "approved_default_rate_sample_pct"] == 37.5
    assert c.loc[440, "approval_rate_population_pct"] == pytest.approx(
        100 * (3 * 0.05 / 0.30 + 5 * 0.95 / 0.70) / 8, abs=0.05)
    # The more you approve, the higher the approval rate (monotonic in cut-off).
    assert c["approved"].is_monotonic_decreasing
