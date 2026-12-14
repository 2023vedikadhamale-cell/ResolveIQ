"""Regression checks for transformation rules and reconciliation of local outputs."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_data import DATA, FLAGS, INCIDENT_CSV, INTAKE_FEATURES, clean_events, join_tickets, summarize
from synthetic_demo import demo_tables


def test_invalid_values_and_no_future_backfill():
    base = dict(number="A", opened_at="01/02/2016 01:00", closed_at="02/02/2016 01:00",
                resolved_at="31/01/2016 01:00", sys_created_at="impossible",
                sys_updated_at="01/02/2016 02:00", sys_mod_count="0", reopen_count="-1",
                reassignment_count="1.5", priority="?", impact="1 - HIGH", urgency="unknown",
                incident_state="-100", contact_type=" phone ", notify="Send Email",
                **dict.fromkeys(FLAGS, "invalid"))
    later = dict(base, sys_mod_count="1", sys_updated_at="02/02/2016 01:00",
                 priority="2 - High", made_sla="false", reassignment_count="2")
    events, invalid = clean_events(pd.DataFrame([later, base], dtype="string"))
    for col in ["sys_created_at", "reopen_count", "incident_state", "urgency"]:
        assert invalid[col] == 2
    assert invalid["made_sla"] == invalid["reassignment_count"] == 1
    row = summarize(events)[0].iloc[0]
    assert pd.isna(row.initial_priority) and row.initial_impact == "1 - High"
    assert row.final_reassignment_count == 2 and not row.final_recorded_sla_indicator
    assert row.initial_month == 2 and row.final_closure_hours == 24
    assert pd.isna(row.final_resolution_hours)
    assert events.contact_type.eq("Phone").all()
    assert set(INTAKE_FEATURES) == {c for c in row.index if c.startswith("initial_")} - {"initial_snapshot_available"}


def test_join_uses_ids_and_rejects_bad_pairs(tmp_path):
    for split in ["train", "test"]:
        (tmp_path / f"X_{split}.csv").write_text(f"id,text\n{split}1,ONE\n{split}2,two\n")
        (tmp_path / f"y_{split}.csv").write_text(f"id,category_truth\n{split}2,B\n{split}1,A\n")
    result = join_tickets(tmp_path)
    assert result.loc[result.text.eq("ONE"), "category_truth"].eq("A").all()
    for bad, error in [("train2,B\ntrain2,A", "duplicate"), ("train2,B\nother,A", "Unmatched")]:
        (tmp_path / "y_train.csv").write_text("id,category_truth\n" + bad)
        with pytest.raises(ValueError, match=error):
            join_tickets(tmp_path)


def test_demo_keys_costs_feedback_and_repeatability():
    data = {Path(k).name: v for k, v in demo_tables().items()}
    for k, v in demo_tables().items():
        pd.testing.assert_frame_equal(v, data[Path(k).name])
        assert v.source.eq("synthetic_demo").all() and v.iloc[:, 0].is_unique
    for child, parent, key in [
        ("employees", "departments", "department_id"), ("engineers", "departments", "department_id"),
        ("tickets", "employees", "employee_id"), ("tickets", "engineers", "engineer_id"),
        ("tickets", "sla_policies", "policy_id"), ("costs", "tickets", "ticket_id"),
        ("feedback", "tickets", "ticket_id")]:
        assert data[child][key].isin(data[parent][key]).all()
    costs = data["costs"]
    assert costs.labor_cost.eq(costs.work_hours * costs.hourly_rate).all()
    assert data["feedback"].rating.between(1, 5).all()


@pytest.mark.skipif(not (DATA / "raw/incidents" / INCIDENT_CSV).exists(), reason="requires local release")
def test_published_outputs_against_source():
    events = pd.read_csv(DATA / "processed/incident_events_clean.csv", low_memory=False)
    raw = pd.read_csv(DATA / "raw/incidents" / INCIDENT_CSV, low_memory=False)
    incident = pd.read_csv(DATA / "processed/incidents_clean.csv").set_index("number")
    assert events.shape == (141712, 38) and incident.index.is_unique and len(incident) == 24918
    assert events.source.eq("uci_498").all() and incident.source.eq("uci_498").all()
    restored = events.sort_values("source_row")
    np.testing.assert_array_equal(restored.source_row, np.arange(1, len(raw) + 1))
    np.testing.assert_array_equal(restored.number, raw.number)
    raw["update"] = pd.to_datetime(raw.sys_updated_at, format="%d/%m/%Y %H:%M")
    raw = raw.sort_values(["number", "update", "sys_mod_count"])
    first = raw.drop_duplicates("number").set_index("number").loc[incident.index]
    last = raw.drop_duplicates("number", keep="last").set_index("number").loc[incident.index]
    for col in ["urgency", "priority", "impact"]:
        pd.testing.assert_series_equal(incident["initial_" + col], first[col].where(first.sys_mod_count.eq(0) & ~incident.order_uncertain),
                                       check_names=False)
    for col, source in [("final_reopen_count", "reopen_count"), ("final_reassignment_count", "reassignment_count"),
                        ("final_recorded_sla_indicator", "made_sla")]:
        np.testing.assert_array_equal(incident[col], last[source])
    opened = pd.to_datetime(first.opened_at, format="%d/%m/%Y %H:%M")
    for col, end in [("resolution", "resolved_at"), ("closure", "closed_at")]:
        final = pd.to_datetime(last[end].replace("?", pd.NA), format="%d/%m/%Y %H:%M")
        np.testing.assert_allclose(incident["final_" + col + "_hours"], (final - opened).dt.total_seconds()/3600,
                                   equal_nan=True)
    tickets = pd.read_csv(DATA / "processed/support_tickets_clean.csv", dtype={"id": str})
    assert tickets.category_truth.nunique() == 7 and tickets.source.eq("zenodo_7648117").all()
    for split, count in [("train", 1572), ("test", 657)]:
        saved = tickets[tickets.split.eq(split)].set_index("id")
        assert len(saved) == count and saved.index.is_unique
        for prefix, col in [("X", "text"), ("y", "category_truth")]:
            source = pd.read_csv(DATA / f"raw/support_tickets/{prefix}_{split}.csv", dtype=str).set_index("id")
            pd.testing.assert_series_equal(saved[col].sort_index(), source[col].sort_index())
    assert tickets.loc[tickets.exact_text_overlap, "text"].nunique() == 33
    eligible = tickets[tickets.evaluation_eligible]
    assert len(eligible) == 530 and eligible.split.eq("test").all()
    def keys(texts):
        return {" ".join(t.split()) for t in texts.str.normalize("NFKC").str.casefold()}
    assert keys(eligible.text).isdisjoint(keys(tickets.loc[tickets.split.eq("train"), "text"]))
    for path, frame in demo_tables().items():
        pd.testing.assert_frame_equal(pd.read_csv(DATA / (path + ".csv")), frame, check_dtype=False)
