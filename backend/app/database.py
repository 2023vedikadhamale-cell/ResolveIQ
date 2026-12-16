"""SQLite connections scoped to a request or transaction."""
import csv
import sqlite3
from contextlib import contextmanager, closing
from fastapi import HTTPException

from .config import ROOT


@contextmanager
def database(path, *, writable=False, create=False):
    mode = "rwc" if create else "rw" if writable else "ro"
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=" + mode, uri=True, timeout=5)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE" if writable else "BEGIN")
        with db:
            yield db


def initialize(settings):
    settings.demo.parent.mkdir(exist_ok=True, parents=True)
    with database(settings.demo, writable=True, create=True) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if tables:
            if not {"tickets","activity","employees","engineers"} <= tables:
                raise ValueError("Unexpected demo database schema")
            return
        for table,key in [("employees","employee_id"),("engineers","engineer_id")]:
            db.execute(f"CREATE TABLE {table} (id TEXT PRIMARY KEY, name TEXT NOT NULL)")
            with (ROOT / f"data/synthetic/{table}.csv").open(encoding="utf-8-sig",newline="") as f:
                for row in csv.DictReader(f):
                    if row["source"] != "synthetic_demo":
                        raise ValueError("Expected synthetic directory data")
                    db.execute(f"INSERT INTO {table} VALUES (?,?)",(row[key],row["display_name"]))
        db.execute("""CREATE TABLE tickets (
            ticket_id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL,
            priority TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('Open','Assigned','In Progress','Resolved','Closed')),
            employee_id TEXT NOT NULL REFERENCES employees(id), engineer_id TEXT REFERENCES engineers(id),
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0,
            source TEXT NOT NULL DEFAULT 'synthetic_live' CHECK(source='synthetic_live'))""")
        db.execute("""CREATE TABLE activity (id INTEGER PRIMARY KEY, ticket_id TEXT NOT NULL REFERENCES tickets,
                   action TEXT NOT NULL, detail TEXT NOT NULL, at TEXT NOT NULL)""")
        db.execute("CREATE INDEX activity_by_ticket ON activity(ticket_id,id)")
        db.execute("CREATE INDEX active_tickets ON tickets(archived,created_at)")


def one(db, sql, params=()):
    row = db.execute(sql,params).fetchone()
    if row is None:
        raise HTTPException(404,"Record not found")
    return dict(row)


def page(db, table, condition, params, order, number, size):
    # Callers supply fixed table/column expressions; every user value is bound.
    base = f" FROM {table} WHERE {condition}"
    total = db.execute("SELECT COUNT(*)"+base,params).fetchone()[0]
    items = db.execute("SELECT *"+base+" ORDER BY "+order+" LIMIT ? OFFSET ?",[*params,size,(number-1)*size])
    return {"items":[dict(r) for r in items],"page":number,"page_size":size,"total":total}
