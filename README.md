# ResolveIQ

A local IT service desk that combines ticket management, incident analytics, machine learning and cited troubleshooting guidance. **24,918 historical incidents · 29 API operations · 8 React pages**

[Architecture](docs/architecture.md) · [Measured results](docs/project_summary.md) · [API contract](backend/API.md) · [90-second demo](docs/demo_script.md)

![Executive dashboard with historical incident volume and SLA flag distribution](docs/screenshots/dashboard.png)

## What problem does it solve?

A single incident can generate dozens of updates. Counting each update as a new request inflates demand, while an average can hide how long most people wait. ResolveIQ preserves the event timeline, calculates metrics once per incident and gives operators a separate synthetic queue to demonstrate assignment, resolution and reopening.

- **Explore demand.** Search read-only incident histories, compare opening groups and inspect statistical results.
- **Manage work.** Assign synthetic tickets to the least-loaded engineer, record resolution notes and archive tickets with their history intact.
- **Evaluate predictions.** Compare three fitted models with baselines and inspect the effect of duplicate text on evaluation.
- **Find guidance.** Search 24 original demonstration articles and expand the source behind each response.

| Live tickets · isolated synthetic examples | Prediction lab · illustrative inputs |
| --- | --- |
| [![Live tickets](docs/screenshots/tickets.png)](docs/screenshots/tickets.png) | [![Prediction lab](docs/screenshots/lab.png)](docs/screenshots/lab.png) |
| **Historical incident explorer** | **Knowledge assistant** |
| [![Incident explorer](docs/screenshots/incidents.png)](docs/screenshots/incidents.png) | [![Assistant](docs/screenshots/assistant.png)](docs/screenshots/assistant.png) |

More screens · [Analytics](docs/screenshots/analytics.png) · [Model performance](docs/screenshots/models.png) · [System status](docs/screenshots/system.png) · [Swagger](docs/screenshots/swagger.png)

## How it works

React Router connects eight pages built with Vite, Tailwind CSS and Recharts. FastAPI validates requests with Pydantic and reads a SQLite snapshot plus generated analytics reports. A separate writable SQLite file stores live demo tickets. The backend loads saved scikit-learn pipelines through Joblib. [Six architecture diagrams](docs/architecture.md)

| Repository path | Responsibility |
| --- | --- |
| `data-engineering/`, `data/` | Verify downloads, profile input, normalize types, order updates, derive incident summaries and flag overlapping texts |
| `database/` | Build the read-only snapshot, run 24 SQL analyses and export dashboard KPIs |
| `business-intelligence/` | Historical aggregates, SciPy test results, charts and business insights |
| `data-science/` | Pandas and NumPy analysis, notebook, scikit-learn and XGBoost comparisons, inference and evaluation |
| `backend/`, `frontend/` | HTTP services, retrieval, React interface and integration tests |
| `docs/` | Requirements, diagrams, portfolio evidence and interview material |

### Data and findings

The UCI log has 141,712 events. Of 24,918 incidents, 23,362 have measured resolution times. Median resolution was **22.10 hours**, mean **178.17 hours** and the 95th percentile **710.52 hours**. Group 70 received 51.32% of openings. Reassignments and duration had Spearman ρ = 0.528. Missing durations cluster among cases with zero reassignments, limiting causal interpretation. The 63.42% recorded True rate has unverified contractual meaning. [Business analysis](business-intelligence/insights.md)

| Task | Selected model | Held-out result and caveat |
| --- | --- | --- |
| Ticket category | Character TF-IDF + Linear SVM | 84.2% accuracy on 657 published tests and 80.9% on 530 overlap-controlled tests. The latter contains no EOL examples. |
| Recorded SLA flag | Random forest | ROC-AUC 0.683. Only 36 of 1,303 False cases identified. |
| Resolution hours | Ridge on log-transformed duration | MAE 134.59 h vs median baseline 140.44 h. Negative R² (−0.060) and large long-case errors limit scheduling use. |

Twelve candidates were evaluated using grouped text folds or chronological validation with label-availability cutoffs. [Model cards](data-science/model_cards.md) · [Metrics](data-science/model_reports/metrics.json)

The assistant searches 48 symptom and guidance chunks using MiniLM ONNX embeddings and NumPy cosine similarity, with TF-IDF fallback. The verified mode returns cited excerpts. Generation is optional. The tests mock OpenAI responses and provider failure. Live generation with Ollama or OpenAI remains unverified. All 24 labelled queries ranked the expected document first. Five unrelated examples returned no matches. This small in-house evaluation covers retrieval only. [Query results](backend/knowledge/evaluation.json)

