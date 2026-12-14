"""Save evaluation figures alongside machine-readable metrics."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import ConfusionMatrixDisplay, PrecisionRecallDisplay, RocCurveDisplay

from .features import REPORT


def finish(name, title):
    plt.title(title)
    plt.tight_layout()
    plt.savefig(REPORT / (name+".png"), dpi=130)
    plt.close()


def compare(task, scores, label):
    plt.figure(figsize=(7,3.5))
    plt.barh(list(scores), list(scores.values()), color="#257882")
    plt.xlabel(label)
    finish(task+"_comparison","Candidate comparison on validation data")


def ticket_plots(results):
    for split, report in results.items():
        labels = report["labels"]
        fig,ax = plt.subplots(figsize=(8,6))
        ConfusionMatrixDisplay(np.array(report["confusion_matrix"]),display_labels=labels).plot(
            ax=ax,cmap="Blues",xticks_rotation=35,colorbar=False)
        finish("ticket_matrix_"+split,"Ticket categories | "+split)
        plt.figure(figsize=(7,4))
        plt.barh(labels,[report["classes"][c]["f1-score"] for c in labels],color="#267875")
        plt.xlim(0,1)
        plt.xlabel("F1")
        finish("ticket_f1_"+split,"Per-category F1 | "+split)


def structured_plots(task,y,model,X,importance):
    plt.figure(figsize=(7,3.6))
    names = sorted(importance,key=importance.get)
    plt.barh(names,[importance[k] for k in names],color="#257882")
    plt.xlabel("Decrease in average precision" if task=="sla" else "Increase in MAE (hours)")
    finish(task+"_importance","Validation permutation importance")
    pred = model.predict(X)
    if task=="sla":
        prob = model.predict_proba(X)[:,1]
        ConfusionMatrixDisplay.from_predictions(y,pred,display_labels=["False","True"],cmap="Blues",colorbar=False)
        finish("sla_matrix","Final recorded SLA flag")
        RocCurveDisplay.from_predictions(y,prob,plot_chance_level=True)
        finish("sla_roc","Recorded flag | ROC")
        PrecisionRecallDisplay.from_predictions(y,prob,plot_chance_level=True)
        finish("sla_pr","Recorded flag | precision and recall")
    else:
        plt.scatter(y,pred,s=8,alpha=.3)
        limit = max(y.max(),pred.max())
        plt.plot([0,limit],[0,limit],color="gray",ls="--")
        plt.xscale("symlog",linthresh=1)
        plt.yscale("symlog",linthresh=1)
        plt.xlabel("Observed hours (symmetric log)")
        plt.ylabel("Predicted hours (symmetric log)")
        finish("duration_predictions","Observed and estimated resolution duration")
        plt.scatter(pred,y-pred,s=8,alpha=.3)
        plt.axhline(0,color="gray",ls="--")
        plt.yscale("symlog",linthresh=1)
        plt.xlabel("Predicted hours")
        plt.ylabel("Observed minus predicted hours (symmetric log)")
        finish("duration_residuals","Resolution duration residuals")
