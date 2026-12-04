# Data

## Source
**South German Credit** (UCI Machine Learning Repository, datasets
[522](https://archive.ics.uci.edu/dataset/522/south+german+credit) and
[573](https://archive.ics.uci.edu/dataset/573), DOI [10.24432/C5X89F](https://doi.org/10.24432/C5X89F)),
file `SouthGermanCredit.asc`.

- **License:** [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/),
  as stated on the UCI dataset page. The processed tables in `processed/` are derived from it and carry the
  same attribution.
- **Attribution:** South German Credit [Dataset] (2019), UCI Machine Learning Repository. Corrected coding by
  Ulrike Groemping, *South German Credit Data: Correcting a Widely Used Data Set*, Reports in Mathematics,
  Physics and Chemistry, Report 04/2019, Beuth University of Applied Sciences Berlin.
  Original data: Hans Hofmann, University of Hamburg.
- **Where the pipeline downloads it from:** a public copy of the UCI file in
  [aws-samples/amazon-sagemaker-credit-risk-prediction-explainability-bias-detection](https://github.com/aws-samples/amazon-sagemaker-credit-risk-prediction-explainability-bias-detection)
  (`bias-mitigation/data/SouthGermanCredit.asc`), pinned to commit `b6212b6ac4b83e79a0e21353b0c563c4d37dac8c`,
  because a pinned Git commit never changes. An independent copy in
  [iancovert/sage](https://github.com/iancovert/sage) (`data/SouthGermanCredit.asc`) is byte-for-byte identical.
- **SHA-256:** `5f363343f356ca38a0236baab849e472846399b2176ccc5bd686483dd8a7562f` (47,940 bytes). The pipeline
  refuses to run if the downloaded file does not match.

## What it is
1,000 consumer loans from a large regional bank in southern Germany, 1973 to 1975: 700 repaid as agreed
("good") and 300 not ("bad"). 20 attributes about the applicant and the loan, coded as integers.

Things to know before reading any number (from Groemping, 2019):
- **Bad loans are heavily over-sampled.** The bank's real rate of bad loans was about 5%, not 30%.
- **Only approved loans are included.** Every debtor had already passed the bank's checks.
- **`hoehe` (amount) is a monotonic transformation of the real amount**, so amounts are compared with each
  other but never quoted as currency.
- **Sex cannot be recovered:** code 2 of `famges` covers both single men and non-single women.

## Why not the "Statlog German Credit" file?
That much more widely used file (UCI dataset 144) has a wrong code table: the levels of 8 of the 20
attributes are mixed up. For example, the group documented there as "no checking account" is really
"200 DM or more / salary account", which produced the famous but wrong finding that people without a
checking account are the safest borrowers. This project uses Groemping's corrected code table.

## Folders
| Folder | Content | In git? |
|---|---|---|
| `raw/` | The original `SouthGermanCredit.asc`, downloaded by `python -m credit_risk.pipeline` | No |
| `processed/` | Clean tables as CSV (input for SQL and Power BI) | Yes |
| `warehouse.duckdb` | DuckDB database rebuilt on every run | No |

## Processed tables
| Table | Rows | Grain |
|---|---|---|
| `loans` | 1,000 | one loan: decoded attributes, `is_default`, bands |
| `loan_scores` | 1,000 | one loan: out-of-fold default probability (sample and real-world), scorecard score, risk decile (1 = riskiest 10%) and grade (A safest ... E) |

## Cleaning applied (`credit_risk/transform.py`)
| Raw issue | What the code does |
|---|---|
| German column names (`laufkont`, `moral`, `verw` ...) | Renamed to English (`checking_account`, `credit_history`, `purpose` ...) |
| Every attribute is an integer code | Decoded with the corrected code table; an unknown code stops the pipeline |
| Target `kredit`: 1 = good, 0 = bad | Flipped to `is_default` (1 = bad) and `outcome` (Default / Repaid) |
| `rate` (instalment as % of income): code 1 is the **heaviest** burden | Labels numbered by burden, not by code (`1. Under 20%` ... `4. 35% or more`) |
| Labels like "None" would be read as missing by pandas | Written as "No other debtor" / "No other plans" |
| 5 purposes with under 30 loans each | Kept in detail for SQL; pooled as "Other small purposes" for the model |
| No row ID | `loan_id` 1..1000 in file order |
| No grouping columns | Added `duration_band`, `amount_band`, `age_band`, `purpose_group`, `monthly_amount` |

`validate()` then checks: unique IDs, no missing values, every label in its code table, value ranges
(duration 1-120 months, amount > 0, age 18-100), and that `outcome` agrees with `is_default`.
