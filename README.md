# ResolveIQ

ResolveIQ is a planned enterprise IT operations, business intelligence and predictive analytics platform. It will use support tickets and incident histories to help service teams understand where work slows down, which tickets may need attention and what evidence supports a decision.

**Project status.** The local MVP includes the React frontend, FastAPI backend, historical analytics and three trained models. The API serves historical analytics, live synthetic tickets and the three trained pipelines. The work includes 24 executed SQL analyses, a dashboard JSON export, an executable EDA notebook and ten charts. [Data guide](data/README.md) | [Business insights](business-intelligence/insights.md)

## Run the React frontend

Start FastAPI using the command below in its own terminal. With Node.js 24 and npm installed, run these PowerShell commands from the repository root in another terminal.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open [ResolveIQ](http://127.0.0.1:5173). Vite uses port 5173. The default API origin is http://127.0.0.1:8000. To change it, set VITE_API_BASE_URL to the backend origin in frontend/.env.local before starting Vite. Vite variables are browser-visible. The backend must allow the frontend origin through CORS.

React Router connects eight pages. Dashboard and Business analytics share Recharts views. Live tickets manages synthetic ticket activity. Incident explorer pages through read-only history. Prediction lab runs the three saved pipelines. Model performance compares validation and test results. AI assistant is a placeholder. System status checks the running service. The shared Fetch client in frontend/src/api.js surfaces network and validation errors. Shared components in ui.jsx handle loading, request cancellation, tables and dialogs. Tailwind and style.css supply responsive styling.

Ticket search and status filtering cover the current page. Incident filters run on the server. The reassignment table uses the existing business-intelligence/sql_results.json snapshot at build time. Rebuild the frontend after refreshing that file. Historical SLA flags have unverified contractual meaning. Demo tickets use fictional employee IDs. No login is required for this local portfolio app.

From frontend/, run the following with both servers running. The Chrome smoke test requires local Chrome, the Windows project virtual environment and a free port 18173 for a temporary API instance. Ticket writes use an isolated test database.

```powershell
npm.cmd run build
npm.cmd run lint
npm.cmd test
npm.cmd run smoke
```

## Run the FastAPI backend

From the repository root in Windows PowerShell, use the existing virtual environment. The historical SQLite database, validated reports, synthetic directory CSVs and Phase 5 Joblib artifacts must be present for full functionality. The backend loads the existing models on startup and checks their versions against the metrics report.

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Use a second PowerShell window to inspect the service, try inference, or run the full test suite:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/api/v1/dashboard
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/predict/category -ContentType application/json -Body '{"text":"Outlook will not open"}'
# Use the project drive for temporary database rebuilds in this PowerShell session.
$env:TMP = (Resolve-Path 'backend/runtime').Path
$env:TEMP = $env:TMP
.\.venv\Scripts\python.exe -m pytest -q data-engineering/tests database/tests data-science/tests backend/tests -o tmp_path_retention_policy=none
```

FastAPI route modules handle HTTP operations. Pydantic validates ticket and model inputs. The database layer opens the historical snapshot read-only and commits live ticket changes and activity together in a separate SQLite file. The model service calls the cached Phase 5 inference package. Tests use temporary databases for writes. [Frontend API contract](backend/API.md) | [Swagger UI](http://127.0.0.1:8000/docs)

Environment overrides are `RESOLVEIQ_HISTORY_DB` (default `database/resolveiq.db`), `RESOLVEIQ_DEMO_DB` (default `backend/runtime/demo.db`) and comma-separated `RESOLVEIQ_CORS_ORIGINS` (defaults to localhost and 127.0.0.1 on port 5173). A new live database starts with the synthetic employee and engineer directory and an empty ticket queue. Historical rebuilds leave that file intact. This loopback portfolio service has no authentication. Historical distributions use generated snapshots, recorded SLA flags have unverified contractual meaning, and resolution estimates have large errors on long cases.

## Reproduce the analytics module

Run these commands from the repository root in PowerShell using the existing virtual environment. A fresh checkout first needs the Phase 2 CSVs. The [data guide](data/README.md) gives the download, profile and processing commands. SQLite comes with Python. The builder validates all ten CSVs against their table schemas and row counts, checks foreign keys and replaces the previous snapshot only after a successful build.

```powershell
.\.venv\Scripts\python.exe -m pip install -r data-science/requirements.txt
.\.venv\Scripts\python.exe database/build_database.py
.\.venv\Scripts\python.exe database/kpis.py
.\.venv\Scripts\python.exe data-science/eda.py
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute data-science/incident_eda.ipynb --output incident_eda.executed.ipynb --output-dir data/reports
.\.venv\Scripts\python.exe -m pytest -q data-engineering/tests database/tests
```

The local snapshot lives at `database/resolveiq.db`. Query outputs and dashboard metrics are saved in `business-intelligence/sql_results.json` and `dashboard.json` under the same directory. The analysis writes `eda_results.json` and PNGs in `business-intelligence/dashboards/`. The notebook calls the same analysis code. [Metric definitions](docs/data_dictionary.md) | [SQL questions](database/analytics.sql)

## Reproduce the machine learning module

From the repository root, generate the Phase 2 processed CSVs first. The training runner uses those CSVs directly. These commands train all twelve candidates, compare validation scores, write three fitted pipelines and evaluate the saved winners. The final command runs the tests for all completed modules.

```powershell
.\.venv\Scripts\python.exe -m pip install -r data-science/requirements.txt
$env:PYTHONPATH = 'data-science'
.\.venv\Scripts\python.exe -m resolveiq_ml.train
.\.venv\Scripts\python.exe data-science/example_predictions.py
.\.venv\Scripts\python.exe -m pytest -q data-engineering/tests database/tests data-science/tests
```

Load the inference functions from `resolveiq_ml.inference` with `data-science` on the Python path. The single-record functions accept ticket text or an intake feature dictionary. `predict_batch(task, records)` accepts a list for `ticket`, `sla`, or `duration`. Omit unavailable incident fields or send JSON null. Use actual opening values as documented in the examples. Each result includes the model version. Saved models live in `data-science/models/` and are ignored by Git. [Model cards](data-science/model_cards.md) | [Metrics](data-science/model_reports/metrics.json) | [Requests and responses](data-science/model_reports/examples.json)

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
