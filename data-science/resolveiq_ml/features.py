"""Availability at incident opening and deterministic data partitions."""
from pathlib import Path
import unicodedata

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

HOME = Path(__file__).resolve().parents[1]
DATA = HOME.parent / "data/processed"
REPORT = HOME / "model_reports"
ARTIFACT = HOME / "models"
SEED = 42
CUTS = (pd.Timestamp("2016-04-18"), pd.Timestamp("2016-05-09"))
SEVERITY = ["initial_priority", "initial_urgency", "initial_impact"]
CALENDAR = ["initial_opening_hour", "initial_day_of_week", "initial_month"]
FEATURES = SEVERITY + CALENDAR
LEVELS = ["1 - High", "2 - Medium", "3 - Low"]
DOMAINS = {SEVERITY[0]: ["1 - Critical", "2 - High", "3 - Moderate", "4 - Low"],
           SEVERITY[1]: LEVELS, SEVERITY[2]: LEVELS}
LIMITS = dict(zip(CALENDAR, [(0,23), (0,6), (1,12)]))
SLA = "final_recorded_sla_indicator"
HOURS = "final_resolution_hours"


def equivalent(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def folds(train):
    groups = train.text.map(equivalent)
    return list(StratifiedGroupKFold(4, shuffle=True, random_state=SEED).split(
        train.text, train.category_truth, groups))


def incidents():
    df = pd.read_csv(DATA / "incidents_clean.csv", parse_dates=["opened_at","final_closed_at","final_resolved_at"])
    events = pd.read_csv(DATA / "incident_events_clean.csv", usecols=[
        "number","sys_updated_at","sys_mod_count","opened_at","priority","urgency","impact"])
    at_open = events.loc[events.sys_mod_count.eq(0) & events.sys_updated_at.eq(events.opened_at)]
    at_open = at_open.loc[~at_open.number.duplicated(keep=False)].set_index("number")
    for name in SEVERITY:
        df[name] = df.number.map(at_open[name.removeprefix("initial_")])
    last_update = pd.to_datetime(df.number.map(events.groupby("number").sys_updated_at.max()))
    df["label_available"] = pd.concat([last_update, df.final_closed_at, df.final_resolved_at], axis=1).max(axis=1)
    df.loc[last_update.isna() | df.final_closed_at.isna(), "label_available"] = pd.NaT
    if not df.number.is_unique:
        raise ValueError("Repeated incident key")
    return df


def partitions(df, target):
    valid = df[target].notna() & df.label_available.notna() & df.opened_at.notna()
    if target == HOURS:
        valid &= np.isfinite(df[target]) & df[target].ge(0)
    eligible = df.loc[valid]
    first, second = CUTS
    windows = [eligible.opened_at.lt(first), eligible.opened_at.between(first, second, inclusive="left"),
               eligible.opened_at.ge(second)]
    parts, info = {}, {}
    for name, window, cutoff in zip(["train","validation","test"], windows, [first,second,None]):
        cohort = eligible.loc[window]
        frame = cohort if cutoff is None else cohort.loc[cohort.label_available.lt(cutoff)]
        parts[name] = frame
        info[name] = {"n": len(frame), "purged": len(cohort)-len(frame),
                      "first_open": str(frame.opened_at.min()), "last_open": str(frame.opened_at.max()),
                      "last_label": str(frame.label_available.max())}
        if target == SLA:
            info[name]["class_counts"] = {str(k): int(v) for k,v in frame[target].value_counts().items()}
    return parts, info


def encoder():
    # Treat calendar bins as categories so hour 23 need not be larger in effect than hour 0.
    return ColumnTransformer([
        ("severity", make_pipeline(SimpleImputer(strategy="constant",fill_value="missing"),
                                   OneHotEncoder(handle_unknown="ignore")), SEVERITY),
        ("calendar", make_pipeline(SimpleImputer(strategy="constant",fill_value=-1),
                                   OneHotEncoder(handle_unknown="ignore")), CALENDAR)])


def nonnegative_expm1(values):
    return np.maximum(0, np.expm1(values))
