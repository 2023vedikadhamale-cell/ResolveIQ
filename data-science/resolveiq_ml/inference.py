"""Local integration contract. JSON null or an omitted field means unavailable at intake."""
from functools import lru_cache
from numbers import Integral

import joblib
import numpy as np
import pandas as pd

from .features import ARTIFACT, DOMAINS, FEATURES, LIMITS


@lru_cache(maxsize=3)
def _load(path, modified):
    return joblib.load(path)


def load_model(task):
    if task not in {"ticket", "sla", "duration"}:
        raise ValueError("Unknown model")
    path = ARTIFACT / (task + ".joblib")
    return _load(path, path.stat().st_mtime_ns)


def incident_row(record):
    if not isinstance(record, dict) or set(record).difference(FEATURES):
        raise ValueError("Expected an object containing only supported intake fields")
    row = {}
    for name in FEATURES:
        value = record.get(name)
        if value is None:
            row[name] = np.nan
        elif name in DOMAINS:
            if not isinstance(value,str) or value not in DOMAINS[name]:
                raise ValueError(f"Invalid {name}")
            row[name] = value
        else:
            low, high = LIMITS[name]
            if isinstance(value,bool) or not isinstance(value,Integral) or not low <= value <= high:
                raise ValueError(f"{name} requires an integer between {low} and {high}")
            row[name] = int(value)
    if all(pd.isna(v) for v in row.values()):
        raise ValueError("At least one observed intake feature is required")
    return row


def predict_batch(task, records):
    if not isinstance(records,list) or not records:
        raise ValueError("Provide a nonempty list of records")
    if task=="ticket":
        if any(not isinstance(text,str) or not text.strip() for text in records):
            raise ValueError("Ticket text must be a nonempty string")
        inputs = records
    elif task in {"sla","duration"}:
        inputs = pd.DataFrame([incident_row(r) for r in records],columns=FEATURES)
        for name in DOMAINS:
            inputs[name] = inputs[name].astype(object)
    else:
        raise ValueError("Unknown model")
    model = load_model(task)
    predictions = model.predict(inputs)
    result = []
    for value in predictions:
        item = {"model_version":model.resolveiq_version_}
        if task=="ticket":
            item["predicted_category"] = str(value)
        elif task=="sla":
            item["predicted_recorded_sla_indicator"] = bool(value)
        else:
            item["predicted_resolution_hours"] = float(value)
        result.append(item)
    return result


def predict_ticket_category(text):
    return predict_batch("ticket",[text])[0]


def predict_sla_outcome(features):
    return predict_batch("sla",[features])[0]


def predict_resolution_time(features):
    return predict_batch("duration",[features])[0]
