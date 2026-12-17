# ResolveIQ | Verified MVP summary

Final local audit, 16 December 2026. [Architecture](architecture.md) · [API](../backend/API.md) · [Model evidence](../data-science/model_reports/metrics.json)

## Scope and integrity

| Area | Verified result |
| --- | --- |
| UCI | 141,712 events, 36 original fields, 38 cleaned fields and 24,918 distinct incidents with 18 summary fields |
| Zenodo | 2,229 texts in seven categories, 1,572 training and 657 published test records. The 530 controlled tests exclude normalized training matches. |
| Synthetic snapshot | 3 departments, 12 employees, 6 engineers, 3 policies, 12 tickets, 12 cost rows and 8 ratings |
| SQLite | 10 snapshot tables plus 4 persistent demo tables. Both databases returned ok from quick_check. |
| Analytics | 24 named SQL queries, 10 EDA charts and five documented business findings |
| Application | 29 OpenAPI operations across eight React pages. A separate redirect opens Swagger. |
| Technologies | Python, pandas, NumPy, SQLite, SciPy, Matplotlib, Seaborn, Jupyter, scikit-learn, XGBoost, Joblib, FastAPI, Pydantic, Uvicorn, HTTPX, React, JavaScript, Vite, Tailwind, Recharts, Lucide, React Router, ONNX Runtime, Tokenizers, pytest and Playwright |

Historical requests use SQLite read-only mode. Tests exercised foreign keys, isolated rebuilds, restart persistence, a forced activity-write rollback and archival. The final audit reused existing datasets and trained models. Only test fixtures were rebuilt. No user ticket changes were required.

## Evaluation

Four candidates per task gave **12 candidates**. Four grouped folds kept equivalent training texts together. Incident models used April 18 and May 9, 2016 cutoffs and excluded earlier labels unavailable by the next window.

| Linear SVM test | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Published, 657 | .8417 | .8201 | .8019 | .8100 | .8398 |
| Controlled, 530 | .8094 | .6669 | .6475 | .6559 | .8068 |

The seven-class convention assigns zero to undefined scores. All 58 published EOL examples were excluded by overlap control. Macro F1 on the six represented classes was .7652.

- **Random forest**, 5,638 held-out incidents. Recorded True is positive. Accuracy .7751, precision .7738, recall .9998, F1 .8724, ROC-AUC .6833 and average precision .8657 versus .7689 baseline. Only 36 of 1,303 False flags were identified. No calibrated probability or verified contractual interpretation.
- **Ridge**, 5,439 held-out incidents. MAE 134.59 h, median absolute error 15.99 h, RMSE 462.27 h and R² −.0597. The training-median baseline had MAE 140.44 h and RMSE 461.63 h. Mean underestimation reached 1,153.07 h for 447 long cases. Earlier-window filtering favors faster completions.
- **MiniLM retrieval**, 24 articles, 48 chunks, 384 dimensions. Hit@3 1.000, MRR@3 1.000 and precision@3 .3333. One expected document per question limits this precision measure to one third. Five unrelated examples produced zero matches. Small hand-authored fixtures cannot establish generalization. Live mode was retrieval-only. Provider tests mocked generation. [Evaluation](../backend/knowledge/evaluation.json)

## Verification record

| Check | Passed | Failed |
| --- | ---: | ---: |
| Data engineering | 9 | 0 |
| SQLite and analytics | 5 | 0 |
| ML and inference | 22 | 0 |
| Core backend | 16 | 0 |
| Assistant | 10 | 0 |
| Node unit tests | 4 | 0 |
| Chrome smoke scenario | 1 | 0 |

Python total 62. ESLint passed. Vite built successfully with one size warning for the 782.63 kB minified JS bundle (233.98 kB gzip). Chrome covered desktop navigation, mobile width, ticket lifecycle, three predictions, historical filtering, retrieval, abstention and an offline response. The application is local and unauthenticated.

## Publication review

The working-tree scan found no obvious secret literals or machine-specific paths in source. The example environment file has empty credential fields. Local environments, database files, raw inputs, model binaries, generated indexes, dependencies and build output are ignored. The two incident manifests retain anonymized IDs, times and split labels. The ticket manifest contains IDs, labels, folds and eligibility, with no description text. Keep the CC BY 4.0 credits with these derivatives. [Source credits](../data/README.md)

Before publishing, inspect the tracked Word blueprint for author metadata and review the unusually named root file beginning “ResolveIQ project structure”. Review whether record-level manifests belong in the intended public distribution. This audit covers the present files and index, not every historical Git object. The final preparation did not change Git history or publish the repository.
