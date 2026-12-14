"""Describe the raw CSVs without changing them. Run after download_datasets.py."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from download_datasets import DATA, INCIDENT_CSV, TICKET_MD5, checksum


def profile_file(path, id_column, markers):
    # Keep literal fields for exact comparisons. Use a second, typed view for statistics.
    options = dict(keep_default_na=False, skip_blank_lines=False, low_memory=False)
    literal = pd.read_csv(path, dtype=str, **options)
    frame = pd.read_csv(path, na_values=markers, **options)
    if id_column not in frame:
        raise ValueError(f"{path.name} is missing its identifier column {id_column}")

    missing = frame.isna().sum()
    duplicates = int(literal.duplicated().sum())
    issues = []
    if missing.any():
        issues.append("Missing fields occur. See per-column counts and percentages.")
    if duplicates:
        issues.append(f"{duplicates} rows repeat every parsed field of an earlier row.")
    if frame.empty:
        issues.append("The file contains a header and zero records.")

    columns = {}
    for name in frame:
        columns[name] = {
            "dtype": str(frame[name].dtype),
            "missing": int(missing[name]),
            "missing_percent": round(100 * missing[name] / len(frame), 4) if len(frame) else None,
        }
    numeric = frame.select_dtypes(include="number").drop(columns=[id_column], errors="ignore")
    summary = {}
    if len(numeric.columns):
        summary = json.loads(numeric.describe().to_json())
    result = {
        "file": path.name,
        "sha256": checksum(path, "sha256"),
        "rows": len(frame),
        "column_count": len(columns),
        "columns": columns,
        "missing_markers": markers,
        "duplicate_rows_after_first": duplicates,
        "identifier": id_column,
        "unique_nonmissing_ids": int(frame[id_column].nunique()),
        "sample_records": json.loads(frame.head(3).to_json(orient="records")),
        "numeric_summary": summary,
        "potential_quality_issues": issues,
    }
    return result, literal


def profile(data):
    files = {}
    incident, _ = profile_file(data / "raw/incidents" / INCIDENT_CSV, "number", ["", "?"])
    files[INCIDENT_CSV] = incident
    tickets = {}
    for name in TICKET_MD5:
        files[name], tickets[name] = profile_file(data / "raw/support_tickets" / name, "id", [""])

    # Text and label CSVs describe the same tickets within each split.
    splits = {}
    for split in ("train", "test"):
        texts = tickets[f"X_{split}.csv"]
        labels = tickets[f"y_{split}.csv"]
        text_ids, label_ids = texts["id"], labels["id"]
        splits[split] = {
            "text_and_label_ids_match_in_order": text_ids.equals(label_ids),
            "ids_only_in_text": len(set(text_ids) - set(label_ids)),
            "ids_only_in_labels": len(set(label_ids) - set(text_ids)),
            "repeated_text_ids_after_first": int(text_ids.duplicated().sum()),
            "repeated_label_ids_after_first": int(label_ids.duplicated().sum()),
            "category_counts": labels["category_truth"].value_counts().to_dict(),
        }
    train, test = tickets["X_train.csv"], tickets["X_test.csv"]
    return {
        "pandas_version": pd.__version__,
        "files": files,
        "support_ticket_split_checks": splits,
        "distinct_ids_in_both_splits": len(set(train["id"]) & set(test["id"])),
        "distinct_nonempty_texts_in_both_splits": len((set(train["text"]) & set(test["text"])) - {""}),
    }


def main():
    report = profile(DATA)
    folder = DATA / "reports"
    folder.mkdir(exist_ok=True)
    target = folder / "initial_profile.json"
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder, delete=False) as stage:
        temporary = Path(stage.name)
        try:
            json.dump(report, stage, indent=2, ensure_ascii=False, allow_nan=False)
            stage.write("\n")
        except BaseException:
            stage.close()
            temporary.unlink()
            raise
    try:
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Saved {target}")
    for name, stats in report["files"].items():
        print(f"{name}: {stats['rows']} rows, {stats['column_count']} columns, "
              f"{stats['unique_nonmissing_ids']} distinct IDs")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Profiling stopped: {error}") from error
