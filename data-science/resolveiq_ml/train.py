"""Train with fixed candidate configurations. Test data is scored only after selection."""
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path
from tempfile import NamedTemporaryFile

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC
from xgboost import XGBClassifier, XGBRegressor

from .features import (ARTIFACT, CUTS, DATA, FEATURES, HOURS, REPORT, SEED, SEVERITY, SLA,
                       encoder, equivalent, folds, incidents, nonnegative_expm1, partitions)
from .evaluation import duration_scores, error_slices, sla_scores, ticket_scores
from . import plots


def persist(name, model, model_version):
    model.resolveiq_version_ = model_version
    with NamedTemporaryFile(dir=ARTIFACT,delete=False) as stream:
        temporary = Path(stream.name)
    try:
        joblib.dump(model,temporary,compress=3)
        temporary.replace(ARTIFACT / (name+".joblib"))
    finally:
        temporary.unlink(missing_ok=True)


def train_tickets(model_version):
    data = pd.read_csv(DATA / "support_tickets_clean.csv",dtype={"id":str})
    train = data.loc[data.split.eq("train")]
    test = data.loc[data.split.eq("test")]
    eligible = test.loc[test.evaluation_eligible]
    if (not data.id.is_unique or set(train.text.map(equivalent)) & set(eligible.text.map(equivalent))):
        raise ValueError("Ticket split isolation failed")
    labels = sorted(train.category_truth.unique())
    cv = folds(train)
    algorithms = {"Dummy":DummyClassifier(strategy="most_frequent"), "Multinomial NB":MultinomialNB(),
                  "Logistic regression":LogisticRegression(class_weight="balanced",max_iter=500,random_state=SEED),
                  "Linear SVM":LinearSVC(class_weight="balanced",random_state=SEED)}
    candidates, scores = {}, {}
    fold_ids = pd.Series(index=train.index,dtype="Int64")
    for fold,(_,valid) in enumerate(cv):
        fold_ids.iloc[valid] = fold
    for name, classifier in algorithms.items():
        pipeline = make_pipeline(TfidfVectorizer(preprocessor=equivalent,analyzer="char",
                                 ngram_range=(2,5),min_df=2,max_features=35000,sublinear_tf=True),classifier)
        values = []
        for fit_idx, val_idx in cv:
            model = clone(pipeline).fit(train.text.iloc[fit_idx],train.category_truth.iloc[fit_idx])
            values.append(f1_score(train.category_truth.iloc[val_idx],model.predict(train.text.iloc[val_idx]),
                                   labels=labels,average="macro",zero_division=0))
        candidates[name] = pipeline
        scores[name] = {"fold_macro_f1":values,"mean_macro_f1":float(np.mean(values))}
    winner = max(scores,key=lambda k:scores[k]["mean_macro_f1"])
    model = candidates[winner].fit(train.text, train.category_truth)
    dummy = clone(candidates["Dummy"]).fit(train.text,train.category_truth)
    subsets = {"published":test, "controlled":eligible}
    def evaluate(est):
        return {k:ticket_scores(v.category_truth,est.predict(v.text),labels) for k,v in subsets.items()}
    result = evaluate(model)
    persist("ticket",model,model_version)
    plots.ticket_plots(result)
    plots.compare("ticket",{k:v["mean_macro_f1"] for k,v in scores.items()},"Mean grouped CV macro F1")
    data.assign(validation_fold=fold_ids)[["id","category_truth","split","validation_fold","evaluation_eligible"]].to_csv(
        REPORT / "ticket_splits.csv",index=False)
    return {"winner":winner,"selection":"highest mean grouped four-fold macro F1","validation":scores,
            "test":result,"baseline_test":evaluate(dummy),"train_n":len(train),"distinct_training_groups":train.text.map(equivalent).nunique(),
            "limitations":"Normalization misses paraphrases. Confidence is withheld without calibration evidence."}


