"""Deterministic fictional records with keys local to the demo."""
import numpy as np
import pandas as pd


def demo_tables(seed=42):
    rng = np.random.default_rng(seed)
    def ids(entity, count):
        return [f"DEMO-{entity}-{i:03}" for i in range(1, count + 1)]

    departments = pd.DataFrame({"department_id": ids("DEP", 3),
                                "name": ["Operations", "Finance", "Engineering"]})
    tables = {"departments": departments}
    for name, code, count in [("employees", "EMP", 12), ("engineers", "ENG", 6)]:
        keys = ids(code, count)
        tables[name] = pd.DataFrame({name[:-1] + "_id": keys,
                                     "display_name": [f"Demo {name[:-1]} {i}" for i in range(1, count + 1)],
                                     "department_id": rng.choice(departments.department_id, count)})
    tables["sla_policies"] = pd.DataFrame({"policy_id": ids("POL", 3),
        "priority": ["High", "Medium", "Low"], "elapsed_target_hours": [4, 24, 72]})
    n = 12
    tables["tickets"] = pd.DataFrame({"ticket_id": ids("TKT", n),
        "employee_id": tables["employees"].employee_id,
        "engineer_id": rng.choice(tables["engineers"].engineer_id, n),
        "policy_id": rng.choice(tables["sla_policies"].policy_id, n),
        "state": "Closed"})
    hours = rng.integers(1, 17, n) / 4
    tables["costs"] = pd.DataFrame({"ticket_id": tables["tickets"].ticket_id,
        "work_hours": hours, "hourly_rate": 500, "labor_cost": hours * 500, "currency": "INR"})
    tables["feedback"] = pd.DataFrame({"ticket_id": tables["tickets"].ticket_id.iloc[:8],
                                       "rating": rng.integers(1, 6, 8)})
    return {f"synthetic/{name}": frame.assign(source="synthetic_demo")
            for name, frame in tables.items()}
