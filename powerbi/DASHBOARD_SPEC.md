# Power BI dashboard: LoanDefaultCreditRisk.pbix

A 3-page report built on the files the Python pipeline writes: the row-level loan table with its
out-of-fold scores (`data/processed/`) and the result tables (`reports/tables/`).

## Data model

Eight import tables, each loaded with Power Query (`Csv.Document`, `PromoteHeaders`, types set with the
`en-US` culture so decimals parse the same on any PC locale). There are no relationships: every visual reads
one table, so nothing can double-count.

| Table | Source | Added in Power Query |
|---|---|---|
| Loans | `data/processed/loans.csv` joined to `loan_scores.csv` on `loan_id` | Readable band labels without the "1. " sort prefix (Checking Account, Credit History, Duration, Amount Band, Savings Band, Employment, Instalment Burden, Property Type), each sorted by the original prefixed column |
| Factors | `factor_significance.csv` | Role: In the scorecard / Protected: not used / Left out: counter-intuitive / Not useful (IV < 0.02) |
| Lift | `12_model_lift_by_decile.csv` | Decile label (D1 = riskiest) |
| Grades | `13_risk_grade_summary.csv` | Grade label with score range, e.g. "A (568-639)" |
| Cutoff | `14_cutoff_strategy.csv` | |
| Fairness | `model_fairness_check.csv` | Group label |
| Metrics | `model_metrics.csv` | |
| Scorecard | `scorecard_points.csv` | Attribute label, e.g. "Checking account: No checking account" |

Measures are in [`measures.dax`](measures.dax). KPI cards use text measures built with `FORMAT()` so they
show exact values (for example "49% vs 12%").

## Pages

### 1. Portfolio overview: "Loan default: who fails to repay?"
- Slicers: purpose, duration, age band. They filter every visual on the page.
- Cards: loans, defaults, default rate, no-checking-account vs 200 DM+ default rate, over-36-months vs
  up-to-12-months default rate.
- Columns: default rate by checking account, by credit history, by duration. Bars: by purpose.

### 2. Risk drivers: "What separates good loans from bad?"
- Bar: Information Value for all 20 factors, coloured by how each one is used (blue = in the scorecard,
  grey = protected, red = left out as counter-intuitive, light = not useful).
- Columns: default rate by savings, time in current job, other debtors / guarantors, loan amount, and the
  property "surprise" (red, left out of the score).
- Matrix: default rate for checking account x credit history.

### 3. Scorecard and cut-off: "Scoring applicants and setting the cut-off"
- Cards: test ROC AUC (Gini), gradient-boosting benchmark AUC, share of defaults in the riskiest 30%,
  best cut-off on the raw sample, best cut-off at the real ~5% default rate.
- Clustered columns: predicted vs actual default rate by risk grade A-E.
- Line: expected cost per 100 applicants by cut-off, raw sample (red) vs real mix (blue).
- Matrix: the scorecard points for every answer.
- Matrix: fairness at the real-mix cut-off (approval rate and good borrowers rejected, by age band,
  personal status / sex and foreign-worker status).

## Check: dashboard numbers match the Python results

| Number | Dashboard | Source |
|---|---|---|
| Loans / defaults | 1,000 / 300 | `01_portfolio_kpis.csv` |
| Default rate, no checking account vs 200 DM+ | 49% vs 12% | `02_default_by_checking_account.csv` (49.27, 11.68) |
| Default rate, over 36 vs up to 12 months | 52% vs 21% | `05_default_by_duration.csv` (51.72, 21.17) |
| Information Value, checking account | 0.66 | `factor_significance.csv` (0.6591) |
| Test ROC AUC (Gini) | 0.753 (0.51) | `model_metrics.csv` |
| Defaults in the riskiest 30% | 55% | `12_model_lift_by_decile.csv` (54.67) |
| Best cut-off, raw sample | 545 (approves 40%) | `14_cutoff_strategy.csv` |
| Best cut-off, real mix | 495 (approves 91%) | `14_cutoff_strategy.csv` |

## Refreshing on another PC

The CSV paths in Power Query point to the folder where the report was built. After cloning, open the
.pbix, go to **Transform data > Data source settings > Change source** and point each file at your own copy,
then **Refresh**. Run `python -m credit_risk.pipeline` first if you changed the analysis.
