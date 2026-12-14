# ResolveIQ data guide

## Reproduce Phase 2

From the repository root in PowerShell, use the existing virtual environment. This run used Python 3.13.17, pandas 3.1.2, NumPy 2.5.5 and pytest 9.2.0. The package versions are pinned in [requirements.txt](../data-engineering/requirements.txt).

```powershell
.\.venv\Scripts\python.exe data-engineering/download_datasets.py
.\.venv\Scripts\python.exe data-engineering/profile_data.py
.\.venv\Scripts\python.exe data-engineering/process_data.py
.\.venv\Scripts\python.exe -m pytest -q data-engineering/tests
```

The first command needs internet access on the initial run. Subsequent runs verify existing bytes locally. A checksum mismatch stops ingestion and identifies the affected file. Review its origin before replacing a local copy.

## Sources, licenses and attribution

- Claudio Amaral, Marcelo Fantinato and Sarajane Peres. *Incident management process enriched event log* (2018), UCI Machine Learning Repository. The published ZIP contains an anonymised ServiceNow event log. Each record describes an incident at an update. The release omits original complaint text. [Dataset and license](https://doi.org/10.24432/C57S4H) · [Official ZIP](https://archive.ics.uci.edu/static/public/498/incident%2Bmanagement%2Bprocess%2Benriched%2Bevent%2Blog.zip)
- Leonardo Santiago Benitez Pereira. *Classification of IT Support Tickets*, version 2 (2022), Zenodo. The release contains multilingual text and manually assigned categories. ResolveIQ downloads the four CSV data files from the record. The record also hosts the author's code, model and evaluation artifacts. [Dataset, files and license](https://zenodo.org/records/7648117)
- Both records specify Creative Commons Attribution 4.0 International. When sharing data or derived work, credit the authors, link the source and license, and identify changes. Here the raw files retain their published bytes. The JSON profile is a derived analysis. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Files and how they work

| Path | Purpose |
| --- | --- |
| `raw/incidents/incident_event_log.zip` | Original archive from UCI. The downloader checks the SHA-256 fingerprint measured from the official download. |
| `raw/incidents/incident_event_log.csv` | The named ZIP member, decompressed byte for byte. Its `number` column identifies an incident across updates. |
| `raw/support_tickets/X_train.csv`, `X_test.csv` | The publisher's training and test text files. Each has `id` and `text`. Quoted fields can span several lines, so a CSV parser is needed to count records. |
| `raw/support_tickets/y_train.csv`, `y_test.csv` | The matching labels. Each has `id` and `category_truth`. These rows describe the tickets in the corresponding X file. |
| `reports/initial_profile.json` | Generated local report. Under `files`, each CSV has its dimensions, column names, inferred types, missing counts and percentages, duplicate count, distinct IDs, first three records, numerical summaries and SHA-256 fingerprint. The final section checks the splits. |
| `processed/`, `synthetic/`, `knowledge-base/` | Cleaned historical CSVs, separate fictional demo CSVs and a placeholder for future knowledge documents. |
| `.gitkeep` | An empty file that preserves a folder in a fresh checkout. Raw files and generated data stay local through the root `.gitignore`. |
| `../data-engineering/download_datasets.py` | `download` compares each file to its expected checksum, a fingerprint of its bytes. Zenodo publishes the four MD5 fingerprints. `preserve` stages a complete file and links it into place without overwriting earlier data. `extract_incidents` reads the named CSV from the verified ZIP. |
| `../data-engineering/profile_data.py` | `profile_file` uses pandas to read each CSV twice. Literal fields support exact row comparisons. A typed view supports missing-data counts and numerical summaries. `profile` checks that each text file and label file have matching IDs and measures split overlap. `main` replaces the report only after the full analysis succeeds. |
| `../data-engineering/requirements.txt` | Records the pandas, NumPy and pytest versions used for this run. The downloader uses Python's standard library. |
| `../data-engineering/tests/test_ingestion_profile.py` | Five offline tests exercise download integrity, repeat runs, conflicting files, extraction, event counting, missing markers and split comparisons using small temporary files. |

## Reading the measured results

| Input | Rows | Columns | Distinct IDs |
| --- | ---: | ---: | ---: |
| UCI incident events | 141,712 | 36 | 24,918 |
| Zenodo training texts and training labels | 1,572 per file | 2 per file | 1,572 per file |
| Zenodo test texts and test labels | 657 per file | 2 per file | 657 per file |

UCI has zero repeated rows when every parsed field is compared. An incident ID can legitimately recur as ownership or state changes. The profile counts empty fields and literal question marks as missing in UCI. For example, 27,496 event rows (19.4027%) lack an assignee and 3,141 (2.2165%) lack a resolution time. These percentages describe event rows. They cannot be interpreted directly as the share of incidents without an assignee or resolution.

Zenodo has 2,229 distinct ticket IDs and seven observed categories. Text and label IDs match in order within each split. No ID spans both splits, but **33 distinct nonempty text strings occur in both**. A future model evaluation should account for repeated wording. The profiles preserve the publisher's splits and count only empty fields as missing in these CSVs.

Numerical summaries exclude identifiers because averaging ticket numbers has no business interpretation. Date strings retain their source format. The profiler does not establish event ordering, validate SLA semantics or detect near-duplicate text. Independent source IDs provide no basis for joining UCI incidents to Zenodo tickets.


## Phase 2 cleaning results

The processor reads raw files, converts day-first timestamps, booleans and counters, standardizes category spacing and case, and retains unknown values as null. All 141,712 events remain traceable to their raw row. Five undocumented state values (`-100`) became null. No nonmissing timestamp failed parsing. The full per-column counts, output dimensions and overlap checks are generated in [cleaning_report.json](reports/cleaning_report.json).

The incident summary contains 24,918 rows. Resolution hours are available for 23,362 incidents and closure hours for all 24,918. No measured interval was negative. In 9,318 histories, updates share a minute and the update counter distinguishes their order. Six histories have a chronology warning. Five contain a decreasing counter and five contain an update before opening, with four histories in both groups. Initial severity fields are withheld for all six. The final recorded SLA value is True for 15,803 incidents and False for 9,115. It remains a source indicator.

The support ticket table keeps 1,572 train and 657 test rows across seven labels. Exact cross-split repetition affects 33 distinct texts and 125 test rows. Normalization identifies 127 overlapping test rows, leaving 530 eligible for a separate evaluation. The synthetic generator writes 3 departments, 12 employees, 6 engineers, 3 SLA policies, 12 closed demo tickets, 12 cost records and 8 feedback records.

Column definitions, intake feature selection and SLA interpretation are in the [Phase 2 data dictionary](../docs/data_dictionary.md).
