-- Q1. Headline numbers for the whole sample.
-- Amounts are in the source's units (Groemping 2019: a monotonic transformation of the real
-- amounts), so they are compared with each other, never quoted as currency.
SELECT
    COUNT(*)                                                         AS loans,
    SUM(is_default)                                                  AS defaults,
    ROUND(100.0 * AVG(is_default), 2)                                AS default_rate_pct,
    SUM(amount)                                                      AS total_amount,
    ROUND(AVG(amount), 1)                                            AS avg_amount,
    MEDIAN(amount)                                                   AS median_amount,
    ROUND(AVG(duration_months), 1)                                   AS avg_duration_months,
    SUM(amount) FILTER (WHERE is_default = 1)                        AS defaulted_amount,
    ROUND(100.0 * SUM(amount) FILTER (WHERE is_default = 1) / SUM(amount), 2) AS defaulted_amount_share_pct,
    ROUND(AVG(amount) FILTER (WHERE is_default = 1), 1)              AS avg_amount_defaults,
    ROUND(AVG(amount) FILTER (WHERE is_default = 0), 1)              AS avg_amount_repaid,
    MEDIAN(duration_months) FILTER (WHERE is_default = 1)            AS median_duration_defaults,
    MEDIAN(duration_months) FILTER (WHERE is_default = 0)            AS median_duration_repaid
FROM loans;
