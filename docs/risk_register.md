# Risk register

These are prospective risks. Likelihood (L) and impact (I) are initial qualitative judgements for the fictional project. Owners describe who would manage the risk in a company. Review ratings when evidence changes and at the relevant phase boundary.

| ID and area | Risk and consequence | L / I | Owner | Mitigation and verification |
| --- | --- | --- | --- | --- |
| R-01 · Technical | Concurrent claims or a partial write leave conflicting owners and histories. | Medium / High | Backend lead | Use a transaction and version check. Race two claims and force a failed event write in Phase 6. Verify one consistent outcome. |
| R-02 · Technical | An unavailable model delays the service desk. | Medium / High | API lead | Bound prediction time and retain manual categorisation. Disable the prediction service during the Phase 8 walkthrough. |
| R-03 · Data quality | Counting event rows as tickets inflates demand. Missing timestamps or ambiguous event order distort backlog. | High / High | Data engineer | Profile IDs and timestamp ties, document ordering and exclusions, and reconcile both event and incident counts in Phases 2–3. |
| R-04 · Data quality | Combining unrelated source IDs or mixing fictional records with real data produces misleading reports. | Medium / High | Analytics lead | Keep source identifiers and separate datasets. Inspect filters, legends and sample rows before publishing reports. |
| R-05 · Data quality | A reversed SLA flag or assumed labour rate leads to a false management conclusion. | Medium / High | Business analyst | Validate SLA meaning against source documentation and examples. Suppress unsupported metrics and label synthetic cost assumptions. |
| R-06 · AI and ML | Duplicate texts across splits or post-resolution fields leak answers into model evaluation. | High / High | ML lead | Group repeated cases and duplicate texts, keep held-out examples isolated and audit input availability at prediction time. Re-run evaluation if leakage is found. |
| R-07 · AI and ML | A classifier overlooks a rare category or a language subgroup. | Medium / Medium | ML lead | Inspect class-level errors and subgroup results where labels and sample sizes support them. Preserve manual override and record corrections. |
| R-08 · AI and security | Unsupported AI answers or instructions embedded in retrieved text prompt an unsafe action. | Medium / High | AI lead | Restrict article access and tools, cite evidence and require human approval for consequential actions. Exercise insufficient-evidence and denied-action cases. |
| R-09 · Security | An employee sees another person's ticket or a private description is logged or sent externally. | Medium / High | Security lead | Enforce record scope in the API, redact logs and review external data routes. Check denied access and inspect test logs before release. |
| R-10 · Cloud cost | Idle resources or repeated model calls exceed the demo budget. | Medium / High | Project owner | Estimate cost before deployment, obtain approval before paid provisioning, cap model calls and set budget alerts. At the end of a demo verify teardown and inspect billing. |

**Escalation.** If a check reveals exposed data, stop the affected data route and notify the owner. If a metric cannot be validated, mark it unavailable and keep its coverage visible. If projected cloud spend exceeds the approved amount, pause the workload and obtain a revised decision.
