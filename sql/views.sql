-- v_loan_risk: every loan joined to its out-of-fold model score (each loan is scored by a model
-- that never trained on it).
CREATE OR REPLACE VIEW v_loan_risk AS
SELECT l.*, s.pd_sample, s.pd_population, s.score, s.risk_decile, s.risk_grade
FROM loans l
JOIN loan_scores s USING (loan_id);

-- v_factor_long: the main categorical factors unpivoted to (loan, factor, value), so several
-- factors can be summarised with one GROUP BY.
CREATE OR REPLACE VIEW v_factor_long AS
SELECT loan_id, is_default, amount, factor, value
FROM (
    UNPIVOT (SELECT loan_id, is_default, amount, other_debtors, property, housing,
                    other_installment_plans, installment_rate, age_band, personal_status_sex,
                    foreign_worker FROM loans)
    ON other_debtors, property, housing, other_installment_plans, installment_rate,
       age_band, personal_status_sex, foreign_worker
    INTO NAME factor VALUE value
);
