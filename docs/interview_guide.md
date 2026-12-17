# ResolveIQ interview guide

## 30-second introduction

“I built ResolveIQ to show how a service desk can measure workload and handle new tickets in the same application. I converted 141,712 updates into 24,918 incident histories, built a React and FastAPI ticket workflow, and compared twelve machine learning candidates. The ticket classifier scored 80.9% accuracy after controlling for repeated training text. The knowledge assistant retrieves troubleshooting steps and lets users inspect the source.”

## 90-second explanation

“An incident may pass through several people and produce many updates. My first decision was to keep events and incidents at separate levels. I used pandas to clean the event log and SQLite to compute business metrics. The median resolution time was around 22 hours, but the mean was 178 hours. That difference led me to show percentiles and inspect missing cases.

“I built the interface in React and exposed the data through FastAPI. The historical database opens read-only. A second database stores synthetic tickets and their activity history. Both writes commit together, so a failed history insert rolls back a status change.

“For text classification I grouped equivalent descriptions during validation and kept the publisher’s test split. Accuracy fell from 84.2% to 80.9% when repeated training texts were excluded. I also evaluated an incident flag classifier and a duration estimator. The duration model improved median absolute error, but its negative R-squared showed that the long tail remains a problem.

“Finally, I added local semantic retrieval with a compact MiniLM encoder. The interface shows the source article and can decline unrelated questions. I tested API failures, data isolation and browser workflows. My next priorities would be authorization and evaluation on independent support queries.”

## Architecture walkthrough

Start with [the diagrams](architecture.md). Follow a React form through the Fetch client, FastAPI route, typed schema and service to its SQLite transaction or cached model. Explain how analytics reports are refreshed separately. Distinguish the two historical datasets from the live synthetic queue and the authored knowledge library. End with a failure example, such as a missing model returning 503 while ticket access remains available.

## 40 questions and short answers

### Data engineering

1. **What is the unit of analysis?** An incident represents one case. An event describes a recorded update to that case.
2. **Why keep original files?** Checksums and untouched source rows make it possible to reproduce cleaning decisions and investigate disagreements.
3. **How did you process missing values?** Blank and question-mark incident fields become unknown. Missing resolution timestamps leave duration empty.
4. **How did you order events?** Sort by incident number, update time, update count and original row number. Flag ambiguous histories.
5. **Why avoid summing reassignment counts?** They are cumulative snapshots. The final recorded counter gives the total for that case.
6. **How did you join descriptions and labels?** Validate unique matching IDs within each published split and perform a one-to-one merge.
7. **Can the two public sources be joined?** They have separate identifiers and no established mapping. They support different analyses.
8. **What was surprising about missingness?** Of 1,556 missing durations, 1,546 had zero recorded reassignments. Comparisons across handoff groups can be biased.

### SQLite and analytics

9. **Why SQLite?** It runs locally without a separate database server and supports transactions, foreign keys and window functions.
10. **Why two databases?** A historical rebuild replaces the snapshot. Keeping live tickets elsewhere preserves their state.
11. **How do repeat loads avoid duplication?** The builder creates a fresh staged database, checks counts and integrity, then replaces the previous snapshot.
12. **How is median computed?** Rank measured durations and average the middle one or two ordered values.
13. **How does the rolling average work?** Fill the calendar between observed dates and average the current day and six preceding days once seven exist.
14. **What does group workload mean?** It counts incidents received at opening. It cannot measure hours worked or utilization.
15. **Why use Spearman correlation?** It compares ranks and can describe a monotonic relationship in skewed data. The measured 0.528 does not prove causation.
16. **What does the SLA indicator mean?** It is the final recorded boolean. A verified policy calendar and deadlines would be needed to establish compliance.

### ML decisions

17. **Why character TF-IDF?** Short character sequences represent technical spellings and multilingual fragments. IDF reduces the weight of common sequences.
18. **How was the text winner chosen?** Compare mean macro F1 across four training-only grouped folds. The linear SVM scored 0.7153.
19. **Why group repeated text?** Equivalent strings in two folds can reward memorization. Normalize Unicode, case and whitespace before grouping.
20. **Why report two test scores?** The original split supports published comparisons. The controlled subset tests descriptions absent from normalized training text.
21. **Why does EOL have zero controlled support?** All 58 published EOL cases overlapped training wording. Its controlled performance is unknown.
22. **Why avoid SVM confidence percentages?** A decision margin alone has no calibrated probability interpretation.
23. **How did you handle time leakage?** Require both opening and final label availability before the next cutoff in training and validation.
24. **Which inputs were safe enough?** Opening hour, weekday and month plus severity recorded at update zero in the opening minute. Later severity stays missing.
25. **Why use dummy models?** They show how much performance comes from guessing a common label or duration without learning features.
26. **Why can 77.5% accuracy mislead?** The forest identified only 36 False cases out of 1,303. Strong True recall dominates accuracy.
27. **Why transform resolution hours?** Log1p compresses the long tail and permits zero. The inverse transform returns nonnegative hours.
28. **How can MAE improve while R² is negative?** Smaller typical errors can coexist with very large misses. Squared error penalizes extreme misses heavily.
29. **What does permutation importance measure?** Shuffle one input and measure validation degradation. Correlated features can share information, complicating attribution.

### Application and testing

30. **How does the frontend handle stale requests?** The shared hook aborts previous fetches when the request key changes or a component unmounts.
31. **Why paginate on the server?** The browser only needs the selected rows and total count. Filtering before pagination preserves the result set.
32. **How are SQL inputs handled?** Values use bound parameters. Sort fields and directions come from an allowlist.
33. **What makes ticket history reliable?** The update and its activity entry share a transaction. A forced insert failure verifies rollback.
34. **How is assignment deterministic?** Count active assigned and in-progress cases by engineer, select the lowest count and break ties by ID.
35. **How do you detect unavailable models?** Check loading and compare the artifact version with the metrics report. An incompatible model produces a service error.
36. **How was browser testing isolated?** Playwright routes ticket calls to a temporary FastAPI instance using its own SQLite file.

### Retrieval and future work

37. **How does retrieval work?** Encode the question and chunks, normalize vectors, rank by cosine similarity and retain one qualifying match per document.
38. **What happens when components fail?** Encoder initialization failure selects TF-IDF. A provider failure returns cited local steps. Weak matches prompt escalation.
39. **Why can perfect Hit@3 coexist with 33.3% precision?** Each query has one labelled answer. A hit earns one relevant result across three fixed positions.
40. **What would you improve first?** Add authentication and record-level authorization before wider access. Then evaluate retrieval on independently written cases and monitor duration errors by cohort.
