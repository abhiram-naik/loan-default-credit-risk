-- Q3. Default rate by credit history. In the corrected data, past delays and critical accounts are the riskiest, as expected.
SELECT
    credit_history,
    COUNT(*)                                                       AS loans,
    SUM(is_default)                                                AS defaults,
    ROUND(100.0 * AVG(is_default), 2)                              AS default_rate_pct,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)             AS loan_share_pct,
    ROUND(100.0 * SUM(is_default) / SUM(SUM(is_default)) OVER (), 2) AS default_share_pct,
    ROUND(AVG(amount), 1)                                          AS avg_amount,
    ROUND(AVG(duration_months), 1)                                 AS avg_duration_months
FROM loans
GROUP BY credit_history
ORDER BY credit_history;
