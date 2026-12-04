-- Q10. Guarantees, collateral and other obligations, in one long table.
SELECT
    factor,
    value,
    COUNT(*)                                                               AS loans,
    SUM(is_default)                                                        AS defaults,
    ROUND(100.0 * AVG(is_default), 2)                                      AS default_rate_pct,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY factor), 2)  AS loan_share_pct
FROM v_factor_long
WHERE factor IN ('other_debtors', 'property', 'housing', 'other_installment_plans', 'installment_rate')
GROUP BY factor, value
ORDER BY factor, value;
