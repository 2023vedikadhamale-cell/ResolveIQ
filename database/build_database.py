"""Rebuild a validated SQLite snapshot and publish it only after successful checks."""
import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
DB = HERE / "resolveiq.db"
FILES = {"incidents": "processed/incidents_clean", "incident_events": "processed/incident_events_clean",
         "support_tickets": "processed/support_tickets_clean"}
FILES.update({f"demo_{name}": f"synthetic/{name}" for name in
              ("departments", "employees", "engineers", "sla_policies", "tickets", "costs", "feedback")})
FLAGS = set("""order_uncertain initial_snapshot_available final_recorded_sla_indicator active knowledge
               made_sla u_priority_confirmation exact_text_overlap normalized_text_overlap evaluation_eligible""".split())


def load_table(conn, table, path):
    columns = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader) != columns:
            raise ValueError(f"Unexpected CSV schema in {path}")
        flag_indices = [i for i, col in enumerate(columns) if col in FLAGS]
        count = 0

        def records():
            nonlocal count
            for row in reader:
                for index in flag_indices:
                    if row[index]:
                        row[index] = {"True": 1, "False": 0}[row[index]]
                count += 1
                yield tuple(None if value == "" else value for value in row)

        placeholders = ",".join("?" for _ in columns)
        conn.executemany(f"INSERT INTO {table} VALUES ({placeholders})", records())
        if conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] != count:
            raise ValueError(f"Row count mismatch in {table}")
        return count


def build(data=DATA, target=DB):
    with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
        stage = Path(temp.name)
    try:
        with closing(sqlite3.connect(stage)) as conn, conn:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.executescript((HERE / "schema.sql").read_text(encoding="utf-8-sig"))
            counts = {table: load_table(conn, table, data / (stem + ".csv"))
                      for table, stem in FILES.items()}
            conn.executescript((HERE / "views.sql").read_text(encoding="utf-8-sig"))
            if conn.execute("PRAGMA foreign_key_check").fetchone() or conn.execute(
                    "PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Database integrity validation failed")
        stage.replace(target)
        return counts
    finally:
        stage.unlink(missing_ok=True)


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))

