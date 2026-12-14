# ResolveIQ

ResolveIQ is a planned enterprise IT operations, business intelligence and predictive analytics platform. It will use support tickets and incident histories to help service teams understand where work slows down, which tickets may need attention and what evidence supports a decision.

**Project status.** Phase 1 requirements are documented. Phase 2 data engineering is complete. The local pipeline produces validated event, incident and labelled ticket tables plus separate synthetic demo data. The data guide contains reproducible commands, source credits and measured findings. [Data guide](data/README.md)

## Objectives and planned features

| Question | Planned capability |
| --- | --- |
| Where do incidents spend the most time? | Use SQL and process mining to trace incident stages and identify bottlenecks. |
| How is the support workload changing? | Build dashboards for ticket volume, backlog and resolution time. Document each metric so analysts and service managers interpret it consistently. |
| Can incoming tickets be triaged more effectively? | Train and evaluate ticket classifiers using information available at intake. Keep records from the same incident together when splitting training and evaluation data to avoid misleading scores. |
| Where can an operator find relevant guidance? | Retrieve relevant knowledge passages and use them to ground a generated answer. This approach is called retrieval-augmented generation (RAG). |
| How can managers investigate a trend? | Build a Business Copilot that calls analysis tools and requests human approval before important actions. |

## Repository guide

| Location | What belongs here |
| --- | --- |
| `frontend/` | The web interface where users will explore tickets, charts and dashboards. |
| `backend/` | The Java service that will check access, apply business rules and answer requests from the interface. |
| `ai-service/` | The Python service that will make trained models and knowledge retrieval available to the application. |
| `data/` | Local datasets for development. Keep real source records separate from clearly labelled synthetic examples. Dataset contents are ignored by Git by default. |
| `data-science/` | Analyses and experiments used to understand the data, train models and evaluate predictions. |
| `data-engineering/` | Repeatable steps for importing source records, checking their quality and preparing them for analysis. |
| `database/` | Table definitions, changes to database structure and SQL queries. |
| `business-intelligence/` | Reporting work such as Power BI dashboards, Excel analyses and definitions of business metrics. |
| `docs/` | Project requirements, design decisions and guides for developers and users. |
| `infrastructure/` | Future configuration for packaging the services and deploying them. |
| `.github/workflows/` | GitHub Actions looks in this folder for instructions that automate tasks such as running tests. |
| `README.md` | This introduction, folder guide and development roadmap. |
| `AGENTS.md` | The project's development rules, technology choices and phase boundaries. |
| `ResolveIQ_Master_Blueprint.docx` | The existing project blueprint. |
| `.gitignore` | Rules telling Git which local files to leave out, including private settings and generated files. |
| `.env.example` | A shareable template listing planned configuration names. Private values belong in a local environment or an ignored `.env` file. |
| `.gitkeep` | An empty placeholder in each scaffold folder. Git tracks files, so the placeholder makes the folder appear in a fresh checkout. |
| `.git/` | Git's internal history and settings for this local checkout. Git manages this directory. |

## Planned technology stack

| Area | Technologies |
| --- | --- |
| Web interface | React, JavaScript, Tailwind CSS, Recharts |
| Application and model APIs | Java, Spring Boot, Spring Security, REST APIs, Python, FastAPI |
| Storage | PostgreSQL for structured records and Qdrant for similarity searches over text representations |
| Data exploration and statistics | pandas, NumPy, Matplotlib, Seaborn, SciPy, statsmodels |
| Prediction and model interpretation | scikit-learn, XGBoost, SHAP, PyTorch, Hugging Face Transformers |
| Knowledge retrieval and AI tools | Sentence Transformers, LLM APIs, LangChain, LangGraph, tool calling |
| Business analysis and reporting | SQL, Excel, Power Query, Power BI, DAX, PM4Py |
| Testing | pytest, JUnit, Mockito, Postman |
| Experiment tracking and delivery | MLflow, Docker, GitHub Actions, AWS EC2, S3, IAM and CloudWatch |

## Planned data sources

- Incident lifecycle analysis will use the [UCI Incident Management Process Enriched Event Log](https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log).
- Ticket classification will use [Classification of IT Support Tickets on Zenodo](https://zenodo.org/records/7648117).
- Demonstrations that need invented records will use separately labelled synthetic data.

## Development roadmap

1. Set up the project and define business requirements. The initial scaffold is the first deliverable.
2. Collect and preprocess the datasets.
3. Design PostgreSQL tables and develop SQL analyses.
4. Explore the data, run statistical analyses and build Power BI reports.
5. Train and evaluate machine learning models.
6. Build the Spring Boot backend.
7. Build the React frontend.
8. Connect models through FastAPI.
9. Build the RAG knowledge assistant.
10. Extend the project with advanced data science.
11. Build the Business Copilot with tool calling and human approval.
12. Test the integrated system and establish machine learning operations (MLOps).
13. Set up AWS deployment and automated build, test and delivery workflows (CI/CD).
14. Prepare portfolio materials and interview explanations.
