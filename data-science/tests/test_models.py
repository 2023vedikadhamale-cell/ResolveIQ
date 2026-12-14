"""Verify feature availability, partitions and the persisted integration contract."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from resolveiq_ml.features import (CUTS, DATA, FEATURES, HOURS, REPORT, SEED, SLA, equivalent,
                                  folds, incidents, partitions)
from resolveiq_ml.inference import (incident_row, load_model, predict_batch, predict_resolution_time,
                                   predict_sla_outcome, predict_ticket_category)
from resolveiq_ml.train import candidates_for

EXAMPLE = {"initial_opening_hour":9, "initial_day_of_week":0, "initial_month":3,
           "initial_priority":"3 - Moderate", "initial_urgency":"2 - Medium","initial_impact":"2 - Medium"}


@pytest.fixture(scope="module")
def frame():
    return incidents()


def test_snapshot_availability_and_schema(frame):
    events = pd.read_csv(DATA/"incident_events_clean.csv",usecols=["number","priority","sys_mod_count","sys_updated_at","opened_at"])
    available = events[events.sys_mod_count.eq(0) & events.sys_updated_at.eq(events.opened_at)]
    assert set(frame.loc[frame.initial_priority.notna(),"number"]) == set(available.number)
    assert set(FEATURES)=={"initial_priority","initial_impact","initial_urgency","initial_month",
                           "initial_day_of_week","initial_opening_hour"}
    for task in ["sla","duration"]:
        assert list(load_model(task).feature_names_in_) == FEATURES


@pytest.mark.parametrize("target,task",[(SLA,"sla"),(HOURS,"duration")])
def test_time_isolation_and_manifest(frame,target,task):
    parts,_ = partitions(frame,target)
    manifest = pd.read_csv(REPORT/(task+"_splits.csv"))
    assert manifest.number.is_unique
    for name,part in parts.items():
        assert set(part.number)==set(manifest.loc[manifest.split.eq(name),"number"])
    assert parts["train"].label_available.max() < CUTS[0] <= parts["validation"].opened_at.min()
    assert parts["validation"].label_available.max() < CUTS[1] <= parts["test"].opened_at.min()


def test_ticket_fold_isolation_and_reproducibility():
    tickets = pd.read_csv(DATA/"support_tickets_clean.csv",dtype={"id":str})
    train = tickets[tickets.split.eq("train")]
    key = train.text.map(equivalent)
    manifest = pd.read_csv(REPORT/"ticket_splits.csv",dtype={"id":str}).set_index("id")
    assert len(tickets)==2229 and tickets.id.is_unique
    assert len(train)==1572 and len(tickets[tickets.evaluation_eligible])==530
    assert set(key).isdisjoint(tickets.loc[tickets.evaluation_eligible,"text"].map(equivalent))
    for index,((tr,va),(tr2,va2)) in enumerate(zip(folds(train),folds(train))):
        assert set(key.iloc[tr]).isdisjoint(key.iloc[va])
        np.testing.assert_array_equal(tr,tr2)
        np.testing.assert_array_equal(va,va2)
        assert manifest.loc[train.id.iloc[va],"validation_fold"].eq(index).all()


@pytest.mark.parametrize("task",["sla","duration"])
def test_seeded_bounded_configuration(task):
    candidates = candidates_for(task)
    for name in ["Random forest","XGBoost"]:
        assert candidates[name].random_state == SEED
        assert candidates[name].n_estimators <= 100


@pytest.mark.parametrize("invalid",[{}, {"initial_month":0},{"initial_day_of_week":7},
                         {"initial_month":True},{"initial_priority":"Urgent"},{"number":"INC1"},
                         {"made_sla":False},{"final_resolution_hours":3}, {"initial_impact":None}])
def test_reject_invalid_features(invalid):
    with pytest.raises(ValueError):
        incident_row(invalid)


def test_single_batch_and_json():
    metrics = json.loads((REPORT/"metrics.json").read_text())
    for task,func,inputs,key in [
        ("ticket",predict_ticket_category,["Outlook will not open","VPN accès impossible"],"predicted_category"),
        ("sla",predict_sla_outcome,[EXAMPLE,{"initial_month":5}],"predicted_recorded_sla_indicator"),
        ("duration",predict_resolution_time,[EXAMPLE,{"initial_month":5}],"predicted_resolution_hours")]:
        batch = predict_batch(task,inputs)
        assert batch == [func(item) for item in inputs]
        for result in batch:
            assert set(result)=={"model_version",key} and result["model_version"]==metrics["version"]
            json.dumps(result,allow_nan=False)
            if task=="duration":
                assert result[key]>=0
            if task=="sla":
                assert isinstance(result[key],bool)
            if task=="ticket":
                assert result[key] in metrics["ticket"]["test"]["published"]["labels"]


@pytest.mark.parametrize("items",[[],[""],[None],["  "],["valid",5]])
def test_invalid_text_batch(items):
    with pytest.raises(ValueError):
        predict_batch("ticket",items)

def test_saved_models_reproduce_held_out_scores(frame):
    from sklearn.metrics import average_precision_score, f1_score, mean_absolute_error
    metrics = json.loads((REPORT/"metrics.json").read_text())
    tickets = pd.read_csv(DATA/"support_tickets_clean.csv")
    eligible = tickets.loc[tickets.evaluation_eligible]
    report = metrics["ticket"]["test"]["controlled"]
    pred = load_model("ticket").predict(eligible.text)
    assert report["macro_f1"] == pytest.approx(f1_score(eligible.category_truth,pred,
        labels=report["labels"],average="macro",zero_division=0))
    for task,target in [("sla",SLA),("duration",HOURS)]:
        test = partitions(frame,target)[0]["test"]
        model = load_model(task)
        if task=="sla":
            ap = average_precision_score(test[target],model.predict_proba(test[FEATURES])[:,1])
            assert metrics[task]["test"]["average_precision"] == pytest.approx(ap)
        else:
            predictions = model.predict(test[FEATURES])
            assert np.isfinite(predictions).all() and (predictions>=0).all()
            assert metrics[task]["test"]["mae"] == pytest.approx(mean_absolute_error(test[target],predictions))
