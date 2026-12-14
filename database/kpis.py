"""Read-only KPI functions and runner for named business queries."""
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from build_database import DB, HERE

BI = HERE.parent / "business-intelligence"


def read_database():
    return sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)


def rows(conn, sql):
    cursor = conn.execute(sql)
    fields = [c[0] for c in cursor.description]
    return [dict(zip(fields, row)) for row in cursor]


def run_queries(conn):
    parts = re.split(r"^-- name: (\w+)\s*$", (HERE / "analytics.sql").read_text(encoding="utf-8-sig"),
                     flags=re.MULTILINE)
    return {name: rows(conn, sql) for name, sql in zip(parts[1::2], parts[2::2])}


def historical_kpis(conn):
    return rows(conn, "SELECT * FROM historical_kpis")[0]


def dashboard(conn, results):
    dimensions = ("monthly_intake", "daily_intake", "priority_distribution",
                  "category_distribution", "support_group_workload", "recorded_sla_distribution")
    return {"historical": {"source": "uci_498", "cohort": "all historical incidents",
                           "summary": historical_kpis(conn), **{k: results[k] for k in dimensions}},
            "text_tickets": {"source": "zenodo_7648117", "classes": results["ticket_class_mix"]},
            "demo": {"source": "synthetic_demo", "labor": results["synthetic_labor"],
                     "requester_feedback": results["synthetic_requester_feedback"]}}


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    with closing(read_database()) as conn:
        results = run_queries(conn)
        payload = dashboard(conn, results)
    save_json(BI / "sql_results.json", results)
    save_json(BI / "dashboard.json", payload)
    print(f"{len(results)} queries executed")
    print(payload["historical"]["summary"], payload["demo"])
