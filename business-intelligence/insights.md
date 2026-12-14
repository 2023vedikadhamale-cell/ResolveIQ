# ResolveIQ business insights

These results describe the published incident histories and ticket labels. UCI measures use one row per incident. Opening group and category come from the verified initial snapshot. The Zenodo class counts describe a separate population.

| Observation | Supporting data | Business implication | Recommended action | Limitation |
| --- | --- | --- | --- | --- |
| A long tail dominates the resolution average. | Among 23,362 measured incidents, median 22.10 h, mean 178.17 h and 95th percentile 710.52 h. The upper IQR fence of 370.57 h flags 2,383 cases. | A single average gives a poor picture of the typical wait. | Display median and 95th percentile together and review a sample of long cases. | 1,556 durations are unknown. The clock includes waiting time and the fence alone cannot identify data errors. |
| Group 70 receives about half the intake. | 12,788 of 24,918 incidents (51.32%) open in Group 70. Group 20 receives 1,367. | Group 70 is a sensible starting point for a routing review. | Examine whether it serves as a default intake queue. | 912 opening groups are unknown. Intake counts measure neither staffing nor work hours. |
| Incidents with more reassignments tend to have longer durations. | Mean duration is 94.98 h with zero reassignments, 173.32 h with one and 315.63 h with two. Spearman rho is 0.528. | Handoff histories can help select cases for investigation. | Sample comparable incidents and examine time spent waiting between assignments. | Complexity can influence both measures. Of 1,556 missing durations, 1,546 occur in the zero-reassignment group. |
| Recorded openings cluster in three months. | March through May 2016 account for 24,437 of 24,918 openings (98.07%). June has five. | The apparent drop makes year-round demand forecasts unreliable. | Confirm extraction and reporting coverage before comparing staffing across months. | Publication coverage and seasonality cannot be distinguished from this extract. Zero-filled days indicate zero recorded openings. |
| The ticket labels are unevenly represented. | Across the published splits, Support general has 762 examples, Fileservice 684 and EOL 103. | An aggregate score can conceal weak performance on a small class. | In a later evaluation, report per-class recall and test counts for both the published and overlap-controlled test sets. | These multilingual labelled examples do not establish production demand or classifier performance. |

## Statistical evidence

All three exploratory tests use one row per incident and exclude only rows missing the variables used. The tests assume independent incidents. Shared support groups, callers or time periods could weaken that assumption. P-values are unadjusted across the three tests.

| Question | Result | Interpretation |
| --- | --- | --- |
| Does recorded flag distribution vary by initial priority? | Pearson chi-square(3) = 799.458, n = 24,912, p = 5.67e-173, Cramér's V = 0.179. Minimum expected cell count 67.69. | The flag distribution varies with priority. The historical SLA deadline and policy calendar are unavailable, so the flag cannot establish compliance. |
| Do handoff counts and elapsed hours tend to increase together? | Spearman rho = 0.528, n = 23,362, two-sided asymptotic p < 1e-300 (numerical underflow). | Moderate positive rank association. Ties are common and missing durations are concentrated among zero-handoff incidents. The test cannot identify a causal effect. |
| Do duration distributions differ across initial priorities? | Kruskal–Wallis H(3) = 112.066, n = 23,356, p = 3.94e-24. Rank effect estimate (H − k + 1)/(n − k) = 0.00467. | The omnibus test finds a distribution difference with a small overall effect. Group sizes range from 185 to 22,220. Differences in spread or shape can contribute, and the test does not identify individual pairs. |

The synthetic demo has INR 14,250 in fictional labor cost across 12 tickets. Eight of 12 requesters supplied ratings, four favorable (4–5), with a mean of 3.125/5. These figures exercise the dashboard calculations. They provide no evidence of historical cost or employee satisfaction.
