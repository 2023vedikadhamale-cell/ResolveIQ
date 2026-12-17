# Local API contract

Run the server from the repository root. Swagger lists the request fields, validation constraints and model prediction responses. [Swagger UI](http://127.0.0.1:8000/docs) | [OpenAPI JSON](http://127.0.0.1:8000/openapi.json)

All paths below use the prefix `/api/v1` except `/health`. JSON keys use snake_case. Rates are fractions, resolution durations are elapsed hours, and missing observations are null. The historical SQLite booleans in incident and event records use 0/1. Prediction booleans use JSON true/false.

## System and analytics

| Method and path | Response |
| --- | --- |
| GET /health | Application status, historical and live database checks, report availability, and per-model availability and version. HTTP 503 indicates a degraded component. |
| GET /system/info | Health details plus API and SQLite versions and authentication mode. Returns 200 so clients can inspect individual failures. |
| GET /analytics/overview | Full-cohort KPIs from the SQLite historical_kpis view, including measured counts for denominators. |
| GET /analytics/trends | Source, interval and items. Query interval=monthly (default) or daily. Each item contains month or day and incidents. |
| GET /analytics/priorities, /analytics/categories, /analytics/support-groups | Source and items. Use opening_priority, opening_category or opening_group as the chart label and incidents as the value. Unknown remains a visible bucket. |
| GET /analytics/resolution | Source, unit and numerical summary. Use summary["50%"] for median and summary["95%"] for the 95th percentile. |
| GET /analytics/sla | Meaning, recorded_true_rate and counts by recorded_flag. Only the published indicator is measured. |
| GET /analytics/insights | Items containing observation, evidence, implication, action and limitation. Insights cover UCI histories and Zenodo class balance. |
| GET /analytics/statistics | Source and the three statistical tests, including sample sizes, effects and p-values. An underflowed p-value carries an upper bound. |
| GET /dashboard | historical.summary, historical.daily_intake/monthly_intake, priority_distribution, category_distribution, support_group_workload, recorded_sla_distribution and resolution under historical; top-level insights, models and synthetic. synthetic.snapshot holds generated demo costs and feedback. synthetic.live counts current non-archived tickets by status, including Closed. |

The overview queries the current database. The dashboard uses the generated Phase 3/4 historical snapshot and EDA reports. After rebuilding the historical database, rerun the analytics and EDA commands in the README to refresh those reports. This backend does not refresh snapshots automatically.

## Historical records

| Method and path | Response |
| --- | --- |
| GET /incidents | Page of incident summaries plus opening priority, group and category. |
| GET /incidents/{incident_id} | One historical summary. The identifier is the original number, e.g. INC0000045. |
| GET /incidents/{incident_id}/events | Page of events for that incident in update-time, update-counter and source-row order. |

List endpoints return `{"items": [], "page": 1, "page_size": 25, "total": 0}` when empty. Page numbering starts at 1. Page size defaults to 25 and accepts 1–100. Incident search matches a case-insensitive substring of the incident number. Priority and category use exact opening labels. date_from and date_to are inclusive opening dates in the source timezone. Sort accepts opened_at, number, initial_priority or final_resolution_hours. Direction accepts asc or desc. Equal sort keys use number as a tie breaker.

Example request: `GET /api/v1/incidents?priority=3%20-%20Moderate&date_from=2016-03-01&date_to=2016-03-31&page_size=10&sort=number&direction=asc`.

## Live synthetic tickets

| Method and path | Contract |
| --- | --- |
| POST /tickets | Supply title, description and employee_id. Optional category defaults to General and priority to Medium. Returns 201 with the new Open ticket. |
| GET /tickets | Paginated active records (all unarchived statuses), newest first. |
| GET /tickets/{ticket_id} | Ticket plus chronological activity entries with action, detail and at. |
| PATCH /tickets/{ticket_id} | Update title, description, category, priority, status or engineer_id. Use note for a resolution summary or reopen reason. Returns the updated ticket. |
| DELETE /tickets/{ticket_id} | Archive transactionally and record the event. Returns 204 with an empty body. Subsequent reads return 404. |

Example create body:

```json
{"employee_id":"DEMO-EMP-001","title":"Printer queue stalled","description":"Demo printer remains paused","priority":"Medium"}
```

Use the returned ticket_id for subsequent requests. New tickets have source synthetic_live, a LIVE-prefixed ID, UTC created_at and updated_at timestamps, and a null engineer_id. Initial employees and engineers come from the Phase 2 synthetic directory. See data/synthetic/employees.csv and engineers.csv for accepted IDs. Live IDs and categories are independent of historical identifiers.

The normal sequence is Open → Assigned → In Progress → Resolved → Closed. Resolved → In Progress permits reopening with a reason. Send `{"status":"Assigned"}` to choose the engineer with the fewest active assignments, breaking ties by engineer ID. An explicit valid engineer_id overrides automatic selection. Closed tickets may be archived. A status change and its activity row commit together.

## Models

| Method and path | Contract |
| --- | --- |
| GET /models | Availability, verified artifact version, winning algorithm, held-out metrics and limitations keyed by ticket, sla and duration. |
| GET /models/metrics | Phase 5 evaluation report, including split sizes, baselines, per-class results, calibration and duration errors. |
| GET /models/examples | Saved sample request/response pairs. Wrap the ticket example's request string in a text field for HTTP POST. |
| POST /predict/category | Accepts a nonempty text field. Returns predicted_category, model_version and limitations. |
| POST /predict/sla | Accepts the separate intake form. Returns predicted_recorded_sla_indicator, model_version and limitations. |
| POST /predict/resolution | Accepts the same intake form. Returns predicted_resolution_hours, model_version and limitations. |

The structured form accepts initial_opening_hour (0–23), initial_day_of_week (Monday = 0), initial_month (1–12), initial_priority, initial_impact and initial_urgency. Provide at least one observed value. Omit unknown fields or use null. Severity must use the exact Phase 5 training labels shown in Swagger. Demo category and priority labels are separate.

Verified request and response for `POST /api/v1/predict/category`:

```json
{"text":"Outlook will not open"}
```

```json
{"model_version":"phase5-ca8cf0c9c307","limitations":"The Linear SVM returns a category only. The controlled test subset has no EOL examples.","predicted_category":"O365"}
```

For the structured example in /models/examples, the recorded flag response was true and the duration was 13.616122072806094 hours. The API declines prediction with HTTP 503 when the model cannot load or its version differs from the metrics report.

## Error handling

Missing records return 404. Invalid or unsupported inputs return 422. Invalid ticket state transitions return 409. A database or required model/report outage returns 503. Errors include detail (a string or a list of field validation errors). The local demo has no authentication or role-based authorization. Keep the server bound to loopback and use fictional text in live tickets.

## IT support assistant

| Route | Contract |
| --- | --- |
| GET /api/v1/assistant/status | Returns documents, chunks, retrieval_mode, embedding_model, configured generation_mode and limitations. Provider selection does not verify provider uptime. |
| GET /api/v1/assistant/sources | Returns the local demonstration articles in items, including symptoms, ordered steps, category and escalation guidance. |
| POST /api/v1/assistant/chat | Accepts a trimmed question of 1–600 characters and optional integer top_k from 1 to 5 (default 3). Each request stands alone. |

Example body: `{"question":"Outlook will not open.","top_k":3}`. The response echoes question and returns answer, escalation, sufficient, citations, related, retrieval_mode, actual generation_mode and limitations. The top document grounds the response. Other relevant matches appear separately under related. Each source includes its id, title, source label, category, matched section, similarity score and full guidance. The Outlook example cites KB-001.

Unknown questions return HTTP 200 with sufficient=false and no citations. The service skips generation in that case. Validation errors return 422. Missing or invalid articles return 503. When a configured provider fails, the response identifies retrieval-only mode and the fallback reason. The backend receives no provider key from the browser.
