"""Build source-labelled Phase 2 tables from the verified local CSV files."""
import json
from pathlib import Path
from contextlib import ExitStack
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd

from download_datasets import DATA, INCIDENT_CSV
from synthetic_demo import demo_tables

DATES = ("opened_at", "sys_created_at", "sys_updated_at", "resolved_at", "closed_at")
COUNTS = ("sys_mod_count", "reassignment_count", "reopen_count")
FLAGS = ("active", "made_sla", "knowledge", "u_priority_confirmation")
SEVERITY = ["priority", "urgency", "impact"]
LEVELS = ["1 - High", "2 - Medium", "3 - Low"]
DOMAINS = {
    "priority": ["1 - Critical", "2 - High", "3 - Moderate", "4 - Low"],
    "urgency": LEVELS, "impact": LEVELS,
    "incident_state": ["New", "Active", "Resolved", "Closed", "Awaiting User Info",
                       "Awaiting Vendor", "Awaiting Problem", "Awaiting Evidence"],
    "contact_type": ["Phone", "Self service", "Email", "IVR", "Direct opening"],
    "notify": ["Do Not Notify", "Send Email"],
}
INTAKE_FEATURES = ["initial_opening_hour", "initial_day_of_week", "initial_month",
                   "initial_priority", "initial_urgency", "initial_impact"]


def clean_events(raw):
    events = raw.apply(lambda col: col.str.strip().replace({"": pd.NA, "?": pd.NA}))
    if events.number.isna().any():
        raise ValueError("Missing incident identifier")
    for col in events.columns.difference([*DATES, *COUNTS, *FLAGS]):
        events[col] = events[col].str.replace(r"\s+", " ", regex=True)
    before = events.isna().sum()
    for col in DATES:
        events[col] = pd.to_datetime(events[col], format="%d/%m/%Y %H:%M", errors="coerce")
    for col in COUNTS:
        n = pd.to_numeric(events[col], errors="coerce")
        events[col] = n.where(n.between(0, 2**31 - 1) & n.mod(1).eq(0)).astype("Int64")
    for col in FLAGS:
        events[col] = events[col].str.lower().map({"true": True, "false": False}).astype("boolean")
    for col, allowed in DOMAINS.items():
        events[col] = events[col].str.casefold().map({x.casefold(): x for x in allowed})
    invalid = (events.isna().sum() - before).to_dict()
    events["source_row"] = np.arange(1, len(events) + 1)
    events["source"] = "uci_498"
    events = events.sort_values(["number", "sys_updated_at", "sys_mod_count", "source_row"])
    return events, invalid


def summarize(events):
    first = events.drop_duplicates("number").set_index("number")
    last = events.drop_duplicates("number", keep="last").set_index("number")
    ambiguous = events.loc[events.duplicated(["number", "sys_updated_at", "sys_mod_count"],
                                             keep=False), "number"]
    unknown_order = events.loc[events.sys_updated_at.isna() | events.sys_mod_count.isna(), "number"]
    result = first[["source", "opened_at"]].copy()
    unresolved_order = result.index.isin(pd.concat([ambiguous, unknown_order]))
    regression = events.groupby("number").sys_mod_count.diff().lt(0)
    before_opening = events.sys_updated_at.lt(events.opened_at)
    suspect = events.loc[regression | before_opening, "number"]
    result["order_uncertain"] = unresolved_order | result.index.isin(suspect)
    result["initial_snapshot_available"] = (
        first.sys_mod_count.eq(0).fillna(False) & ~result.order_uncertain
    )
    result["initial_opening_hour"] = first.opened_at.dt.hour
    result["initial_day_of_week"] = first.opened_at.dt.day_of_week
    result["initial_month"] = first.opened_at.dt.month
    for col in SEVERITY:
        result["initial_" + col] = first[col].where(result.initial_snapshot_available)
    for col in ["resolved_at", "closed_at", "reassignment_count", "reopen_count", "made_sla"]:
        name = "recorded_sla_indicator" if col == "made_sla" else col
        result["final_" + name] = last[col].where(~unresolved_order)
    invalid_intervals = {}
    for col, end in [("resolution", "resolved_at"), ("closure", "closed_at")]:
        hours = (result["final_" + end] - result.opened_at).dt.total_seconds() / 3600
        invalid_intervals[col] = int(hours.lt(0).sum())
        result["final_" + col + "_hours"] = hours.where(hours.ge(0))
    inverted = result.final_resolved_at.gt(result.final_closed_at)
    invalid_intervals["resolution_after_closure"] = int(inverted.sum())
    result.loc[inverted, "final_resolution_hours"] = np.nan
    return result.reset_index(), invalid_intervals