### Sources and attribution

- Claudio Amaral, Marcelo Fantinato and Sarajane Peres, *Incident management process enriched event log* (2018). [UCI release](https://doi.org/10.24432/C57S4H)
- Leonardo Santiago Benitez Pereira, *Classification of IT Support Tickets*, version 2 (2022). [Zenodo release](https://zenodo.org/records/7648117)

Both datasets use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include cleaning, aggregation, normalized overlap checks, evaluation splits and derived reports. Retain attribution with the manifests, reports and screenshots. The two releases have independent identifiers. Demo employees, costs, feedback and live ticket examples are fictional. [Data guide](data/README.md)

## Run locally on Windows

Tested with Python 3.13, Node.js 24 and Windows PowerShell. From the repository root, an existing installation can run `.\start.ps1`. For a fresh clone, prepare dependencies first.

```powershell
py -3.13 -m venv .venv
New-Item -ItemType Directory -Force backend/runtime | Out-Null
$env:TEMP = (Resolve-Path backend/runtime).Path
$env:TMP = $env:TEMP
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r backend/requirements.txt
npm.cmd --prefix frontend ci
```

Raw datasets, SQLite files, model binaries and encoder weights stay local. **Fresh checkout only** — use the following commands to reproduce missing artifacts. The training command produces new fitted artifacts and matching reports. Skip it on an existing installation with a matching release.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python data-engineering/download_datasets.py
& $python data-engineering/profile_data.py
& $python data-engineering/process_data.py
& $python database/build_database.py
& $python database/kpis.py
& $python data-science/eda.py
$env:PYTHONPATH = (Resolve-Path data-science).Path
& $python -m resolveiq_ml.train
& $python data-science/example_predictions.py
& $python -m backend.app.download_encoder
& $python -m backend.evaluate_assistant
```

Start both services in separate windows. The launcher checks required files, imports, dependencies and occupied ports. The first startup creates the live demo database from synthetic directory CSVs.

```powershell
.\start.ps1 -CheckOnly
.\start.ps1
```

Open [ResolveIQ](http://127.0.0.1:5173), [Swagger](http://127.0.0.1:8000/docs) or [health](http://127.0.0.1:8000/health). Press Ctrl+C in each server window to stop. Rerun `.\start.ps1` to restart. For manual startup, run each line in its own terminal from the root.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
npm.cmd --prefix frontend run dev
```

### Configuration and REST API

The default frontend origin is `http://127.0.0.1:5173`. Change `VITE_API_BASE_URL` in `frontend/.env.local` for a different API origin. Browser configuration is public. Backend overrides include `RESOLVEIQ_HISTORY_DB`, `RESOLVEIQ_DEMO_DB` and comma-separated `RESOLVEIQ_CORS_ORIGINS`. Keep database paths distinct.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/dashboard
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/assistant/chat -ContentType application/json -Body '{"question":"Outlook will not open"}'
```

For optional local generation, set `RESOLVEIQ_LLM_PROVIDER` to `ollama` and `RESOLVEIQ_LLM_MODEL` to an installed local model before starting the API. OpenAI requires `RESOLVEIQ_LLM_PROVIDER=openai`, a compatible model, a private backend `OPENAI_API_KEY` and explicit `RESOLVEIQ_ALLOW_PAID=1` authorization to transmit the question and top article and incur charges. Default to retrieval-only for the demo. [Endpoints, inputs and responses](backend/API.md)

## Verification

Run from the repository root with both services running, Chrome installed and port 18173 free. Temporary files use the project drive to avoid exhausting the Windows system drive. Browser ticket writes use a temporary API database.

```powershell
$env:TEMP = (Resolve-Path backend/runtime).Path
$env:TMP = $env:TEMP
.\.venv\Scripts\python.exe -m pytest -q data-engineering/tests database/tests data-science/tests backend/tests -o tmp_path_retention_policy=none
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run smoke
```

Final check passed 62 Python tests, four frontend unit tests and one Chrome smoke scenario. ESLint and Vite passed with a bundle-size warning from Vite. [Audit and limitations](docs/project_summary.md)

## Scope and roadmap

This local portfolio MVP has no authentication or role enforcement. Live search covers the current page. Historical dashboards require report regeneration when inputs change. Future work includes access controls, broader retrieval evaluation, calibration and better treatment of unresolved cases. Earlier requirements describe proposed components such as Spring Boot, PostgreSQL, Power BI and AWS. The running stack is documented above.
