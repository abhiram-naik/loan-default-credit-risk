import pandas as pd
import pytest

from credit_risk import transform


def test_clean_keeps_every_row_and_validates(loans):
    assert len(loans) == 8
    assert transform.validate(loans) == []
    assert list(loans["loan_id"]) == list(range(1, 9))


def test_target_is_flipped_to_default(loans):
    # Source: kredit 0 = bad, 1 = good. Here: is_default 1 = bad.
    assert list(loans["is_default"]) == [1, 1, 1, 0, 0, 0, 0, 0]
    assert list(loans["outcome"][:4]) == ["Default", "Default", "Default", "Repaid"]


def test_codes_are_decoded_with_the_corrected_code_table(loans):
    l = loans.set_index("loan_id")
    assert l.loc[1, "checking_account"] == "1. No checking account"
    assert l.loc[4, "checking_account"] == "4. 200 DM+ or salary account"
    assert l.loc[1, "credit_history"] == "0. Delays in the past"
    assert l.loc[5, "purpose"] == "Car (new)"
    assert l.loc[2, "purpose"] == "Repairs"
    assert l.loc[3, "other_debtors"] == "Co-applicant"
    assert l.loc[3, "property"] == "4. Real estate"
    assert l.loc[3, "housing"] == "Own"
    assert l.loc[7, "foreign_worker"] == "Yes"


def test_installment_rate_is_numbered_by_burden(loans):
    l = loans.set_index("loan_id")
    assert l.loc[4, "installment_rate"] == "1. Under 20%"     # code 4
    assert l.loc[8, "installment_rate"] == "4. 35% or more"   # code 1


def test_small_purposes_are_pooled(loans):
    l = loans.set_index("loan_id")
    assert l.loc[8, "purpose"] == "Business"
    assert l.loc[8, "purpose_group"] == "Other small purposes"
    assert l.loc[5, "purpose_group"] == "Car (new)"


def test_derived_columns(loans):
    l = loans.set_index("loan_id")
    assert l.loc[1, "duration_band"] == "4. Over 36 months"
    assert l.loc[1, "amount_band"] == "4. 6,000+"
    assert l.loc[1, "age_band"] == "18-25"
    assert l.loc[6, "age_band"] == "61+"
    assert l.loc[4, "monthly_amount"] == pytest.approx(2000 / 12, abs=0.01)


@pytest.mark.parametrize("months,label", [(4, "1. Up to 12 months"), (12, "1. Up to 12 months"),
                                          (13, "2. 13 to 24 months"), (36, "3. 25 to 36 months"),
                                          (72, "4. Over 36 months")])
def test_duration_bands(months, label):
    assert transform.band(months, transform.DURATION_BANDS) == label


def test_band_out_of_range():
    with pytest.raises(ValueError):
        transform.band(10, transform.AGE_BANDS)


def test_unknown_code_is_an_error(raw):
    raw.loc[0, "laufkont"] = "9"
    with pytest.raises(ValueError, match="checking_account"):
        transform.clean(raw)


def test_missing_column_is_an_error(raw):
    with pytest.raises(ValueError, match="kredit"):
        transform.clean(raw.drop(columns=["kredit"]))


def test_validate_catches_bad_data(loans):
    bad = loans.copy()
    bad.loc[0, "loan_id"] = bad.loc[1, "loan_id"]
    bad.loc[2, "savings"] = "Lots"
    bad.loc[3, "amount"] = 0
    bad.loc[4, "outcome"] = "Default"
    problems = " | ".join(transform.validate(bad))
    assert "loan_id is not unique" in problems
    assert "savings has unexpected values ['Lots']" in problems
    assert "amount must be positive" in problems
    assert "outcome disagrees with is_default" in problems


def test_validate_catches_missing_values(loans):
    bad = loans.copy()
    bad.loc[0, "age"] = pd.NA
    assert any("missing" in p for p in transform.validate(bad))
