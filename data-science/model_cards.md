# ResolveIQ Phase 5 model cards

The three pipelines run locally. Each saved Joblib artifact contains its preprocessing, fitted estimator and version. All candidates used seed 42 where applicable. Selection used validation data only. Structured winners keep their training-window fit so their test results describe the saved artifacts. The exact scores, class supports, calibration bins, package versions, source hashes and input partitions accompany these cards. [Metrics](model_reports/metrics.json) | [Split manifests and plots](model_reports/) | [Inference examples](model_reports/examples.json)

## Ticket category at intake

**Use.** Suggest one of seven published Zenodo labels from a multilingual description for a human reviewer. Unicode normalization, case folding and whitespace normalization precede character TF-IDF (2–5 characters, capped at 35,000 terms). This keeps accents, punctuation, and fragments of technical terms. Each validation fold fits its own vocabulary and IDF.

**Selection.** The 1,572 training tickets contain 951 distinct normalized texts. Four stratified group folds kept equivalent texts together. Mean macro F1 was 0.0675 for the majority dummy, 0.4231 for multinomial Naive Bayes, 0.6829 for balanced logistic regression and 0.7153 for balanced linear SVM. The winning SVM was refit on all 1,572 training tickets. The pipeline emits a category only.

| Test population | N | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | Dummy macro F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Published test split | 657 | 0.842 | 0.820 | 0.802 | 0.810 | 0.840 | 0.050 |
| Overlap-controlled subset | 530 | 0.809 | 0.667 | 0.647 | 0.656 | 0.807 | 0.052 |

Macro scores use the same seven labels and assign zero to undefined scores. Removing normalized training matches removed every one of the 58 published EOL examples. On the six classes represented in the controlled subset, macro F1 is 0.765. Controlled EOL performance is unmeasured. Active Directory F1 is 0.506 on 43 controlled examples. Near duplicates, translations and future label shifts remain possible.

## Inputs and time boundaries for both incident models

**Prediction time.** At the recorded opening minute in the UCI log, use opening hour, weekday (Monday = 0) and month. Read priority, urgency and impact only from a unique update-zero event timestamped in that same minute. There are 11,813 such snapshots for 24,918 incidents. Later severity stays missing even if known at training time. The log cannot resolve ordering within a minute. Feature construction uses the observed opening event independently of later chronology quality flags.

**Exclusions.** Category, subcategory, contact type and location lack equivalent intake validation in the Phase 2 feature dictionary. IDs are keys only. Resolution and closure timestamps, later state and assignment, final counts, recorded flag, and duration are unavailable as intake predictors. A column transformer imputes unknown values and one-hot encodes the six fields. No synthetic records enter training.

**Label availability.** Both final targets come from the last historical snapshot. Conservatively use the latest of closure, last recorded update and known resolution as label-availability time. Train on openings before April 18, 2016 whose labels also precede April 18. Validate on openings from April 18 up to May 9 whose labels precede May 9. The test cohort starts May 9 and allows subsequent follow-up in the extract. This excludes pending outcomes and favors faster completions in training and validation. Test data extends into a sparsely represented later period. The manifests retain IDs for audit.

| Task | Train retained / purged | Validation retained / purged | Test retained |
| --- | ---: | ---: | ---: |
| Recorded flag | 11,042 / 2,727 | 3,577 / 1,934 | 5,638 |
| Measured resolution hours | 10,095 / 2,636 | 3,346 / 1,846 | 5,439 |

## Final recorded SLA indicator

**Use.** Explore associations with a recorded historical flag. Positive means the final indicator was True. The historical deadlines and policy calendars needed to establish breach or compliance are unavailable.

**Selection.** Validation average precision was 0.8803 for the prior dummy, 0.9121 for balanced logistic regression, 0.9221 for the balanced random forest and 0.9169 for XGBoost. True counts were 6,090/11,042 in training, 3,149/3,577 in validation and 4,335/5,638 in test.

**Held out.** The forest scored accuracy 0.7751, precision 0.7738, recall 0.9998, F1 0.8724, ROC-AUC 0.6833 and average precision 0.8657. Dummy average precision was 0.7689 and dummy accuracy was 0.7689. Only 36 of 1,303 False flags were identified. The decision threshold was left at the estimator default.

**Calibration and explanation.** Test Brier score was 0.1863 (dummy 0.2249). In the highest of five quantile bins, mean score was 0.696 while the observed True fraction was 0.890. Inference therefore returns only the predicted flag. Shuffling initial priority reduced validation average precision by 0.0228 on average over five permutations, the largest drop. This measures reliance on priority and its availability in this extract. Correlated severity fields limit attribution to individual inputs.

## Final resolution duration

**Use.** Estimate elapsed clock hours from opening to recorded resolution. The source contains 23,362 measured incidents before temporal purging. Long cases remain in the analysis. The training distribution has skewness 2.08 and a 95th percentile of 393.52 hours.

**Selection.** Validation MAE in hours was 39.27 for the training-median dummy, 28.53 for Ridge, 30.06 for random forest and 29.83 for XGBoost. The three fitted alternatives learn log1p(hours) and invert predictions with a floor of zero. All scores are computed in hours.

| Held-out metric | Ridge | Median dummy |
| --- | ---: | ---: |
| MAE, hours | 134.59 | 140.44 |
| RMSE, hours | 462.27 | 461.63 |
| R-squared | -0.0597 | -0.0567 |
| Median absolute error, hours | 15.99 | 29.32 |

**Errors and explanation.** Among 447 test cases at or above the training 95th percentile, Ridge underestimated duration by 1,153.07 hours on average. MAE was 43.39 hours for the other 4,992 cases. Shuffling initial urgency increased validation MAE the most (0.88 hours), followed by impact (0.58). These small changes measure predictive reliance in this cohort. The long-case errors, negative R-squared and selective missing resolution times limit the estimate's usefulness for scheduling or making commitments.
