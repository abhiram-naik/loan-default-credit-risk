-- Q4. Default rate by loan purpose (detailed; groups under 30 loans are pooled in the model).
SELECT
    purpose,
    COUNT(*)                                                       AS loans,
    SUM(is_default)                                                AS defaults,
    ROUND(100.0 * AVG(is_default), 2)                              AS default_rate_pct,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)             AS loan_share_pct,
    ROUND(100.0 * SUM(is_default) / SUM(SUM(is_default)) OVER (), 2) AS default_share_pct,
    ROUND(AVG(amount), 1)                                          AS avg_amount,
    ROUND(AVG(duration_months), 1)                                 AS avg_duration_months
FROM loans
GROUP BY purpose
ORDER BY default_rate_pct DESC, purpose;
