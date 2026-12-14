"""Reproduce incident-level EDA, complete-case statistical tests, and dashboard figures."""
import sys
from contextlib import closing
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "database"))
from kpis import BI, read_database, save_json

NUMERIC = ["final_resolution_hours", "final_closure_hours", "final_reassignment_count", "final_reopen_count"]
LABELS = ["Resolution hours", "Closure hours", "Reassignments", "Reopens"]


def statistical_tests(df):
    contingency = pd.crosstab(df.initial_priority, df.final_recorded_sla_indicator)
    chi = stats.chi2_contingency(contingency)
    n = int(contingency.to_numpy().sum())
    pairs = df[["final_reassignment_count", "final_resolution_hours"]].dropna()
    rho = stats.spearmanr(pairs.iloc[:, 0], pairs.iloc[:, 1])
    groups = df.dropna(subset=["initial_priority", "final_resolution_hours"]).groupby("initial_priority")
    samples = [g.final_resolution_hours for _, g in groups]
    kw = stats.kruskal(*samples)
    total = sum(map(len, samples))
    return {
        "priority_and_recorded_flag": {"n": n, "chi_square": float(chi.statistic), "df": int(chi.dof),
            "p": float(chi.pvalue), "cramers_v": float(np.sqrt(chi.statistic / (n * (min(contingency.shape)-1)))),
            "minimum_expected_count": float(chi.expected_freq.min())},
        "reassignments_and_duration": {"n": len(pairs), "spearman_rho": float(rho.statistic),
            "p": float(rho.pvalue) if rho.pvalue else None,
            "p_upper_bound": 1e-300 if rho.pvalue == 0 else None, "p_underflow": bool(rho.pvalue == 0)},
        "priority_and_duration": {"n": total, "kruskal_h": float(kw.statistic), "df": len(samples)-1,
            "p": float(kw.pvalue), "epsilon_squared": float((kw.statistic-len(samples)+1)/(total-len(samples))),
            "group_sizes": {k: len(g) for k, g in groups}}
    }


def summaries(df, tickets):
    durations = df.final_resolution_hours.dropna()
    q1, q3 = durations.quantile([.25, .75])
    fence = q3 + 1.5*(q3-q1)
    return {
        "numeric_summary": df[NUMERIC].describe(percentiles=[.25,.5,.75,.9,.95,.99]).to_dict(),
        "missing_by_incident_column": df.isna().sum().to_dict(),
        "unknown_opening_dimensions": {c: int(df[c].eq("Unknown").sum()) for c in
                                       ["opening_category","opening_group","opening_priority"]},
        "opening_priority_counts": df.opening_priority.value_counts().to_dict(),
        "resolution_upper_iqr_fence_hours": float(fence),
        "resolutions_above_fence": int(durations.gt(fence).sum()),
        "spearman_correlations": df[NUMERIC].corr(method="spearman").to_dict(),
        "ticket_class_counts_by_split": pd.crosstab(tickets.category_truth,tickets.split).to_dict(),
        "tests": statistical_tests(df),
    }


def charts(df, tickets, monthly):
    folder = BI / "dashboards"
    folder.mkdir(exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    def save(name, title, xlabel, ylabel, source="UCI 498"):
        ax = plt.gca()
        ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
        fig = ax.figure
        fig.text(.99,.005,source,ha="right",fontsize=8,color="#555555")
        fig.tight_layout(rect=(0,.03,1,1))
        fig.savefig(folder / (name + ".png"), dpi=140)
        plt.close(fig)

    plt.figure(figsize=(9,4.5))
    plt.plot(monthly.month,monthly.incidents,marker="o",color="#136a74")
    plt.xticks(rotation=35,ha="right")
    save("monthly_intake","Incidents opened per calendar month","Opening month","Incidents")

    def bars(series, name, title, source="UCI 498", xlabel="Incidents"):
        plt.figure(figsize=(8,4.5))
        series.sort_values().plot.barh(color="#247984")
        save(name,title,xlabel,"",source)

    bars(df.opening_priority.value_counts(),"priority","Initial priority at intake")
    bars(df.loc[df.opening_category.ne("Unknown"),"opening_category"].value_counts().head(10),
         "category","Ten most frequent known opening categories")
    bars(df.loc[df.opening_group.ne("Unknown"),"opening_group"].value_counts().head(10),
         "support_groups","Ten busiest known groups at opening")
    bars(df.final_recorded_sla_indicator.map({1:"True",0:"False"}).fillna("Unknown").value_counts(),
         "recorded_sla","Final recorded SLA indicator")
    bars(tickets.category_truth.value_counts(),"ticket_classes","Published ticket categories across both splits",
         "Zenodo 7648117","Labelled tickets")

    plt.figure(figsize=(8,4.5))
    hours = df.final_resolution_hours.dropna()
    plt.hist(hours,bins=np.expm1(np.linspace(0,np.log1p(hours.max()),36)),color="#276f86")
    plt.xscale("symlog",linthresh=1)
    save("resolution_histogram","Resolution duration across measured incidents","Elapsed hours (symmetric log scale)","Incidents")

    plt.figure(figsize=(9,5))
    sns.boxplot(data=df,x="opening_priority",y="final_resolution_hours",order=sorted(df.opening_priority.unique()),
                color="#8bc5c0",fliersize=2)
    plt.yscale("symlog",linthresh=1)
    plt.ylim(bottom=0)
    save("resolution_by_priority","Resolution duration by opening priority","Opening priority","Elapsed hours (symmetric log scale)")

    plt.figure(figsize=(7.5,5))
    corr = df[NUMERIC].set_axis(LABELS,axis=1).corr(method="spearman")
    sns.heatmap(corr,annot=True,fmt=".2f",vmin=-1,vmax=1,cmap="vlag",center=0)
    plt.xticks(rotation=20,ha="right")
    plt.yticks(rotation=0)
    save("correlations","Spearman rank correlations","","")

    plt.figure(figsize=(8,4.5))
    observed = df.dropna(subset=["final_reassignment_count","final_resolution_hours"])
    agg = observed.groupby("final_reassignment_count").final_resolution_hours.agg(["median","size"])
    plt.scatter(agg.index,agg["median"],s=15+12*np.log1p(agg["size"]),color="#126c77",alpha=.8)
    save("reassignments_resolution","Median resolution time by handoff count",
         "Recorded reassignments (larger dots indicate more cases)","Median elapsed hours")


def run():
    with closing(read_database()) as conn:
        df = pd.read_sql_query("SELECT * FROM incident_analysis",conn)
        tickets = pd.read_sql_query("SELECT category_truth, split FROM support_tickets",conn)
        monthly = pd.read_sql_query("SELECT * FROM monthly_volume ORDER BY month",conn)
    report = summaries(df,tickets)
    save_json(BI / "eda_results.json",report)
    charts(df,tickets,monthly)
    return report


if __name__ == "__main__":
    print(run()["tests"])
