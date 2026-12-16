"""Dashboard composition from validated Phase 3/4 reports and current live ticket counts."""
from typing import Literal
from fastapi import APIRouter, Request

from ..database import database, one
from ..services import insights, models, report

router = APIRouter(prefix="/api/v1",tags=["Analytics"])


def snapshot(request):
    return report(request.app.state.settings.analytics/"dashboard.json")


def eda(request):
    return report(request.app.state.settings.analytics/"eda_results.json")


@router.get("/analytics/overview")
def overview(request: Request):
    with database(request.app.state.settings.history) as db:
        return {"source":"uci_498",**one(db,"SELECT * FROM historical_kpis")}


@router.get("/analytics/trends")
def trends(request: Request,interval:Literal["daily","monthly"]="monthly"):
    return {"source":"uci_498","interval":interval,"items":snapshot(request)["historical"][interval+"_intake"]}


@router.get("/analytics/priorities")
def priorities(request: Request):
    return {"source":"uci_498","items":snapshot(request)["historical"]["priority_distribution"]}


@router.get("/analytics/categories")
def categories(request: Request):
    return {"source":"uci_498","items":snapshot(request)["historical"]["category_distribution"]}


@router.get("/analytics/support-groups")
def groups(request: Request):
    return {"source":"uci_498","items":snapshot(request)["historical"]["support_group_workload"]}


@router.get("/analytics/resolution")
def resolution(request: Request):
    return {"source":"uci_498","unit":"hours","summary":eda(request)["numeric_summary"]["final_resolution_hours"]}


@router.get("/analytics/sla")
def sla(request: Request):
    historic = snapshot(request)["historical"]
    return {"source":"uci_498","meaning":"Final recorded flag; contractual compliance unverified",
            "recorded_true_rate":historic["summary"]["recorded_true_rate"],"items":historic["recorded_sla_distribution"]}


@router.get("/analytics/insights")
def observations(request: Request):
    return {"items":insights(request.app.state.settings)}


@router.get("/analytics/statistics")
def statistics(request: Request):
    return {"source":"uci_498","tests":eda(request)["tests"]}


@router.get("/dashboard")
def dashboard(request: Request):
    data = snapshot(request)
    with database(request.app.state.settings.demo) as db:
        counts = [dict(row) for row in db.execute(
            "SELECT status,COUNT(*) AS tickets FROM tickets WHERE archived=0 GROUP BY status ORDER BY status")]
    return {"historical":{**data["historical"],"resolution":resolution(request)["summary"]},
            "insights":insights(request.app.state.settings),"models":models(request.app.state.settings),
            "synthetic":{"snapshot":data["demo"],"live":{"source":"synthetic_live","by_status":counts,
                         "active_records":sum(r["tickets"] for r in counts)}}}
