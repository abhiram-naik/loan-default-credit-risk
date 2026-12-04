import numpy as np
import pandas as pd
import pytest

from credit_risk import config, model


def test_protected_and_left_out_columns_are_not_features():
    assert not set(model.FEATURES) & set(model.PROTECTED)
    assert not set(model.FEATURES) & set(model.LEFT_OUT)


def test_woe_encoder_learns_only_from_fit_data(loans):
    enc = model.WoEEncoder(["checking_account"]).fit(loans, loans["is_default"])
    out = enc.transform(loans)
    l = loans.assign(woe=out["checking_account"])
    # 'No checking account' has 2 defaults of 3 -> riskier than average -> negative WoE
    assert l.loc[l["checking_account"] == "1. No checking account", "woe"].iloc[0] < 0
    unseen = pd.DataFrame({"checking_account": ["something new"]})
    assert enc.transform(unseen)["checking_account"].iloc[0] == 0.0


def test_population_rescaling():
    # A loan at the sample's average risk should map to the population average risk.
    assert model.to_population_pd([0.30])[0] == pytest.approx(0.05)
    p = model.to_population_pd([0.1, 0.5, 0.9])
    assert (np.diff(p) > 0).all() and (p < [0.1, 0.5, 0.9]).all()


def test_score_scaling():
    assert model.score_from_pd([0.5])[0] == pytest.approx(config.BASE_SCORE)
    # odds of repaying 2:1 -> one PDO above base
    assert model.score_from_pd([1 / 3])[0] == pytest.approx(config.BASE_SCORE + config.PDO)


def test_ks_statistic():
    assert model.ks_statistic([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == pytest.approx(1.0)


def test_scores_grades_and_deciles(big):
    s = model.score_loans(big)
    assert len(s) == len(big)
    assert s["pd_sample"].between(0, 1).all()
    assert (s["pd_population"] <= s["pd_sample"]).all()
    assert sorted(s["risk_decile"].unique()) == list(range(1, 11))
    assert sorted(s["risk_grade"].unique()) == list("ABCDE")
    # higher score = lower PD
    assert s["score"].corr(s["pd_sample"]) < -0.9
    by = s.groupby("risk_decile")["pd_sample"]
    assert (by.min().iloc[:-1].to_numpy() >= by.max().iloc[1:].to_numpy()).all()


def test_evaluate_outputs(big):
    out = model.evaluate(big)
    m = out["model_metrics"].set_index("metric")["value"]
    assert m["train_loans"] + m["test_loans"] == len(big)
    assert 0 <= m["test_roc_auc"] <= 1
    assert m["test_gini"] == pytest.approx(2 * m["test_roc_auc"] - 1, abs=1e-3)
    card = out["scorecard_points"]
    assert set(card["feature"]) == set(model.FEATURES)
    assert out["model_coefficients"]["points_range"].is_monotonic_decreasing


def test_best_cutoff_prefers_lower_cost_then_more_approvals():
    t = pd.DataFrame({"cutoff": [480, 490, 500], "cost_per_100_population": [30.0, 25.0, 25.0]})
    assert model.best_cutoff(t) == 490


def test_fairness_check_covers_every_group(loans):
    scores = pd.DataFrame({"loan_id": loans["loan_id"], "pd_sample": np.linspace(0.9, 0.1, len(loans)),
                           "score": [450, 470, 490, 510, 530, 550, 570, 590]})
    f = model.fairness_check(loans, scores, cutoff=500)
    assert set(f["attribute"]) == set(model.PROTECTED)
    assert (f.groupby("attribute")["loans"].sum() == len(loans)).all()
    pcts = f[["approval_rate_pct", "good_borrowers_rejected_pct", "defaults_approved_pct"]]
    assert pcts.stack().between(0, 100).all()
