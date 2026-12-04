-- Q12. Does the scorecard rank risk well? Deciles of out-of-fold default probability
-- (1 = riskiest 10%): actual default rate, lift over average, and cumulative share of all
-- defaults captured when reviewing the riskiest loans first.
WITH d AS (
    SELECT
        risk_decile,
        COUNT(*)              AS loans,
        SUM(is_default)       AS defaults,
        MIN(score)            AS min_score,
        MAX(score)            AS max_score,
        AVG(pd_sample)        AS avg_pd
    FROM v_loan_risk
    GROUP BY risk_decile
)
SELECT
    risk_decile,
    loans,
    defaults,
    min_score,
    max_score,
    ROUND(100.0 * avg_pd, 2)                                                   AS avg_predicted_pd_pct,
    ROUND(100.0 * defaults / loans, 2)                                         AS actual_default_rate_pct,
    ROUND((1.0 * defaults / loans) / (SUM(defaults) OVER () * 1.0 / SUM(loans) OVER ()), 2) AS lift,
    ROUND(100.0 * SUM(defaults) OVER (ORDER BY risk_decile) / SUM(defaults) OVER (), 2) AS cumulative_default_capture_pct
FROM d
ORDER BY risk_decile;
