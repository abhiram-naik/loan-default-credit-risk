-- Q14. Where should the approval cut-off be? Approve when score >= cut-off.
-- Cost matrix published with the data: approving a loan that defaults costs 5, rejecting a loan
-- that would have been repaid costs 1. Costs are per 100 applicants.
-- "sample" columns use the 1,000 loans as they are (30% defaults). "population" columns re-weight
-- defaults and repaid loans to the bank's real mix (about 5% defaults), because the sample
-- deliberately over-represents defaults.
WITH cutoffs AS (
    SELECT * FROM range(440, 585, 5) t(cutoff)
),
w AS (
    SELECT 0.05 / 0.30 AS w_bad, 0.95 / 0.70 AS w_good
),
counts AS (
    SELECT
        c.cutoff,
        COUNT(*)                                                       AS loans,
        SUM(CASE WHEN r.score >= c.cutoff THEN 1 ELSE 0 END)                                 AS approved,
        SUM(CASE WHEN r.score >= c.cutoff AND r.is_default = 1 THEN 1 ELSE 0 END)            AS bad_approved,
        SUM(CASE WHEN r.score >= c.cutoff AND r.is_default = 0 THEN 1 ELSE 0 END)            AS good_approved,
        SUM(CASE WHEN r.score <  c.cutoff AND r.is_default = 0 THEN 1 ELSE 0 END)            AS good_rejected,
        SUM(r.is_default)                                              AS bads,
        SUM(1 - r.is_default)                                          AS goods
    FROM cutoffs c CROSS JOIN v_loan_risk r
    GROUP BY c.cutoff
)
SELECT
    cutoff,
    approved,
    ROUND(100.0 * approved / loans, 1)                                         AS approval_rate_sample_pct,
    ROUND(100.0 * bad_approved / NULLIF(approved, 0), 2)                       AS approved_default_rate_sample_pct,
    ROUND(100.0 * good_rejected / goods, 1)                                    AS good_borrowers_rejected_pct,
    ROUND(100.0 * bad_approved / bads, 1)                                      AS defaults_approved_pct,
    ROUND(100.0 * (5 * bad_approved + 1 * good_rejected) / loans, 1)           AS cost_per_100_sample,
    ROUND(100.0 * (w_bad * bad_approved + w_good * good_approved) / loans, 1)  AS approval_rate_population_pct,
    ROUND(100.0 * w_bad * bad_approved / NULLIF(w_bad * bad_approved + w_good * good_approved, 0), 2)
                                                                               AS approved_default_rate_population_pct,
    ROUND(100.0 * (5 * w_bad * bad_approved + 1 * w_good * good_rejected) / loans, 1) AS cost_per_100_population
FROM counts, w
ORDER BY cutoff;
