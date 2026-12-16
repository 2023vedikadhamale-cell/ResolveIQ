"""Read validated reports and check release/artifact compatibility."""
import json
import logging
from fastapi import HTTPException

from .config import ROOT
from resolveiq_ml import inference

TASKS = ("ticket","sla","duration")
CAUTIONS = {
    "ticket":"The Linear SVM returns a category only. The controlled test subset has no EOL examples.",
    "sla":"Predicts the final recorded flag. False-case identification is weak. Contractual compliance and calibrated risk are unverified.",
    "duration":"Elapsed hours. Negative held-out R-squared and large long-case errors limit scheduling use."
}


def report(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError,ValueError) as exc:
        raise HTTPException(503,f"Report unavailable: {path.name}") from exc


def insights(settings):
    try:
        lines = (settings.analytics/"insights.md").read_text(encoding="utf-8-sig").splitlines()
        keys = ["observation","evidence","implication","action","limitation"]
        items = []
        for line in lines:
            if line.startswith("## Statistical"):
                break
            if line.startswith("| ") and not line.startswith(("| Observation","| ---")):
                items.append(dict(zip(keys,[s.strip() for s in line.strip("|").split("|")],strict=True)))
        if not items:
            raise ValueError("Missing insight rows")
        return items
    except (OSError,ValueError) as exc:
        raise HTTPException(503,"Insights report unavailable") from exc


def model_status(task,metrics):
    try:
        model = inference.load_model(task)
        version = model.resolveiq_version_
        if version != metrics["version"]:
            raise ValueError("Artifact and metrics have different versions")
        return {"available":True,"version":version}
    except Exception as exc:
        logging.getLogger(__name__).warning("Model %s unavailable (%s)",task,type(exc).__name__)
        return {"available":False,"version":None}


def models(settings):
    metrics = report(settings.reports/"metrics.json")
    result = {}
    for task in TASKS:
        entry = metrics[task]
        test = entry["test"]
        if task=="ticket":
            summary = {k:{m:v[m] for m in ("n","accuracy","macro_f1")} for k,v in test.items()}
        else:
            summary = {k:v for k,v in test.items() if isinstance(v,(float,int))}
        result[task] = {**model_status(task,metrics),"algorithm":entry["winner"],"test":summary,
                        "limitations":CAUTIONS[task]}
    return result


def predict(settings,task,value):
    metrics = report(settings.reports/"metrics.json")
    if not model_status(task,metrics)["available"]:
        raise HTTPException(503,"Trained model unavailable or incompatible with metrics")
    try:
        result = inference.predict_batch(task,[value])[0]
    except Exception as exc:
        logging.getLogger(__name__).error("Inference failed for %s (%s)",task,type(exc).__name__)
        raise HTTPException(503,"Model inference unavailable") from exc
    return {**result,"limitations":CAUTIONS[task]}
