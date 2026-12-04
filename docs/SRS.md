# Software requirements specification

This specification proposes a local demonstration architecture. Targets are planning assumptions pending measurement on a documented test machine.

## Functional requirements

| IDs | System contract |
| --- | --- |
| FR-01, FR-02 | Spring Boot validates input and ownership. Creation stores a ticket and initial event together. Claim moves Open to In progress. Resolution moves In progress to Resolved. Reopen moves Resolved to In progress. Reject invalid transitions without changing history. |
| FR-03, FR-06 | Apply team, period and source filters to authorised reporting views. Count distinct incidents, order events deterministically and expose unavailable metrics with their reason. |
| FR-04 | Restrict role changes to admins. Save each change and its audit record in the same transaction. |
| FR-05 | Send intake text to a private prediction endpoint. Return a suggested category and model version or an unavailable status. Only the engineer confirms the category. |
| FR-07, FR-09 | Future retrieval enforces article access before generation. Future tool calls verify the user's permission and bind human approval to the exact proposed action. |
| FR-08, FR-10, FR-11 | Future services return dated forecast intervals, accept requester feedback after closure and aggregate operational measures only when their required inputs exist. Define closure policy before enabling surveys. |

## System architecture

1. **React** displays the employee form, engineer queue and manager views. All protected reads and writes pass through the Spring Boot REST API.
2. **Spring Boot and PostgreSQL** enforce access, validate state changes and store tickets, events, users and audit records. Two engineers claiming the same ticket must produce one owner and one successful claim event.
3. **Private FastAPI service** loads the evaluated model and returns category suggestions. A model outage must leave ticket submission and manual triage usable.
4. **Data pipelines and BI** load source-labelled records into PostgreSQL analytics tables. SQL supplies shared definitions for Power BI and application reports. Keep demo records and historical sources distinguishable in storage and filters.
5. **Future AI services** retrieve authorised passages through Qdrant, ground answers through an LLM and use approved analysis tools. The backend retains authority over writes.

## Non-functional requirements

| ID | Quality requirement and verification |
| --- | --- |
| NFR-01 | Reliability. Force an event-write failure during a transition and verify that neither the new state nor a partial event persists. |
| NFR-02 | Usability. Complete submission and manual resolution using a keyboard. Required fields have visible labels and validation messages identify the field to correct. |
| NFR-03 | Reproducibility. Rebuild a report from the same source version, transformation version and cutoff. Counts must match the original run. |
| NFR-04 | Observability. A failed request returns a safe message and a reference that locates the error in server logs. Check logs for accidental disclosure of ticket text. |

## Security requirements

| ID | Control and acceptance check |
| --- | --- |
| SEC-01 | Authenticate protected requests. Enforce role and record scope on the server. Test anonymous access, another employee's ticket, another team's queue and a non-admin role change. Each is denied. |
| SEC-02 | Supply secrets through environment variables and use TLS for deployed connections. Inspect tracked configuration and logs for credentials. |
| SEC-03 | Limit audit access to authorised administrators. Record the actor, target, time and outcome for role changes. Ordinary users cannot edit or delete audit history. |
| SEC-04 | Before using an external AI provider, approve the data route and redact sensitive content. Test a restricted article and an unapproved future tool action. Neither may reach the user or execute, respectively. |

## Performance requirements

Proposed local acceptance workload: 10,000 labelled demonstration tickets, 10 simultaneous users, a warm service and a five-minute measurement window. Record machine specifications, row counts, errors and timings. The 95th percentile (p95) is the time within which 95% of measured requests finish.

| ID | Operation | Proposed acceptance target |
| --- | --- | --- |
| PERF-01 | Create a ticket or fetch the first 50 queue entries | p95 at most 2 seconds per operation, with zero unexpected request failures |
| PERF-02 | Fetch a one-month workload summary | p95 at most 3 seconds |
| PERF-03 | Request a category suggestion | At 2 seconds without a response, release the engineer to manual triage and show the suggestion as unavailable |

No load test or application benchmark has been run in Phase 1.
