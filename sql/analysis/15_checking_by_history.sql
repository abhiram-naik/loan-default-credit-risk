-- Q15. The two strongest factors together: checking-account status x credit history.
SELECT
    checking_account,
    credit_history,
    COUNT(*)                            AS loans,
    SUM(is_default)                     AS defaults,
    ROUND(100.0 * AVG(is_default), 2)   AS default_rate_pct
FROM loans
GROUP BY checking_account, credit_history
ORDER BY checking_account, credit_history;
