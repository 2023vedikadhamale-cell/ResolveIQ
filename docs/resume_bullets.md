# ResolveIQ | Resume bullets by role

Choose one group for the job. The measurements below describe a local portfolio project using public historical records and a separate synthetic workflow.

## Software Developer

- Built a modular IT support application with eight React pages and 29 FastAPI operations for analytics, ticket tracking, inference and knowledge retrieval.
- Implemented transactional ticket updates and activity logging in SQLite, with rollback tests for failed history writes.
- Verified application behavior with 62 Python tests, four JavaScript unit tests and a Playwright browser scenario.

## Full-Stack Developer

- Connected React Router, Tailwind CSS and Recharts to FastAPI through a shared Fetch client with cancellation and validation feedback.
- Built a paginated incident explorer over 24,918 incidents and 141,712 events, with server-side filters and ordered timelines.
- Implemented a synthetic ticket workflow with engineer assignment, resolution notes, reopening and archival, tested in Chrome.

## Backend Developer

- Exposed 29 OpenAPI operations with FastAPI and Pydantic, including structured prediction requests and component health checks.
- Separated read-only historical queries from transactional live tickets using two SQLite databases, parameterized filters and foreign keys.
- Integrated three cached Joblib pipelines with version checks, explicit model limitations and tested unavailable-model responses.

## AI/ML Engineer

- Compared 12 candidates across text classification, recorded flag classification and duration regression using grouped or chronological validation.
- Achieved 84.2% published and 80.9% overlap-controlled test accuracy with character TF-IDF and a linear SVM across seven training labels.
- Built MiniLM semantic search over 48 chunks with NumPy cosine ranking, cited guidance and TF-IDF fallback. Ranked the expected article first on 24 hand-labelled examples.

## Data Scientist

- Designed time-ordered incident splits that excluded outcomes unavailable at validation and test cutoffs.
- Evaluated log-target Ridge regression on 5,439 held-out incidents, reducing median absolute error from 29.32 to 15.99 hours while documenting negative R².
- Used SciPy rank tests, calibration analysis and permutation importance to examine associations, model reliability and feature dependence.

## Data Analyst

- Transformed 141,712 historical updates into 24,918 incident summaries using pandas and NumPy, preserving source-row traceability.
- Developed 24 SQL analyses with joins, common table expressions, ranking and seven-day rolling averages.
- Visualized resolution times with a 22.10-hour median and 710.52-hour 95th percentile across 23,362 measured incidents.

## Business Analyst

- Defined incident lifecycle requirements, user stories, acceptance criteria and KPI denominators for a simulated IT service desk.
- Identified that one opening group received 51.32% of historical incidents and proposed a routing review with explicit coverage caveats.
- Documented five evidence-based findings, including missing-duration bias and the limits of interpreting recorded SLA flags.

## QA Engineer

- Validated data processing, SQL reconciliation, ML inference and API behavior with 62 passing pytest cases across five areas.
- Tested ticket persistence, rollback, invalid transitions, read-only database protection and missing model artifacts using isolated test databases.
- Automated Chrome checks for navigation, mobile layout, ticket actions, three prediction forms, retrieval abstention and network failure using Playwright.
