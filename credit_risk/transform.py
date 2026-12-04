"""Decode the raw integer codes into one tidy, readable row per loan, and validate it.

The code meanings come from the corrected code table of Groemping (2019), published with the UCI
"South German Credit" data. The older Statlog German Credit code table mixed up the levels of
eight attributes (status, credit history, purpose, savings, personal status, property, housing and
foreign worker), which is why some well-known "findings" from that version are wrong.
"""
from __future__ import annotations

import pandas as pd

# Original German column name -> English name used everywhere in this repo.
RENAME = {
    "laufkont": "checking_account",
    "laufzeit": "duration_months",
    "moral": "credit_history",
    "verw": "purpose",
    "hoehe": "amount",
    "sparkont": "savings",
    "beszeit": "employment_duration",
    "rate": "installment_rate",
    "famges": "personal_status_sex",
    "buerge": "other_debtors",
    "wohnzeit": "present_residence",
    "verm": "property",
    "alter": "age",
    "weitkred": "other_installment_plans",
    "wohn": "housing",
    "bishkred": "number_credits",
    "beruf": "job",
    "pers": "people_liable",
    "telef": "telephone",
    "gastarb": "foreign_worker",
    "kredit": "credit_risk",
}

# Code -> label. Labels of ordered attributes start with a number so they sort correctly.
CODES: dict[str, dict[int, str]] = {
    "checking_account": {1: "1. No checking account", 2: "2. Below 0 DM", 3: "3. 0 to 200 DM",
                         4: "4. 200 DM+ or salary account"},
    "credit_history": {0: "0. Delays in the past", 1: "1. Critical account / credits elsewhere",
                       2: "2. No credits or all repaid", 3: "3. Existing credits repaid so far",
                       4: "4. All credits at this bank repaid"},
    "purpose": {0: "Others", 1: "Car (new)", 2: "Car (used)", 3: "Furniture / equipment",
                4: "Radio / television", 5: "Domestic appliances", 6: "Repairs", 7: "Education",
                8: "Vacation", 9: "Retraining", 10: "Business"},
    "savings": {1: "1. Unknown / none", 2: "2. Below 100 DM", 3: "3. 100 to 500 DM",
                4: "4. 500 to 1,000 DM", 5: "5. 1,000 DM+"},
    "employment_duration": {1: "1. Unemployed", 2: "2. Under 1 year", 3: "3. 1 to 4 years",
                            4: "4. 4 to 7 years", 5: "5. 7+ years"},
    # Instalment as a share of disposable income. Code 1 is the HEAVIEST burden, so the labels
    # are numbered by burden, not by code.
    "installment_rate": {4: "1. Under 20%", 3: "2. 20 to 25%", 2: "3. 25 to 35%", 1: "4. 35% or more"},
    "personal_status_sex": {1: "Male: divorced / separated", 2: "Female non-single or male single",
                            3: "Male: married / widowed", 4: "Female: single"},
    "other_debtors": {1: "No other debtor", 2: "Co-applicant", 3: "Guarantor"},
    "present_residence": {1: "1. Under 1 year", 2: "2. 1 to 4 years", 3: "3. 4 to 7 years", 4: "4. 7+ years"},
    "property": {1: "1. Unknown / none", 2: "2. Car or other", 3: "3. Savings agreement / life insurance",
                 4: "4. Real estate"},
    "other_installment_plans": {1: "Bank", 2: "Stores", 3: "No other plans"},
    "housing": {1: "For free", 2: "Rent", 3: "Own"},
    "number_credits": {1: "1. One", 2: "2. Two or three", 3: "3. Four or five", 4: "4. Six or more"},
    "job": {1: "1. Unemployed / unskilled non-resident", 2: "2. Unskilled resident",
            3: "3. Skilled employee / official", 4: "4. Manager / self-employed / highly qualified"},
    "people_liable": {1: "3 or more", 2: "0 to 2"},
    "telephone": {1: "No", 2: "Yes"},
    "foreign_worker": {1: "Yes", 2: "No"},
}

