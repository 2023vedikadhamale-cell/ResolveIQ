import csv
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "data-science")]
from build_database import DATA, FILES, build
from kpis import BI, dashboard, historical_kpis, read_database, run_queries
from eda import statistical_tests


@pytest.fixture(scope="module")
def conn():
    with closing(read_database()) as db:
        yield db


def test_all_tables_and_relations(conn):
    for table, stem in FILES.items():
        with (DATA / (stem + ".csv")).open(encoding="utf8", newline="") as f:
            expected = sum(1 for _ in csv.reader(f)) - 1
        assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == expected
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    assert conn.execute("PRAGMA integrity_check").fetchone() == ("ok",)


def test_rebuild_and_failure_preserve_previous_snapshot(tmp_path):
    target = tmp_path / "test.db"
    first = build(DATA, target)
    assert build(DATA, target) == first
    with pytest.raises(FileNotFoundError):
        build(tmp_path, target)
    with closing(sqlite3.connect(target)) as db:
        assert db.execute("SELECT COUNT(*) FROM incident_events").fetchone()[0] == first["incident_events"]
        db.execute("PRAGMA foreign_keys=ON")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO demo_feedback VALUES ('orphan',4,'synthetic_demo')")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("UPDATE demo_costs SET source='uci_498'")


def test_full_release_kpis_and_dimensions(conn):
    incidents = pd.read_csv(DATA / "processed/incidents_clean.csv")
    k = historical_kpis(conn)
    assert k["total_incidents"] == incidents.number.nunique() == len(incidents)
    assert k["measured_resolutions"] == incidents.final_resolution_hours.count()
    assert k["median_resolution_hours"] == pytest.approx(incidents.final_resolution_hours.median())
    assert k["average_resolution_hours"] == pytest.approx(incidents.final_resolution_hours.mean())
    assert k["recorded_true_rate"] == pytest.approx(incidents.final_recorded_sla_indicator.mean())
    assert k["ever_reopened_rate"] == pytest.approx((incidents.final_reopen_count > 0).mean())
    assert k["average_reassignments"] == pytest.approx(incidents.final_reassignment_count.mean())
    results = run_queries(conn)
    assert len(results) == 24 and all(results.values())
    assert dashboard(conn, results) == json.loads((BI / "dashboard.json").read_text())
    for name in ["monthly_intake", "daily_intake", "priority_distribution",
                 "category_distribution", "support_group_workload", "recorded_sla_distribution"]:
        assert sum(row["incidents"] for row in results[name]) == len(incidents)
    daily = pd.DataFrame(results["rolling_weekly_intake"])
    assert pd.to_datetime(daily.day).diff().dropna().eq(pd.Timedelta(days=1)).all()
    pd.testing.assert_series_equal(daily.seven_day_mean, daily.incidents.rolling(7).mean(), check_names=False)


def test_reopened_carryover_counted_once(conn):
    row = conn.execute("""SELECT number, opened_at, final_closed_at FROM incidents
        WHERE final_reopen_count > 0 AND substr(opened_at,1,7) < substr(final_closed_at,1,7)
        ORDER BY number LIMIT 1""").fetchone()
    assert row is not None
    assert conn.execute("SELECT COUNT(*) FROM incident_analysis WHERE number=?", row[:1]).fetchone() == (1,)
    assert conn.execute("SELECT COUNT(*) FROM incident_events WHERE number=?", row[:1]).fetchone()[0] > 1


def test_stats_coverage_and_saved_results(conn):
    frame = pd.read_sql_query("SELECT * FROM incidents", conn)
    result = statistical_tests(frame)
    assert result == json.loads((BI / "eda_results.json").read_text())["tests"]
    assert result["priority_and_recorded_flag"]["n"] == len(frame.dropna(subset=["initial_priority","final_recorded_sla_indicator"]))
    assert result["priority_and_duration"]["n"] == len(frame.dropna(subset=["initial_priority","final_resolution_hours"]))
    assert result["reassignments_and_duration"]["n"] == len(frame.dropna(subset=["final_reassignment_count","final_resolution_hours"]))