def join_tickets(folder):
    parts = []
    for split in ("train", "test"):
        texts, labels = [pd.read_csv(folder / f"{prefix}_{split}.csv", dtype="string",
                                     keep_default_na=False) for prefix in ("X", "y")]
        for frame in (texts, labels):
            frame["id"] = frame.id.str.strip()
            if frame.id.eq("").any() or frame.id.duplicated().any():
                raise ValueError(f"Missing or duplicate ticket ID in {split}")
        part = texts.merge(labels, on="id", how="outer", validate="one_to_one", indicator=True)
        if not part.pop("_merge").eq("both").all():
            raise ValueError(f"Unmatched text and label IDs in {split}")
        part["category_truth"] = part.category_truth.str.strip()
        if part.text.str.strip().eq("").any() or part.category_truth.eq("").any():
            raise ValueError(f"Missing ticket text or category in {split}")
        part["split"] = split
        parts.append(part)
    tickets = pd.concat(parts, ignore_index=True)
    if tickets.id.duplicated().any():
        raise ValueError("A ticket ID occurs in both published splits")
    tickets["exact_text_overlap"] = tickets.groupby("text").split.transform("nunique").gt(1)
    key = tickets.text.str.normalize("NFKC").str.casefold().str.split().str.join(" ")
    tickets["normalized_text_overlap"] = tickets.groupby(key).split.transform("nunique").gt(1)
    tickets["evaluation_eligible"] = tickets.split.eq("test") & ~tickets.normalized_text_overlap
    tickets["source"] = "zenodo_7648117"
    return tickets


def main():
    raw = pd.read_csv(DATA / "raw/incidents" / INCIDENT_CSV, dtype="string",
                      keep_default_na=False, skip_blank_lines=False)
    events, invalid = clean_events(raw)
    incidents, intervals = summarize(events)
    tickets = join_tickets(DATA / "raw/support_tickets")
    if (len(events), len(incidents), len(tickets)) != (141712, 24918, 2229):
        raise ValueError("Output counts differ from the verified source release")
    tables = {"processed/incident_events_clean": events, "processed/incidents_clean": incidents,
              "processed/support_tickets_clean": tickets, **demo_tables()}
    report = {
        "dimensions_rows_columns": {k: list(v.shape) for k, v in tables.items()},
        "invalid_event_values_set_missing": invalid, "invalid_incident_intervals": intervals,
        "event_missing_after_cleaning": events.isna().sum().to_dict(),
        "incident_missing_after_cleaning": incidents.isna().sum().to_dict(),
        "incidents_with_update_time_ties": events.loc[
            events.duplicated(["number", "sys_updated_at"], keep=False), "number"].nunique(),
        "incidents_with_uncertain_order": int(incidents.order_uncertain.sum()),
        "events_before_opening": int(events.sys_updated_at.lt(events.opened_at).sum()),
        "incidents_with_decreasing_update_counter": events.loc[
            events.groupby("number").sys_mod_count.diff().lt(0), "number"].nunique(),
        "incidents_without_initial_snapshot": int((~incidents.initial_snapshot_available).sum()),
        "intake_feature_allowlist": INTAKE_FEATURES,
        "recorded_sla_by_value": incidents.final_recorded_sla_indicator.astype("string").value_counts().to_dict(),
        "tickets_by_split": tickets.split.value_counts().to_dict(),
        "tickets_by_category": tickets.category_truth.value_counts().to_dict(),
        "distinct_exact_shared_texts": tickets.loc[tickets.exact_text_overlap, "text"].nunique(),
        "overlapping_rows_by_split": tickets.groupby("split")[
            ["exact_text_overlap", "normalized_text_overlap"]].sum().to_dict(),
        "eligible_test_rows": int(tickets.evaluation_eligible.sum()),
    }
    outputs = {DATA / (name + ".csv"): frame for name, frame in tables.items()}
    outputs[DATA / "reports/cleaning_report.json"] = None
    with ExitStack() as cleanup:
        staged = {}
        for target, frame in outputs.items():
            target.parent.mkdir(exist_ok=True)
            with NamedTemporaryFile(mode="w", dir=target.parent, encoding="utf-8",
                                    newline="", delete=False) as stream:
                path = Path(stream.name)
                cleanup.callback(path.unlink, missing_ok=True)
                if frame is None:
                    json.dump(report, stream, indent=2, allow_nan=False)
                    stream.write("\n")
                else:
                    frame.to_csv(stream, index=False, date_format="%Y-%m-%d %H:%M:%S")
                staged[target] = path
        for target, path in staged.items():
            path.replace(target)
    print(json.dumps(report["dimensions_rows_columns"]))


if __name__ == "__main__":
    main()

