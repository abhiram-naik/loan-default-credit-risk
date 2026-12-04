"""Checks on the committed processed data (the files Power BI loads)."""
import pandas as pd

from credit_risk import config, load, transform


def test_processed_loans_are_valid():
    df = load.read_loans()
    assert len(df) == 1000
    assert transform.validate(df) == []
    assert df["is_default"].sum() == 300


def test_every_loan_has_one_score():
    loans = load.read_loans()
    s = pd.read_csv(config.PROCESSED_DIR / "loan_scores.csv")
    assert sorted(s["loan_id"]) == sorted(loans["loan_id"])
    assert s["risk_decile"].value_counts().sort_index().tolist() == [100] * 10
    assert s["risk_grade"].value_counts().sort_index().tolist() == [200] * 5
