-- Q9. Duration x amount: is it long loans, big loans, or both? (Power BI matrix / heatmap.)
SELECT
    duration_band,
    amount_band,
    COUNT(*)                            AS loans,
    SUM(is_default)                     AS defaults,
    ROUND(100.0 * AVG(is_default), 2)   AS default_rate_pct
FROM loans
GROUP BY duration_band, amount_band
ORDER BY duration_band, amount_band;
