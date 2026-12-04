-- Q11. Protected characteristics, reported descriptively only. None of them is a model input.
SELECT
    factor                                                                 AS attribute,
    value,
    COUNT(*)                                                               AS loans,
    SUM(is_default)                                                        AS defaults,
    ROUND(100.0 * AVG(is_default), 2)                                      AS default_rate_pct,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY factor), 2)  AS loan_share_pct
FROM v_factor_long
WHERE factor IN ('age_band', 'personal_status_sex', 'foreign_worker')
GROUP BY factor, value
ORDER BY factor, value;
