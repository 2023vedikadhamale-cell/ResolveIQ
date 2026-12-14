"""Small evaluation helpers. All errors for duration models are in elapsed hours."""
import numpy as np
from sklearn import metrics as m
from sklearn.calibration import calibration_curve


def ticket_scores(y, pred, labels):
    report = m.classification_report(y,pred,labels=labels,output_dict=True,zero_division=0)
    return {"n": len(y), "accuracy": m.accuracy_score(y,pred),
            "macro_precision": report["macro avg"]["precision"], "macro_recall": report["macro avg"]["recall"],
            "macro_f1": report["macro avg"]["f1-score"], "weighted_f1": report["weighted avg"]["f1-score"],
            "macro_f1_supported_classes": float(np.mean([report[c]["f1-score"] for c in labels if report[c]["support"]])),
            "classes": {c: report[c] for c in labels}, "labels": list(labels),
            "confusion_matrix": m.confusion_matrix(y,pred,labels=labels).tolist()}


def sla_scores(model, X, y):
    prob = model.predict_proba(X)[:,1]
    pred = model.predict(X)
    observed, mean_score = calibration_curve(y,prob,n_bins=5,strategy="quantile")
    return {"accuracy": m.accuracy_score(y,pred), "precision": m.precision_score(y,pred,zero_division=0),
            "recall": m.recall_score(y,pred), "f1": m.f1_score(y,pred),
            "roc_auc": m.roc_auc_score(y,prob), "average_precision": m.average_precision_score(y,prob),
            "confusion_matrix": m.confusion_matrix(y,pred,labels=[0,1]).tolist(),
            "brier": m.brier_score_loss(y,prob), "calibration_mean_score":mean_score.tolist(),
            "calibration_observed_fraction":observed.tolist()}


def duration_scores(y,pred):
    return {"mae": m.mean_absolute_error(y,pred), "rmse": m.root_mean_squared_error(y,pred),
            "r2": m.r2_score(y,pred), "median_absolute_error": m.median_absolute_error(y,pred)}


def error_slices(y,pred,threshold):
    error = np.abs(y-pred)
    return {name: {"n": int(mask.sum()), "mae": float(error[mask].mean()) if mask.any() else None,
                   "mean_signed_error": float((pred-y)[mask].mean()) if mask.any() else None}
            for name,mask in [("long",y>=threshold),("other",y<threshold)]}
