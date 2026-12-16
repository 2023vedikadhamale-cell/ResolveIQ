"""Transactional synthetic ticket workflow and assignment."""
from datetime import datetime, timezone
import json
from uuid import uuid4

from fastapi import HTTPException
from .database import database, one, page as paginate
from .schemas import TicketCreate, TicketPatch

NEXT = {"Open":{"Assigned"}, "Assigned":{"In Progress"}, "In Progress":{"Resolved"},
        "Resolved":{"Closed","In Progress"}, "Closed":set()}


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def ticket(db,key):
    return one(db,"SELECT * FROM tickets WHERE ticket_id=? AND archived=0",(key,))


def log(db,key,action,detail,at):
    db.execute("INSERT INTO activity(ticket_id,action,detail,at) VALUES (?,?,?,?)",
               (key,action,json.dumps(detail),at))


def require_person(db,table,key):
    if not db.execute(f"SELECT 1 FROM {table} WHERE id=?",(key,)).fetchone():
        raise HTTPException(422,"Unknown synthetic person identifier")


def create(path, body: TicketCreate):
    key,now = "LIVE-"+uuid4().hex,timestamp()
    with database(path,writable=True) as db:
        require_person(db,"employees",body.employee_id)
        db.execute("""INSERT INTO tickets(ticket_id,title,description,category,priority,status,
                   employee_id,created_at,updated_at) VALUES (?,?,?,?,?,'Open',?,?,?)""",
                   (key,body.title,body.description,body.category,body.priority,body.employee_id,now,now))
        log(db,key,"created",{"status":"Open"},now)
        return ticket(db,key)


def listing(path, page, page_size):
    with database(path) as db:
        return paginate(db,"tickets","archived=0",[],"created_at DESC,ticket_id",page,page_size)


def detail(path, ticket_id):
    with database(path) as db:
        result = ticket(db,ticket_id)
        result["activity"] = [dict(r) | {"detail":json.loads(r["detail"])} for r in db.execute(
            "SELECT action,detail,at FROM activity WHERE ticket_id=? ORDER BY id",(ticket_id,))]
        return result


def update(path, ticket_id, body: TicketPatch):
    changes = body.model_dump(exclude_unset=True)
    note = changes.pop("note",None)
    with database(path,writable=True) as db:
        old = ticket(db,ticket_id)
        status = changes.get("status",old["status"])
        if old["status"]=="Closed" or (status!=old["status"] and status not in NEXT[old["status"]]):
            raise HTTPException(409,"Invalid ticket transition or closed ticket")
        if status=="Open" and "engineer_id" in changes:
            raise HTTPException(409,"Assign an engineer with status Assigned")
        if "engineer_id" in changes:
            require_person(db,"engineers",changes["engineer_id"])
        elif status=="Assigned" and not old["engineer_id"]:
            row = db.execute("""SELECT e.id FROM engineers e LEFT JOIN tickets t ON t.engineer_id=e.id
                AND t.archived=0 AND t.status IN ('Assigned','In Progress')
                GROUP BY e.id ORDER BY COUNT(t.ticket_id),e.id LIMIT 1""").fetchone()
            if not row:
                raise HTTPException(409,"No demo engineer available")
            changes["engineer_id"] = row[0]
        if (status=="Resolved" or old["status"]=="Resolved" and status=="In Progress") and status!=old["status"] and not note:
            raise HTTPException(422,"Provide a resolution summary or reopen reason in note")
        now = timestamp()
        db.execute("UPDATE tickets SET "+",".join(f"{k}=?" for k in changes)+",updated_at=? WHERE ticket_id=?",
                   [*changes.values(),now,ticket_id])
        log(db,ticket_id,"updated",{"changes":changes,"note":note},now)
        return ticket(db,ticket_id)


def archive(path, ticket_id):
    with database(path,writable=True) as db:
        ticket(db,ticket_id)
        now = timestamp()
        db.execute("UPDATE tickets SET archived=1,updated_at=? WHERE ticket_id=?",(now,ticket_id))
        log(db,ticket_id,"archived",{},now)
