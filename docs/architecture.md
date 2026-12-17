# ResolveIQ architecture

## 1. Running system

```mermaid
flowchart LR
    Browser[React Router and Recharts] -->|HTTP JSON| API[FastAPI and Pydantic]
    API -->|Read only| Snapshot[(resolveiq.db)]
    API -->|Transactions| Live[(demo.db)]
    API --> Reports[Dashboard and EDA JSON, insights Markdown]
    API --> Inference[Cached Joblib pipelines]
    API --> Search[Local knowledge index]
    Search -. Optional .-> LLM[Ollama or enabled OpenAI]
    SQL[SQL results JSON] -->|Build-time reassignment table| Browser
```

The system health endpoint checks databases, analytics reports and the three model artifacts. The assistant has a separate status endpoint. Live tickets never enter the UCI cohort.

## 2. Data engineering and model selection

```mermaid
flowchart TD
    U[UCI archive] --> Verify[Verify bytes and profile raw CSVs]
    Z[Zenodo text and label files] --> Verify
    Verify --> E[Clean and order events]
    E --> I[Summarize once per incident]
    Verify --> T[Join ticket IDs within each original split]
    T --> G[Group normalized train texts in four folds]
    G --> S[Select by macro F1 and refit on training tickets]
    S --> X[Published and overlap-controlled tests]
    I --> F[Opening calendar and same-minute severity]
    E --> F
    F --> C[Time windows and label availability purge]
    C --> A[Select by average precision or MAE]
    A --> H[Evaluate retained training fit on later incidents]
    H --> M[Joblib pipelines and evaluation reports]
    X --> M
    T --> DB[(SQLite snapshot)]
    I --> DB
    E --> DB
    D[Seeded synthetic tables] --> DB
    DB --> R[SQL KPIs and EDA exports]
```

## 3. Synthetic ticket workflow

```mermaid
stateDiagram-v2
    [*] --> Open: Create
    Open --> Assigned: Explicit engineer or least active load
    Assigned --> InProgress: Begin work
    InProgress --> Resolved: Resolution note
    Resolved --> InProgress: Reopen reason
    Resolved --> Closed: Close
    Open --> Archived
    Assigned --> Archived
    InProgress --> Archived
    Resolved --> Archived
    Closed --> Archived
```

Archived represents a flag. DELETE preserves the previous status, record and activity. Each mutation and audit entry share one transaction.

## 4. Inference

```mermaid
flowchart LR
    Form[Prediction lab] --> Schema{Valid request?}
    Schema -->|No| Reject[422 validation details]
    Schema -->|Yes| Version{Artifact matches metrics?}
    Version -->|No| Error[503 unavailable]
    Version -->|Yes| Type{Input}
    Type -->|Text| SVM[Character TF-IDF and linear SVM]
    Type -->|Intake fields| Encoder[Impute and one-hot encode]
    Encoder --> Forest[Random forest flag]
    Encoder --> Ridge[Ridge and nonnegative inverse transform]
    Forest --> Out[Prediction, version and limitations]
    Ridge --> Out
    SVM --> Out
    Out --> Form
```

## 5. Knowledge retrieval

```mermaid
flowchart TD
    Docs[24 original articles] --> Chunks[48 symptom and guidance chunks]
    Chunks --> Mini[Local MiniLM vectors]
    Chunks --> Lex[TF-IDF fallback]
    Q[Independent question] --> Rank[Cosine scores and threshold]
    Mini --> Rank
    Lex --> Rank
    Rank -->|No qualifying match| Abstain[Insufficient evidence and escalation]
    Rank -->|Best chunk per document| Source[Top article and related sources]
    Source --> Local[Cited article steps]
    Source -. Configured provider .-> Gen[Generate from top article]
    Gen -->|Missing citation or provider failure| Local
    Gen -->|Expected citation| Answer[Answer with source and escalation]
    Local --> Answer
```

The optional provider receives the question and top article. Matching an ID cannot establish factual correctness.

## 6. SQLite relationships

```mermaid
erDiagram
    incidents ||--o{ incident_events : number
    incidents {
        TEXT number PK
        TEXT opened_at
        REAL final_resolution_hours
    }
    incident_events {
        INTEGER source_row PK
        TEXT number FK
        TEXT sys_updated_at
    }
    support_tickets {
        TEXT id PK
        TEXT split
        TEXT category_truth
    }
    demo_departments ||--o{ demo_employees : department_id
    demo_departments ||--o{ demo_engineers : department_id
    demo_employees ||--o{ demo_tickets : employee_id
    demo_engineers ||--o{ demo_tickets : engineer_id
    demo_sla_policies ||--o{ demo_tickets : policy_id
    demo_tickets ||--o| demo_costs : ticket_id
    demo_tickets ||--o| demo_feedback : ticket_id
    employees ||--o{ tickets : employee_id
    engineers o|--o{ tickets : engineer_id
    tickets ||--o{ activity : ticket_id
```

The first ten tables belong to the historical snapshot, including seven prefixed demo tables. The last four belong to the writable application database. Its two people tables are seeded from the synthetic CSVs. Zenodo support tickets have no UCI relationship.
