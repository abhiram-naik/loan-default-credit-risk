# Loan Default and Credit Risk Analysis

![CI](https://github.com/abhiram-naik/loan-default-credit-risk/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)
![scikit-learn](https://img.shields.io/badge/scikit--learn-WoE%20scorecard-F7931E?logo=scikitlearn&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-dashboard-F2C811?logo=powerbi&logoColor=black)

An end-to-end credit risk project on **1,000 consumer loans** from a southern German bank (the corrected
**UCI South German Credit** data). The questions a lending team asks: **which applicants default, how do we
score new applicants, and where should the approval cut-off be?**

**Headline:** the **bank relationship** is the strongest signal: applicants without a checking account
default at **49%** vs **12%** for those with a healthy account (Information Value 0.66). Past repayment,
savings, loan duration and purpose follow. A **Weight-of-Evidence logistic-regression scorecard** (500
points = even odds, +20 points doubles them) reaches **test ROC AUC 0.753 / Gini 0.51**, practically equal to
a gradient-boosting benchmark (0.758), and its **riskiest 30% of applicants hold 55% of defaults**. The key
business lesson: the data over-samples bad loans (30% vs about 5% in reality). A cut-off tuned on the raw
sample would **reject 60% of applicants**; corrected to the real default rate, the cost-optimal cut-off
**approves 91%**.

> Stack: Python (pandas) for decoding and validation, **SQL (DuckDB)** for 15 business questions,
> **WoE / Information Value** and chi-square tests (SciPy), a **scikit-learn** scorecard with leakage-free
> cross-validation, matplotlib charts, a **Power BI** dashboard, pytest + GitHub Actions for tests and a
> reproducibility check.

---

## Key findings

All numbers are computed by the code in this repo. The full, auto-generated write-up is in
[`reports/FINDINGS.md`](reports/FINDINGS.md). Default rates are for comparison between groups: the sample
deliberately contains 30% defaults.

| # | Finding | Evidence |
|---|---|---|
| 1 | **No checking account: 49.3% default** vs 11.7% with 200 DM+ or a salary account (4.2x). Strongest factor of 20 (IV 0.66) | `sql/analysis/02`, `factor_significance` |
| 2 | **Past behaviour repeats:** past delays 62.5%, all credits at this bank repaid 17.1%. With no checking account and past delays: **77%**; healthy account and clean history: **6.5%** | `sql/analysis/03`, `15` |
| 3 | **Long loans are riskier:** up to 12 months 21.2%, over 36 months **51.7%**; loans of 6,000+ 45.6% | `sql/analysis/05`, `06`, `09` |
| 4 | No savings 36.0% vs 16.7% with 100 DM+; under a year in the job 40.7%; new-car loans safest (16.5%), repairs riskiest (44.0%) | `sql/analysis/04`, `07`, `08` |
| 5 | **A guarantor helps (19.2%), a co-applicant does not (43.9%)** | `sql/analysis/10` |
| 6 | **Surprise that survives the correction:** real-estate owners (43.5%) and home owners (41.1%) default more than people with no property (21.3%) or renters (26.1%). They borrow more and for longer. Left out of the scorecard | `sql/analysis/10` |
| 7 | **Scorecard:** test AUC 0.753, Gini 0.51, KS 0.40 (CV AUC 0.785 ± 0.026); gradient boosting only 0.758. Grades A-E calibrated: 7% to 63% actual default | `sql/analysis/12`, `13`, `model.py` |
| 8 | **Cut-off:** with the 5:1 cost matrix, the sample says cut-off 545 (approve 40%); re-weighted to the real ~5% default rate it is **495 (approve 91%)**, approved book defaults at about 3.5% | `sql/analysis/14` |
| 9 | **Fairness:** age is not a model input, yet at cut-off 495 **11% of 18-25 year olds who repaid** would be rejected vs 4% of 46-60 year olds | `model_fairness_check` |

**Recommendations (hypotheses to test, not proven causes):** put checking-account status and history with the
bank at the centre of the decision; require more evidence for loans over 36 months; ask for a guarantor
rather than a co-applicant; set the cut-off only after correcting for the real default rate; keep property
and housing out of the score until their pattern is understood; review the age gap before any real use.

## Charts

| | |
|---|---|
| ![Checking account](reports/figures/01_default_by_checking_account.png) | ![Credit history](reports/figures/02_default_by_credit_history.png) |
| ![Duration](reports/figures/03_default_by_duration.png) | ![Information value](reports/figures/04_information_value.png) |
| ![Scorecard points](reports/figures/05_scorecard_points.png) | ![Gains](reports/figures/06_model_gains.png) |
| ![Risk grades](reports/figures/07_risk_grades.png) | ![Cut-off strategy](reports/figures/08_cutoff_strategy.png) |
| ![Fairness](reports/figures/09_fairness_by_age.png) | |

## Power BI dashboard

Three pages, built on the pipeline's output files: [`powerbi/LoanDefaultCreditRisk.pbix`](powerbi/LoanDefaultCreditRisk.pbix).
The overview page has purpose, duration and age-band filters that slice every chart.

**Portfolio overview: who fails to repay?**
![Power BI portfolio overview](powerbi/screenshots/01_portfolio_overview.png)

**Risk drivers: what separates good loans from bad?**
![Power BI risk drivers](powerbi/screenshots/02_risk_drivers.png)

**Scorecard and cut-off: scoring applicants and setting the cut-off**
![Power BI scorecard and cut-off](powerbi/screenshots/03_scorecard_and_cutoff.png)

[`powerbi/DASHBOARD_SPEC.md`](powerbi/DASHBOARD_SPEC.md) has the data model, every visual and a check table
showing the dashboard numbers match the Python results; [`powerbi/measures.dax`](powerbi/measures.dax) has the
DAX measures.

## Why this dataset, and why the "South German" version?

The Statlog German Credit file is one of the most used credit datasets, but its code table is wrong for 8 of
20 attributes (Groemping, 2019). In that version "no checking account" looks like the **safest** group; in the
corrected data it is the **riskiest**. Using the corrected file, and being able to explain why, is the kind of
data-quality check a credit team expects. Licence CC BY 4.0, pinned and checksum-verified: see
[`data/README.md`](data/README.md).

## Statistics: which factors matter?

For each of 20 factors: **Information Value** (the credit-industry measure of how well a factor separates
good from bad loans), **Weight of Evidence** per group, a **chi-square test** and **Cramer's V**.
Five factors are useless (IV < 0.02): number of credits at this bank, job, telephone, years at the current
address and number of dependants. See `reports/tables/factor_significance.csv` and `woe_by_group.csv`.

## The scorecard

1. Each feature is grouped (bands for duration and amount; small purposes pooled).
2. Each group is replaced by its **Weight of Evidence**, learned on training data only. A custom
   scikit-learn transformer (`WoEEncoder`) sits inside the pipeline, so every cross-validation fold learns its
   own WoE and nothing leaks.
3. A logistic regression on the 10 WoE features gives one weight per feature.
4. Weights x WoE become whole **points** (`reports/tables/scorecard_points.csv`): 500 = even odds of
   repaying, every 20 points doubles the odds. A loan officer can add an applicant's score by hand.

| Metric (held-out 25% test set, 250 loans) | Value |
|---|---|
| ROC AUC / Gini | **0.753 / 0.51** (5-fold CV on training data: 0.785 ± 0.026) |
| KS statistic | 0.40 |
| Gradient-boosting benchmark, same features | AUC 0.758 |
| Adding property + housing back (CV AUC) | 0.783: no gain, so they stay out |

**Feature choices.** IV of 0.02 or more; **age, personal status / sex and foreign-worker status excluded**
(protected characteristics); property and housing excluded (counter-intuitive direction, no accuracy gain).
Every loan's score is **out-of-fold**, so no loan is scored by a model that trained on it.

**From sample to reality.** Probabilities learned on a 30%-default sample are too high for a bank with ~5%
defaults. `pd_population` applies the standard prior-shift correction, and the cut-off analysis re-weights
defaults and repaid loans to the real mix. Without this step the "optimal" cut-off would turn away half of
all good customers.

## How it works

```
SouthGermanCredit.asc   (UCI, CC BY 4.0, pinned commit, checksum-verified)
          │  extract.py     download + verify SHA-256
          ▼
     transform.py           decode integer codes with the corrected code table,
          │                 flip target, bands, validation
          ▼
  stats.py + model.py       IV, WoE, chi-square, Cramer's V for 20 factors;
          │                 WoE scorecard: test metrics, GBM benchmark, points table,
          │                 out-of-fold PD / score / grade, real-world PD
          ▼
     load.py ──► data/processed/*.csv   (loans + loan_scores, used by Power BI)
          │  └─► DuckDB warehouse + views (sql/views.sql)
          ▼
     queries.py             15 business-question SQL files in sql/analysis/ → reports/tables/
          │                 cost-optimal cut-off from table 14 → fairness check
          ▼
  charts.py + report.py     → reports/figures/*.png and reports/FINDINGS.md
```

`FINDINGS.md` is generated from the results, so the write-up can never drift from the numbers.
CI re-runs the whole pipeline from the original source and fails if any table or finding changes.

### SQL techniques used
`UNPIVOT` (eight factors into long format), window functions (`SUM(SUM(x)) OVER ()` and `PARTITION BY` for
shares, running totals for cumulative gains), CTEs, `range()` to generate the cut-off grid, `CROSS JOIN`
of cut-offs x loans for the strategy table, `FILTER (WHERE ...)` conditional aggregation, `MEDIAN`, `NULLIF`.

## Project structure

```
credit_risk/            Python package: extract, transform, stats, model, load, queries, charts, report, pipeline
sql/views.sql           v_loan_risk (loans + scores), v_factor_long (unpivoted factors)
sql/analysis/01..15     one file per business question, each with a header comment
data/processed/         decoded loan table and model scores (CSV)
reports/                FINDINGS.md, figures/, tables/
notebooks/              analysis_walkthrough.ipynb (executed, with outputs)
powerbi/                LoanDefaultCreditRisk.pbix, dashboard spec, DAX measures, screenshots
tests/                  54 tests: decoding, validation, WoE/IV by hand, SQL on a hand-made fixture, model, real-data checks
```

## Run it

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m credit_risk.pipeline                        # downloads the source once (48 KB)
pytest
```

Offline? `python -m credit_risk.pipeline --from-processed` uses the committed CSV.

## Caveats
Historical loans (1973 to 1975) from one bank; only approved applicants (no reject inference); bad loans
over-sampled; amounts are a transformation of the real values, so no money-based loss estimates; 1,000 loans,
so small groups are uncertain (counts are always shown); every finding is an association, not a cause.

## License
Code: MIT. Data: South German Credit, UCI Machine Learning Repository, CC BY 4.0 (corrected coding by
U. Groemping, 2019; original data H. Hofmann). The processed tables in `data/processed/` are derived from it.
