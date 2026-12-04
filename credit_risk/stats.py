"""Which applicant and loan characteristics separate defaults from repaid loans, and how strongly?

Two views of the same question for every factor:

* Chi-square test of independence (could the pattern be chance?) with Cramer's V as the effect
  size (0 = no association, 1 = perfect).
* Weight of Evidence (WoE) and Information Value (IV), the standard credit-scoring measures.
  WoE of a group = ln(share of all repaid loans in the group / share of all defaults in the group):
  positive = safer than average, negative = riskier. IV sums the gaps across groups. Common rule of
  thumb: under 0.02 useless, 0.02-0.1 weak, 0.1-0.3 medium, 0.3-0.5 strong.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

FACTORS = {
    "checking_account": "Checking account",
    "credit_history": "Credit history",
    "duration_band": "Loan duration",
    "savings": "Savings",
    "purpose_group": "Purpose",
    "amount_band": "Loan amount",
    "property": "Property",
    "employment_duration": "Employment duration",
    "housing": "Housing",
    "other_installment_plans": "Other instalment plans",
    "age_band": "Age band",
    "personal_status_sex": "Personal status / sex",
    "other_debtors": "Other debtors / guarantors",
    "installment_rate": "Instalment as % of income",
    "foreign_worker": "Foreign worker",
    "number_credits": "Credits at this bank",
    "telephone": "Telephone",
    "job": "Job",
    "present_residence": "Years at current address",
    "people_liable": "People financially dependent",
}

# Smoothing added to every count so a group with no defaults (or no repaid loans) has a finite WoE.
SMOOTHING = 0.5


def cramers_v(table: np.ndarray, chi2: float) -> float:
    n = table.sum()
    k = min(table.shape) - 1
    return float(np.sqrt(chi2 / (n * k))) if k > 0 else 0.0


def iv_strength(iv: float) -> str:
    if iv < 0.02:
        return "Not useful"
    if iv < 0.1:
        return "Weak"
    if iv < 0.3:
        return "Medium"
    if iv < 0.5:
        return "Strong"
    return "Very strong"


def woe_table(df: pd.DataFrame, col: str, target: str = "is_default") -> pd.DataFrame:
    """One row per group of `col`: loans, defaults, default rate, WoE and IV contribution."""
    g = df.groupby(col, sort=True)[target].agg(loans="size", defaults="sum")
    g["repaid"] = g["loans"] - g["defaults"]
    good = (g["repaid"] + SMOOTHING) / (g["repaid"].sum() + SMOOTHING * len(g))
    bad = (g["defaults"] + SMOOTHING) / (g["defaults"].sum() + SMOOTHING * len(g))
    g["default_rate_pct"] = (g["defaults"] / g["loans"] * 100).round(2)
    g["woe"] = np.log(good / bad)
    g["iv_contribution"] = (good - bad) * g["woe"]
    g = g.reset_index().rename(columns={col: "value"})
    g.insert(0, "factor", col)
    return g[["factor", "value", "loans", "defaults", "repaid", "default_rate_pct", "woe", "iv_contribution"]]


def all_woe(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.concat([woe_table(df, col) for col in FACTORS], ignore_index=True)
    out.insert(1, "label", out["factor"].map(FACTORS))
    out["woe"] = out["woe"].round(4)
    out["iv_contribution"] = out["iv_contribution"].round(4)
    return out


def factor_significance(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col, label in FACTORS.items():
        table = pd.crosstab(df[col], df["is_default"]).to_numpy()
        # correction=False: plain Pearson chi-square, so 2x2 and larger tables are comparable.
        chi2, p, dof, _ = chi2_contingency(table, correction=False)
        w = woe_table(df, col)
        iv = float(w["iv_contribution"].sum())
        rows.append({
            "factor": col,
            "label": label,
            "groups": table.shape[0],
            "chi2": round(float(chi2), 2),
            "dof": int(dof),
            "p_value": float(f"{p:.3g}"),
            "significant_at_1pct": bool(p < 0.01),
            "cramers_v": round(cramers_v(table, chi2), 3),
            "information_value": round(iv, 4),
            "iv_strength": iv_strength(iv),
            "lowest_default_rate_pct": round(float(w["default_rate_pct"].min()), 2),
            "highest_default_rate_pct": round(float(w["default_rate_pct"].max()), 2),
        })
    out = pd.DataFrame(rows).sort_values(["information_value", "factor"], ascending=[False, True], kind="stable")
    return out.reset_index(drop=True)
