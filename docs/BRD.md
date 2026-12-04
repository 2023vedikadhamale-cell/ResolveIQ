# Business requirements document

**Decision to support.** Give a service desk one reliable answer to “Who owns this incident, what happened to it, and where is work accumulating?” This is a proposed product for a portfolio project. The current workflow and benefits below are hypotheses for stakeholder review.

## Business problem and assumptions

The master blueprint models a fictional organisation with 5,000 employees, 50 engineers and eight departments. Assume employees report issues through several channels, engineers reconcile assignments manually, and managers assemble periodic reports. A reassignment can look like a new incident if a report counts every update. A manager might then add staff to a queue whose apparent growth came from extra handoffs.

## Objectives and expected benefits

| Objective | Expected benefit | How a service owner would check it |
| --- | --- | --- |
| Give every request a reference and visible status | Employees can check progress themselves | Compare status enquiries per 100 incidents before and after a pilot |
| Record ownership and transitions | Engineers can see unclaimed and reopened work | Sample ticket histories and reconcile the end-of-period backlog |
| Agree on counting rules | Managers can use the same numbers in queue reviews and monthly reports | Reconcile dashboard counts to distinct incident IDs for the same period and source |
| Assist intake classification | Less manual categorisation while engineers keep the final decision | Compare triage time and correction rate with a manual baseline on comparable tickets |

Pilot baselines, benefit targets and monetary savings are unknown. The service owner would agree on these before evaluating a pilot.

## Scope

**Proposed minimum viable product (MVP).** An employee submits and tracks an incident. An engineer claims, categorises and resolves it. An admin controls access. Managers review source-labelled volume, backlog and eligible lifecycle metrics. A baseline classifier offers an optional category suggestion with manual fallback. A working local demonstration is the first release objective.

**Advanced future scope.** Knowledge retrieval, forecasts, SLA breach risk, financial and workforce measures, feedback, automation reporting and a tool-using Business Copilot. Production rollout, purchasing and integration with a live employer service desk are outside this portfolio release.

## Stakeholders

| Stakeholder | Decision or responsibility |
| --- | --- |
| Employee | Confirms that reporting and tracking an issue is understandable |
| Support engineer | Validates queue ownership, resolution and reopen steps |
| Manager or analyst | Agrees on metric definitions, source coverage and reporting periods |
| Administrator | Reviews role boundaries and the record of access changes |
| Service owner or project sponsor | Sets release priorities and accepts business trade-offs |
| Developer and data analyst | Translate requirements into tests and verify data suitability |

## Verified dataset facts

UCI documents 141,712 events for 24,918 incidents. An incident can appear on many rows. The publisher reports missing values and excludes original textual fields. Use this source to study incident lifecycles. [UCI dataset record](https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log)

Zenodo describes 2,229 multilingual support tickets manually assigned to seven categories. Use this collection to evaluate text classification. [Zenodo dataset record](https://zenodo.org/records/7648117)

These counts come from publisher metadata. Local file profiling belongs to Phase 2. Analyse each source independently. No shared incident key has been established. Keep synthetic demonstrations in a separate dataset and label their reports. See the [KPI dictionary](KPI_dictionary.md) for measurement rules.
