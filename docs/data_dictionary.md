# Phase 2 data dictionary

CSV files use UTF-8, an empty field for unknown values, and source-local timestamps at minute precision. The source timezone is unspecified. Each real table has a constant source identifier. UCI incident numbers and Zenodo ticket IDs belong to independent populations.

## Incident events

One row per UCI update. The 36 published columns retain their source names. The two added fields are `source` (uci_498) and `source_row` (one-based CSV record number, excluding the header). The raw record remains retrievable even if a value was invalid. [UCI variable definitions](https://doi.org/10.24432/C57S4H)

| Fields | Type and meaning |
| --- | --- |
| number, incident_state, active | Incident identifier, workflow state, and source active flag (boolean). |
| reassignment_count, reopen_count, sys_mod_count | Nonnegative integer counters for assignment changes, rejected resolutions and record updates as of this event. |
| made_sla | Recorded boolean SLA indicator as of this update. See interpretation below. |
| caller_id, opened_by, sys_created_by, sys_updated_by | Anonymized identifiers for the affected user, reporter, record creator and updater. |
| opened_at, sys_created_at, sys_updated_at | Reported opening time, system creation time and event update time. |
| contact_type, location | Intake channel and affected location. |
| category, subcategory, u_symptom, cmdb_ci | Service classification, more specific classification, reported symptom and affected configuration item. |
| impact, urgency, priority | Published ordinal labels. Impact and urgency range from 1 (high) to 3 (low). Priority ranges from 1 (critical) to 4 (low). |
| assignment_group, assigned_to | Group and engineer assigned at this update. |
| knowledge, u_priority_confirmation, notify | Booleans for knowledge use and priority confirmation, and the notification setting. |
| problem_id, rfc, vendor, caused_by | Associated problem, change request, vendor and causal change request identifiers. |
| closed_code, resolved_by, resolved_at, closed_at | Resolution code, resolver, resolution timestamp and closure timestamp. Enrichment can expose these on early rows. |

## Incident summaries

One row per UCI incident. Events sort by number, update time, update counter, then source row. No aggregation fills a missing initial value from a later row. Only the six columns in `INTAKE_FEATURES` are candidate intake predictors.

| Fields | Definition |
| --- | --- |
| source, number, opened_at | Source, incident key and opening timestamp from the first ordered record. |
| order_uncertain | Chronology warning for missing or indistinguishable order keys, a decreasing update counter or an update before opening. |
| initial_snapshot_available | First ordered row has counter zero and chronology checks pass. This is quality metadata. |
| initial_opening_hour, initial_day_of_week, initial_month | Opening hour (0–23), weekday (Monday = 0) and month (1–12) from opened_at. |
| initial_priority, initial_urgency, initial_impact | Categorical values from the initial snapshot, empty when unavailable. |
| final_resolved_at, final_closed_at | Resolution and closure recorded on the last ordered row. |
| final_resolution_hours, final_closure_hours | Elapsed clock hours from opening to each endpoint. Missing endpoints and negative durations produce null. Resolution after closure also suppresses resolution hours. |
| final_reassignment_count, final_reopen_count | Counters from the last ordered row. Counts are cumulative, so summing events would overcount. |
| final_recorded_sla_indicator | Last ordered made_sla value. All final fields are withheld when order keys are missing or indistinguishable. |

UCI describes made_sla in terms of exceeding a target. Its name suggests meeting a target. The release supplies neither incident-specific deadlines nor a policy calendar. Across 9,114 incidents the flag changes during the history. Final True and False both occur at zero elapsed resolution hours. Preserve polarity as published and leave historical compliance and breach targets unavailable. [UCI metadata](https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log)

## Support tickets

One row per published Zenodo ticket. `source` is zenodo_7648117. `id` is the publisher key, `text` is the original multilingual description, `category_truth` is its label, and `split` is train or test. Text and label IDs must be unique and match within each split.

`exact_text_overlap` marks either split when the original string appears in both. `normalized_text_overlap` compares Unicode NFKC, case-folded text with whitespace collapsed. `evaluation_eligible` selects test rows with no normalized training match. Use only text as the classifier input. The flags do not detect paraphrases or translations.

## Synthetic application demo

All seven files in data/synthetic have source = synthetic_demo. IDs prefixed DEMO are local keys. Seed 42 reproduces the demo. The INR rate and SLA targets are fictional assumptions.

| File | Fields besides source |
| --- | --- |
| departments.csv | department_id, name |
| employees.csv, engineers.csv | employee_id or engineer_id, display_name and department_id linking the person to a department |
| sla_policies.csv | policy_id, priority and elapsed_target_hours (clock hours) |
| tickets.csv | ticket_id, employee_id (requester), engineer_id (owner), policy_id and state |
| costs.csv | ticket_id, work_hours, hourly_rate, labor_cost (hours times rate) and currency |
| feedback.csv | ticket_id and rating (1–5, at most one response per closed demo ticket) |

## SQLite analytics snapshot

The three historical and seven demo tables retain the Phase 2 CSV field names. SQLite STRICT tables store booleans as integers (0/1), timestamps as ISO text and missing values as SQL NULL. Every source is constrained per table. The event primary key is source_row, with number referencing incidents. Support tickets use their original text ID. Demo people, policies and tickets use their own IDs, and cost and feedback each permit one row per demo ticket. [Table definitions](../database/schema.sql)

| View or dashboard field | Grain and definition |
| --- | --- |
| incident_analysis | One row per incident. opening_category and opening_group come from the first verified snapshot. Unknown includes missing values and unavailable snapshots. opening_priority is the initial priority with the same unknown bucket. |
| historical_kpis, resolution_median | Full historical cohort. Mean and median use nonmissing final resolution hours. For an even sample the median averages the two middle durations. measured_resolutions exposes coverage. |
| recorded_true_rate | Share of known final recorded SLA indicators equal to 1. The JSON value is a fraction. Historical breach and compliance targets remain unavailable. |
| ever_reopened_rate, average_reassignments | Share with final reopen count above zero, and mean final reassignment count. Each denominator counts incidents with the respective counter. The reopen window is the entire observed history. The seven-day KPI in the planning dictionary requires additional event logic. |
| daily_volume, monthly_volume | Incident counts by opening date in source-local time. Daily series includes zero-count dates between first and last recorded opening. Rolling averages require seven full calendar dates. Edge months may be partial. |
| category_volume, priority_volume, support_group_workload | Intake counts, including Unknown, by opening category, priority and receiving group. A group count measures incoming volume. |
| dashboard.demo | Fictional cost by currency and requester feedback on closed demo tickets. Favorable share counts ratings 4–5 among respondents. Track response coverage separately. |
