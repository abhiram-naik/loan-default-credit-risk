# Interview notes: Loan Default and Credit Risk

Use these to explain the project in an interview. Numbers come from `reports/FINDINGS.md`.

## 30-second pitch
"I built a credit scorecard on 1,000 consumer loans from a German bank. First I found that the popular version
of this dataset has a wrong code table, so I used the corrected one, which flips a famous finding: people
without a checking account are the riskiest borrowers, not the safest. I answered 15 lending questions in SQL,
ranked 20 factors by Information Value, and built a Weight-of-Evidence logistic-regression scorecard that
turns each applicant into points. It reaches a test AUC of 0.75, the same as gradient boosting, and its
riskiest 30% of applicants hold 55% of defaults. The most important step was business, not modelling: the
sample has 30% bad loans while the bank really had about 5%. A cut-off tuned on the raw sample would reject
60% of applicants; after correcting for the real default rate, the cost-optimal cut-off approves 91%.
I also checked fairness: age isn't an input, but young good borrowers are still rejected more often.
Everything is tested, and CI re-runs the pipeline to prove the numbers are reproducible."

## Why this dataset?
- German Credit is the best-known credit dataset, so interviewers recognise it, and the corrected "South
  German" version lets me show a real data-quality finding.
- Clear licence (CC BY 4.0 on UCI), pinned to a commit and checksum-verified.
- It comes with a published cost matrix (approving a bad loan costs 5x rejecting a good one), so I can make
  a real business decision, not just report accuracy.
- Honest caveats: 1970s data, only approved loans, bad loans over-sampled, amounts transformed.

## Credit-risk vocabulary (know these cold)
| Term | Meaning here |
|---|---|
| PD (probability of default) | The model's probability that a loan goes bad |
| WoE (Weight of Evidence) | ln(% of good loans in a group / % of bad loans in the group). Positive = safer than average |
| IV (Information Value) | Sum over groups of (%good - %bad) x WoE. < 0.02 useless, 0.1-0.3 medium, > 0.3 strong |
| Gini | 2 x AUC - 1. Banks quote Gini; 0.51 here |
| KS | Largest gap between the cumulative score distributions of good and bad loans; 0.40 here |
| PDO (points to double the odds) | 20 here: +20 points = odds of repaying doubled |
| Cut-off | Approve if score >= cut-off |
| Reject inference | Estimating how rejected applicants would have behaved. Impossible here: only approved loans are in the data |

## Design decisions (and why)
| Decision | Why |
|---|---|
| Use the corrected South German data | The Statlog code table mixes up 8 attributes. I checked the counts: the group called "no checking account" there (394 loans) is "200 DM+ / salary account" in the corrected table |
| WoE logistic regression, not a black box | Industry standard for application scorecards: each group gets points a loan officer and a regulator can read. Gradient boosting was only 0.005 AUC better |
| WoE learned inside each CV fold (custom `WoEEncoder` in a sklearn `Pipeline`) | Computing WoE on all data first would leak the target into the features and inflate AUC |
| Features chosen by IV >= 0.02 | Standard screening rule; five factors were useless |
| Age, personal status / sex, foreign worker excluded | Protected characteristics. Still analysed descriptively and used in the fairness check |
| Property and housing excluded | Owners default more (43.5% / 41.1%), which a credit team couldn't defend, and adding them back gave no CV gain (0.785 to 0.783) |
| Held-out 25% test set + 5-fold CV | Test set gives an honest number; CV shows it is stable (± 0.026). Test AUC is a bit below CV: with 250 test loans that is normal noise |
| Prior-shift correction to ~5% defaults | The sample over-samples bad loans 6x. Probabilities and cut-offs must be corrected before any decision |
| Cost matrix for the cut-off, not accuracy | Approving a bad loan costs 5, rejecting a good one costs 1. Accuracy treats them as equal |
| Out-of-fold scores in Power BI | Each loan's score comes from a model that never saw it, so the lift and cut-off tables are not inflated |
| No money-based loss estimates | The source says amounts are a transformation of the real values, so "expected loss in DM" would be made up |
| FINDINGS.md generated from results; CI `git diff`s them | The write-up can't drift from the data, and any logic change shows up |

## Data cleaning I did (good to mention)
1. **Wrong code table in the popular version**: used the corrected table and documented why.
2. **Reversed ordinal code**: for instalment rate, code 1 means the *heaviest* burden (35%+ of income), so
   labels are numbered by burden, not by code.
3. **Target direction**: the source uses 1 = good; I flipped it to `is_default` = 1 for bad, which is what
   every credit metric expects.
4. **"None" turns into missing**: pandas reads the text "None" as NaN, which broke a re-run. Labels became
   "No other debtor" / "No other plans", and a test reads the committed file back.
5. **Small groups**: five purposes have under 30 loans; pooled for the model, shown in detail in SQL.

## Findings to talk about
1. **Checking account**: 49.3% vs 11.7%; IV 0.66, far ahead of everything else.
2. **History x account**: no account + past delays 77% vs healthy account + clean history 6.5%.
3. **Duration**: 21% (up to 12 months) to 52% (over 36 months), rising at every step.
4. **Guarantor vs co-applicant**: 19% vs 44%. A guarantor is an extra payer; a co-applicant may just be
   another borrower in the same household.
5. **The surprise**: owners default more. Likely because they borrow more and for longer (average amount
   4,917 vs 2,153; 27 vs 16 months) and because only approved loans are in the data.
6. **Cut-off**: 545 on the sample (approve 40%) vs 495 at the real mix (approve 91%).

## Likely questions
- **"Why is your AUC only 0.75?"** It's a small, old dataset with 10 coarse features, and gradient boosting on
  the same features doesn't beat it (0.758), so the limit is the data, not the model. The ranking is still useful: the
  riskiest decile defaults at 68%, the safest at 5%.
- **"How would you deploy it?"** Score each applicant, approve above 495 (after checking on current data),
  send a band around the cut-off to manual review, and monitor: population stability (PSI) of scores and
  features, and the actual default rate per grade.
- **"Is it fair?"** Not proven. Age isn't an input, but 11% of young good borrowers would be rejected vs 4%
  for 46-60. Some of that is real risk (shorter job tenure, more often no checking account); a compliance
  review would decide whether it's acceptable.
- **"What would you do with more data?"** Recent loans, rejected applicants (reject inference), real
  amounts and losses (to compute expected loss = PD x LGD x EAD), payment history over time (behaviour
  scorecard), and bureau data.
- **"Why not SMOTE / class weights for the imbalance?"** 30/70 is not very imbalanced, and resampling would
  distort probabilities further. The real issue is the *opposite*: the sample has too many bad loans, so I
  correct the prior instead.

## SQL techniques used
`UNPIVOT`, window functions (`SUM(SUM(x)) OVER ()`, `PARTITION BY`, running totals), CTEs, `range()` to generate
the cut-off grid, `CROSS JOIN` of cut-offs x loans, `FILTER (WHERE ...)`, `MEDIAN`, `NULLIF`.