# Small purposes (under 30 loans each) are pooled for the model and some charts.
PURPOSE_GROUP = {
    "Others": "Others", "Car (new)": "Car (new)", "Car (used)": "Car (used)",
    "Furniture / equipment": "Furniture / equipment", "Repairs": "Repairs", "Retraining": "Retraining",
    "Radio / television": "Other small purposes", "Domestic appliances": "Other small purposes",
    "Education": "Other small purposes", "Vacation": "Other small purposes", "Business": "Other small purposes",
}

# Bands used everywhere (SQL, charts, model, Power BI). Upper bounds are inclusive.
DURATION_BANDS = [(1, 12, "1. Up to 12 months"), (13, 24, "2. 13 to 24 months"),
                  (25, 36, "3. 25 to 36 months"), (37, 999, "4. Over 36 months")]
AMOUNT_BANDS = [(0, 1499, "1. Under 1,500"), (1500, 2999, "2. 1,500 to 2,999"),
                (3000, 5999, "3. 3,000 to 5,999"), (6000, 10**9, "4. 6,000+")]
AGE_BANDS = [(18, 25, "18-25"), (26, 35, "26-35"), (36, 45, "36-45"), (46, 60, "46-60"), (61, 120, "61+")]

INT_COLUMNS = ["duration_months", "amount", "age"]


def band(value: int, bands: list[tuple[int, int, str]]) -> str:
    for low, high, label in bands:
        if low <= value <= high:
            return label
    raise ValueError(f"value out of range: {value}")


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    missing = set(RENAME) - set(raw.columns)
    if missing:
        raise ValueError(f"source is missing columns {sorted(missing)}")
    df = raw.rename(columns=RENAME)[list(RENAME.values())].copy()
    df = df.apply(lambda s: s.astype(str).str.strip().astype(int))

    out = pd.DataFrame({"loan_id": range(1, len(df) + 1)})
    out["is_default"] = (df["credit_risk"] == 0).astype(int)  # source: 0 = bad, 1 = good
    out["outcome"] = out["is_default"].map({1: "Default", 0: "Repaid"})
    for col in INT_COLUMNS:
        out[col] = df[col].to_numpy()
    for col, labels in CODES.items():
        unknown = set(df[col].unique()) - set(labels)
        if unknown:
            raise ValueError(f"{col} has codes not in the code table: {sorted(unknown)}")
        out[col] = df[col].map(labels).to_numpy()
    out["purpose_group"] = out["purpose"].map(PURPOSE_GROUP)
    out["duration_band"] = out["duration_months"].map(lambda v: band(v, DURATION_BANDS))
    out["amount_band"] = out["amount"].map(lambda v: band(v, AMOUNT_BANDS))
    out["age_band"] = out["age"].map(lambda v: band(v, AGE_BANDS))
    out["monthly_amount"] = (out["amount"] / out["duration_months"]).round(2)
    return out


def validate(df: pd.DataFrame) -> list[str]:
    """Return a list of problems; empty means the data is good."""
    problems = []

    def check(ok: bool, msg: str) -> None:
        if not ok:
            problems.append(msg)

    check(df["loan_id"].is_unique, "loan_id is not unique")
    check(not df.isna().any().any(), "there are missing values after cleaning")
    for col, labels in CODES.items():
        bad = set(df[col].unique()) - set(labels.values())
        check(not bad, f"{col} has unexpected values {sorted(bad)}")
    check(set(df["is_default"].unique()) <= {0, 1}, "is_default is not 0/1")
    check(df["duration_months"].between(1, 120).all(), "duration_months outside 1..120")
    check((df["amount"] > 0).all(), "amount must be positive")
    check(df["age"].between(18, 100).all(), "age outside 18..100")
    check(((df["is_default"] == 1) == (df["outcome"] == "Default")).all(), "outcome disagrees with is_default")
    return problems
