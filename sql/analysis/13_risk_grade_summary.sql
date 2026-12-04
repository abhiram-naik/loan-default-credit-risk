-- Q13. Risk grades (A = safest 20% of loans ... E = riskiest 20%): score range, predicted and
-- actual default rate, and share of the lending book. pd_population rescales the sample's 30%
-- default rate to the bank's real rate of about 5% (Groemping 2019).
SELECT
    risk_grade,
    COUNT(*)                                                  AS loans,
    MIN(score)                                                AS min_score,
    MAX(score)                                                AS max_score,
    SUM(is_default)                                           AS defaults,
    ROUND(100.0 * AVG(is_default), 2)                         AS actual_default_rate_pct,
    ROUND(100.0 * AVG(pd_sample), 2)                          AS avg_pd_sample_pct,
    ROUND(100.0 * AVG(pd_population), 2)                      AS avg_pd_population_pct,
    SUM(amount)                                               AS amount,
    ROUND(100.0 * SUM(amount) / SUM(SUM(amount)) OVER (), 2)  AS amount_share_pct
FROM v_loan_risk
GROUP BY risk_grade
ORDER BY risk_grade;
