# Functional requirements document

These planned behaviours define what users can do. A requirement ID follows the same behaviour through the [system specification](SRS.md) and [acceptance stories](user_stories.md).

| Module | ID | Release | Required behaviour |
| --- | --- | --- | --- |
| Employee | FR-01 | MVP | Submit a title and description, receive a unique reference and track the state and public history of one's own tickets. Prompt for missing input before saving. |
| Support engineer | FR-02 | MVP | View the assigned team's queue, claim an open ticket, confirm or correct its category, and resolve it with a summary. Reopen a resolved ticket with a reason when the issue recurs. Record who made each change and when. |
| Manager and analyst | FR-03 | MVP | Select an authorised team, source and reporting period. Show workload and service outcomes with the refresh time, eligible count and missing-data coverage. |
| Admin | FR-04 | MVP | Grant or revoke an existing user's role, record the actor and time, and enforce the change on subsequent protected requests. |
| Machine learning | FR-05 | MVP | Suggest an intake category from the submitted text. Record the model version and the engineer's decision. A timeout or missing model leaves manual categorisation available. |
| Business analytics | FR-06 | MVP | Produce one incident-level reporting view plus an ordered event history per source. Compute supported lifecycle KPIs with shared SQL definitions and reconcile dashboard totals. |
| Generative AI | FR-07 | Future | Retrieve permitted knowledge passages, cite the article used in an answer, and report insufficient evidence when retrieval cannot support an answer. |
| Manager and analyst | FR-08 | Future | Show demand forecasts with their time horizon, uncertainty and historical evaluation alongside observed demand. |
| Generative AI | FR-09 | Future | Let a manager investigate a trend with approved analysis tools. Present any consequential action for explicit human approval and record the decision before execution. |
| Employee | FR-10 | Future | Accept one satisfaction rating per closed ticket from its requester. Report valid responses and survey coverage. |
| Business analytics | FR-11 | Future | Extend reporting to cost, capacity and automation when work logs, staffed hours, costs and automation outcomes are available. Identify any synthetic demonstration on screen. |

**Release boundary.** SLA policy editing, attachments, engineer recommendations and breach-risk predictions are blueprint extensions for later refinement. They are outside the MVP acceptance criteria.