def candidates_for(task):
    forest = dict(n_estimators=60,max_depth=8,min_samples_leaf=12,n_jobs=1,random_state=SEED)
    boost = dict(n_estimators=70,max_depth=3,learning_rate=.08,n_jobs=1,random_state=SEED,tree_method="hist")
    if task=="sla":
        return {"Dummy":DummyClassifier(strategy="prior"),
                "Logistic regression":LogisticRegression(class_weight="balanced",max_iter=500,random_state=SEED),
                "Random forest":RandomForestClassifier(**forest,class_weight="balanced"),
                "XGBoost":XGBClassifier(**boost)}
    return {"Dummy median":DummyRegressor(strategy="median"), "Ridge":Ridge(alpha=1),
            "Random forest":RandomForestRegressor(**forest),"XGBoost":XGBRegressor(**boost)}


def train_incidents(task, df, model_version):
    binary = task=="sla"
    target = SLA if binary else HOURS
    parts, info = partitions(df,target)
    train, valid, test = (parts[k] for k in ["train","validation","test"])
    fitted, scores = {}, {}
    for name, estimator in candidates_for(task).items():
        if not binary and name!="Dummy median":
            estimator = TransformedTargetRegressor(regressor=estimator,func=np.log1p,inverse_func=nonnegative_expm1)
        pipeline = make_pipeline(encoder(),estimator)
        pipeline.fit(train[FEATURES],train[target])
        fitted[name] = pipeline
        scores[name] = (sla_scores(pipeline,valid[FEATURES],valid[target]) if binary else
                        duration_scores(valid[target],pipeline.predict(valid[FEATURES])))
    criterion = "average_precision" if binary else "mae"
    values = {k:v[criterion] for k,v in scores.items()}
    winner = (max if binary else min)(values,key=values.get)
    model = fitted[winner]
    baseline = fitted[next(iter(fitted))]
    def evaluate(est):
        if binary:
            return sla_scores(est,test[FEATURES],test[target])
        return duration_scores(test[target],est.predict(test[FEATURES]))
    result = {"winner":winner,"selection":criterion,"splits":info,"validation":scores,
              "test":evaluate(model),"baseline_test":evaluate(baseline),"features":FEATURES,
              "eligible_before_purge":sum(v["n"]+v["purged"] for v in info.values())}
    scoring = "average_precision" if binary else "neg_mean_absolute_error"
    importance = permutation_importance(model,valid[FEATURES],valid[target],scoring=scoring,
                                        n_repeats=5,random_state=SEED)
    result["permutation_importance"] = dict(zip(FEATURES,importance.importances_mean.tolist()))
    if binary:
        result.update(positive_class="final recorded flag True",limitations="No historical policy deadline. Class output only.")
    else:
        threshold = train[target].quantile(.95)
        result.update(train_p95_hours=threshold,train_skew=train[target].skew(),
                      test_errors=error_slices(test[target],model.predict(test[FEATURES]),threshold),
                      limitations="Maturity filtering favors faster completed cases; extreme durations are underrepresented.")
    pd.concat([v[["number","opened_at","label_available"]].assign(split=k) for k,v in parts.items()]).to_csv(
        REPORT / (task+"_splits.csv"),index=False)
    plots.compare(task,values,criterion)
    plots.structured_plots(task,test[target],model,test[FEATURES],result["permutation_importance"])
    persist(task,model,model_version)
    return result


def main():
    ARTIFACT.mkdir(exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    packages = {k:version(k) for k in ["scikit-learn","xgboost","pandas","numpy","joblib","scipy","matplotlib"]}
    inputs = {}
    for filename in ["incidents_clean.csv","incident_events_clean.csv","support_tickets_clean.csv"]:
        with (DATA / filename).open("rb") as stream:
            inputs[filename] = hashlib.file_digest(stream,"sha256").hexdigest()
    digest = hashlib.sha256(json.dumps([inputs,packages],sort_keys=True).encode())
    for path in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(path.read_bytes())
    model_version = "phase5-"+digest.hexdigest()[:12]
    result = {"version":model_version,"seed":SEED,"packages":packages,"python":platform.python_version(),
              "input_sha256":inputs,"cutoffs":[str(c) for c in CUTS],"ticket":train_tickets(model_version)}
    df = incidents()
    result["same_minute_severity_records"] = int(df[SEVERITY].notna().any(axis=1).sum())
    for task in ["sla","duration"]:
        result[task] = train_incidents(task,df,model_version)
    (REPORT/"metrics.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print({k:result[k]["winner"] for k in ["ticket","sla","duration"]})


if __name__=="__main__":
    main()
