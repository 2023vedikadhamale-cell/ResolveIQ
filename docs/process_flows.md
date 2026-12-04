# Incident process flows

## AS-IS · fictional baseline

Assume an employee emails a problem to a shared mailbox. An engineer picks up the message and tells colleagues about progress. At reporting time a manager reconciles messages with a spreadsheet. This scenario illustrates a business problem. It has not been observed at the organisations behind the public datasets.

```mermaid
flowchart TD
    A[Employee emails the desk] --> B[Engineer reviews mailbox]
    B --> C{Owner clear?}
    C -->|No| D[Ask team and forward message]
    D --> B
    C -->|Yes| E[Investigate and reply]
    E --> F{Issue resolved?}
    F -->|No| B
    F -->|Yes| G[Update spreadsheet]
    G --> H[Manager reconciles monthly figures]
```

## TO-BE · planned MVP

```mermaid
flowchart TD
    A[Employee submits ticket] --> B{Fields valid?}
    B -->|No| C[Show fields to correct]
    C --> A
    B -->|Yes| D[Save Open event and return reference]
    D --> E[Team engineer claims ticket]
    E --> F{Suggestion available?}
    F -->|Yes| G[Review and confirm category]
    F -->|No| H[Choose category manually]
    G --> I[Investigate]
    H --> I
    I --> J[Record resolution summary and Resolved event]
    J --> K{Issue recurs?}
    K -->|Yes| L[Engineer records reason and reopens]
    L --> I
    K -->|No| M[Ticket remains resolved]
    D --> N[Source-labelled reporting views]
    E --> N
    J --> N
    L --> N
    N --> O[Manager reviews workload and outcomes]
```

Employees can track their own public history after submission. Admins maintain role access outside the ticket flow. Historical imports may include Closed or Cancelled states. The proposed live MVP ends at Resolved unless an engineer reopens the ticket.

## Gap analysis

| Assumed gap | Planned change | Evidence to check | Release |
| --- | --- | --- | --- |
| Employees chase updates by email | Return a reference and expose status history | Employee can locate the ticket and latest state (FR-01) | MVP |
| Two engineers can pick up one issue | Allow one successful claim and log ownership | Concurrent claim test (FR-02) | MVP |
| Mailbox updates inflate reported demand | Count distinct incidents and reconstruct state at cutoff | Incident and backlog reconciliation (FR-06) | MVP |
| Triage depends on individual judgement | Offer a category with manual override | Compare suggestions with confirmed labels (FR-05) | MVP |
| Guidance is scattered across articles | Retrieve permitted passages with citations | Check source relevance and access (FR-07) | Future |
