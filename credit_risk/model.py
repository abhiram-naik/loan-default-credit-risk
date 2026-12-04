"""A credit scorecard: Weight-of-Evidence (WoE) logistic regression, scaled to points.

This is the classic, explainable way banks build application scorecards:

1. Every feature is a set of groups (for example "Loan duration: 25 to 36 months").
2. Each group is replaced by its WoE, learned from the training data only (inside each
   cross-validation fold too, so there is no leakage).
3. A logistic regression on the WoE values gives one weight per feature.
4. Weights x WoE are converted to whole points: 500 points = even odds of repaying, and every
   20 points doubles the odds. A loan's score is the sum of its points.

Outputs:
* Honest evaluation on a held-out 25% test set (ROC AUC, Gini, KS), plus 5-fold CV, plus a
  gradient-boosting benchmark to show how much accuracy the simple scorecard gives up.
* Out-of-fold default probability (PD) and score for every loan, so each loan is scored by a model
  that never trained on it. These feed the SQL cut-off and lift analysis and Power BI.
* A probability rescaled to the real-world default rate: the sample deliberately over-represents
  bad loans (30% vs about 5% in the bank's portfolio, per Groemping 2019).
* A fairness check at the chosen cut-off.

Protected characteristics (age, personal status / sex, foreign-worker status) are NOT model inputs.
Property and housing are also left out. They do carry some signal, but it runs against lending
experience (real-estate owners and home owners default MORE often in this sample), they add almost
nothing to accuracy (see cv_roc_auc_with_property_housing in model_metrics), and a scorecard that
gives fewer points for owning a home would be hard to defend. Fewer, explainable features win.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline

from . import config, stats

FEATURES = {
    "checking_account": "Checking account",
    "credit_history": "Credit history",
    "duration_band": "Loan duration",
    "savings": "Savings",
    "purpose_group": "Purpose",
    "amount_band": "Loan amount",
    "employment_duration": "Employment duration",
    "other_installment_plans": "Other instalment plans",
    "other_debtors": "Other debtors / guarantors",
    "installment_rate": "Instalment as % of income",
}
PROTECTED = ["age_band", "personal_status_sex", "foreign_worker"]
LEFT_OUT = ["property", "housing"]

SAMPLE_DEFAULT_RATE = 0.30
POPULATION_DEFAULT_RATE = 0.05  # "actual prevalence of bad credits is around 5%" (Groemping 2019)

FACTOR = config.PDO / np.log(2)


class WoEEncoder(BaseEstimator, TransformerMixin):
    """Replace each categorical column by the WoE of its group, learned in fit()."""

    def __init__(self, columns: list[str] | None = None):
        self.columns = columns

    def fit(self, X: pd.DataFrame, y) -> "WoEEncoder":
        d = X[self.columns].copy()
        d["is_default"] = np.asarray(y)
        self.maps_ = {c: stats.woe_table(d, c).set_index("value")["woe"].to_dict() for c in self.columns}
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        # A group never seen in training gets WoE 0 (neutral).
        return pd.DataFrame({c: X[c].map(self.maps_[c]).fillna(0.0).astype(float) for c in self.columns},
                            index=X.index)


def make_model() -> Pipeline:
    return Pipeline([
        ("woe", WoEEncoder(list(FEATURES))),
        # Default L2 regularisation (C=1.0); lbfgs is deterministic.
        ("lr", LogisticRegression(C=1.0, max_iter=5000)),
    ])


def make_benchmark() -> Pipeline:
    """Gradient boosting on the same features, as an accuracy benchmark (not used for scoring)."""
    from sklearn.preprocessing import OrdinalEncoder
    return Pipeline([
        ("enc", OrdinalEncoder()),
        ("gb", HistGradientBoostingClassifier(categorical_features=[True] * len(FEATURES), max_iter=200, learning_rate=0.05,
                                              max_depth=3, random_state=config.RANDOM_STATE)),
    ])


def ks_statistic(y, proba) -> float:
    """Kolmogorov-Smirnov: the largest gap between the cumulative score distributions of defaults
    and repaid loans. 0 = no separation, 1 = perfect."""
    fpr, tpr, _ = roc_curve(y, proba)
    return float(np.max(tpr - fpr))


def to_population_pd(pd_sample, sample_rate: float = SAMPLE_DEFAULT_RATE,
                     population_rate: float = POPULATION_DEFAULT_RATE):
    """Rescale a probability learned on the over-sampled data to the real-world default rate
    (standard prior-shift correction of the odds)."""
    p = np.asarray(pd_sample, dtype=float)
    odds = p / (1 - p) * (population_rate / (1 - population_rate)) / (sample_rate / (1 - sample_rate))
    return odds / (1 + odds)


def score_from_pd(pd_default) -> np.ndarray:
    """Scorecard points for a default probability: BASE_SCORE at even odds, +PDO per doubling."""
    p = np.clip(np.asarray(pd_default, dtype=float), 1e-6, 1 - 1e-6)
    return config.BASE_SCORE + FACTOR * np.log((1 - p) / p)


def evaluate(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    X, y = df[list(FEATURES)], df["is_default"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config.TEST_SIZE, stratify=y, random_state=config.RANDOM_STATE)

    model = make_model().fit(X_train, y_train)
    proba = model.predict_proba(X_test)[:, 1]
    bench = make_benchmark().fit(X_train, y_train)
    bench_proba = bench.predict_proba(X_test)[:, 1]

    cv = StratifiedKFold(n_splits=config.CV_FOLDS, shuffle=True, random_state=config.RANDOM_STATE)
    cv_auc = []
    for tr, va in cv.split(X_train, y_train):
        m = make_model().fit(X_train.iloc[tr], y_train.iloc[tr])
        cv_auc.append(roc_auc_score(y_train.iloc[va], m.predict_proba(X_train.iloc[va])[:, 1]))

    # Same CV, with property and housing added: do the left-out features earn their place?
    wider = make_model()
    wider.set_params(woe__columns=list(FEATURES) + LEFT_OUT)
    X_wide = df.loc[X_train.index, list(FEATURES) + LEFT_OUT]
    cv_auc_wide = [roc_auc_score(y_train.iloc[va], wider.fit(X_wide.iloc[tr], y_train.iloc[tr])
                                 .predict_proba(X_wide.iloc[va])[:, 1]) for tr, va in cv.split(X_train, y_train)]

    auc = roc_auc_score(y_test, proba)
    bench_auc = roc_auc_score(y_test, bench_proba)
    metrics = pd.DataFrame([
        ("train_loans", len(y_train)),
        ("test_loans", len(y_test)),
        ("test_default_rate_pct", y_test.mean() * 100),
        ("cv_roc_auc_mean", float(np.mean(cv_auc))),
        ("cv_roc_auc_std", float(np.std(cv_auc))),
        ("cv_roc_auc_with_property_housing", float(np.mean(cv_auc_wide))),
        ("test_roc_auc", auc),
        ("test_gini", 2 * auc - 1),
        ("test_ks", ks_statistic(y_test, proba)),
        ("test_brier_score", brier_score_loss(y_test, proba)),
        ("benchmark_gbm_test_roc_auc", bench_auc),
        ("benchmark_gbm_test_gini", 2 * bench_auc - 1),
    ], columns=["metric", "value"])
    metrics["value"] = metrics["value"].astype(float).round(4)

    # Final scorecard: fitted on all 1,000 loans (for deployment and explanation).
    full = make_model().fit(X, y)
    woe_maps = full.named_steps["woe"].maps_
    lr = full.named_steps["lr"]
    n = len(FEATURES)
    coefs = pd.DataFrame({"feature": list(FEATURES), "label": list(FEATURES.values()),
                          "coefficient": lr.coef_[0].round(4)})
    rows = []
    for (feature, label), b in zip(FEATURES.items(), lr.coef_[0]):
        for value, woe in sorted(woe_maps[feature].items()):
            # ln(odds of repaying) = -(intercept + sum b*woe); spread the intercept evenly.
            points = config.BASE_SCORE / n - FACTOR * (b * woe + lr.intercept_[0] / n)
            rows.append({"feature": feature, "label": label, "value": value,
                         "woe": round(woe, 4), "points": int(round(points))})
    card = pd.DataFrame(rows)
    spread = card.groupby("feature")["points"].agg(lambda s: s.max() - s.min())
    coefs["points_range"] = coefs["feature"].map(spread).astype(int)
    coefs = coefs.sort_values(["points_range", "feature"], ascending=[False, True], kind="stable").reset_index(drop=True)
    return {"model_metrics": metrics, "model_coefficients": coefs, "scorecard_points": card}


def score_loans(df: pd.DataFrame) -> pd.DataFrame:
    """Out-of-fold PD, score, real-world PD, risk decile (1 = riskiest 10%) and grade (A safest)."""
    X, y = df[list(FEATURES)], df["is_default"]
    cv = StratifiedKFold(n_splits=config.CV_FOLDS, shuffle=True, random_state=config.RANDOM_STATE)
    proba = cross_val_predict(make_model(), X, y, cv=cv, method="predict_proba")[:, 1]
    proba = proba.round(4)
    s = pd.DataFrame({"loan_id": df["loan_id"].to_numpy(), "pd_sample": proba})
    s["pd_population"] = to_population_pd(proba).round(4)
    s["score"] = np.round(score_from_pd(proba)).astype(int)
    # Rank by probability, ties broken by loan_id, so deciles are stable across machines.
    order = s.sort_values(["pd_sample", "loan_id"], ascending=[False, True], kind="stable").index
    rank = pd.Series(np.arange(len(s)), index=order).sort_index()
    s["risk_decile"] = (rank * 10 // len(s) + 1).astype(int)
    # Grades: A = safest 20% ... E = riskiest 20%.
    s["risk_grade"] = s["risk_decile"].map(lambda d: "EDCBA"[(d - 1) // 2])
    return s


def best_cutoff(strategy: pd.DataFrame, cost_column: str = "cost_per_100_population") -> int:
    """Cut-off with the lowest expected cost in the SQL cut-off table (ties -> lower cut-off,
    i.e. more approvals)."""
    best = strategy.sort_values([cost_column, "cutoff"], kind="stable").iloc[0]
    return int(best["cutoff"])


def fairness_check(df: pd.DataFrame, scores: pd.DataFrame, cutoff: int) -> pd.DataFrame:
    """For each protected group at the chosen cut-off: approval rate, actual default rate, and the
    share of good borrowers (who did repay) that the cut-off would have turned away. Large gaps in
    that last number mean creditworthy people in some groups are rejected more often, even though
    the model never saw these columns."""
    d = df.merge(scores, on="loan_id")
    d["approved"] = (d["score"] >= cutoff).astype(int)
    rows = []
    for attr in PROTECTED:
        for value, g in d.groupby(attr, sort=True):
            good = g[g["is_default"] == 0]
            bad = g[g["is_default"] == 1]
            rows.append({
                "attribute": attr,
                "value": value,
                "loans": len(g),
                "actual_default_rate_pct": round(g["is_default"].mean() * 100, 2),
                "mean_pd_pct": round(g["pd_sample"].mean() * 100, 2),
                "approval_rate_pct": round(g["approved"].mean() * 100, 2),
                "good_borrowers_rejected_pct": round((1 - good["approved"].mean()) * 100, 2) if len(good) else 0.0,
                "defaults_approved_pct": round(bad["approved"].mean() * 100, 2) if len(bad) else 0.0,
            })
    out = pd.DataFrame(rows)
    out.insert(0, "cutoff", cutoff)
    return out
