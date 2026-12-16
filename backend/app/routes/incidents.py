from datetime import date
from typing import Annotated, Literal
from fastapi import APIRouter, HTTPException, Query, Request

from ..database import database, one, page as paginate
from ..schemas import Page, Size

router = APIRouter(prefix="/api/v1/incidents",tags=["Historical UCI incidents"])


@router.get("")
def incidents(request: Request, page: Page=1, page_size: Size=25,
              search: Annotated[str | None,Query(max_length=100)]=None, priority: str | None=None,
              category: str | None=None, date_from: date | None=None, date_to: date | None=None,
              sort: Literal["opened_at","number","initial_priority","final_resolution_hours"]="opened_at",
              direction: Literal["asc","desc"]="desc"):
    if date_from and date_to and date_from>date_to:
        raise HTTPException(422,"date_from must precede or equal date_to")
    clauses,params = ["1=1"],[]
    for expression,value in [("instr(lower(number),lower(?))>0",search),("opening_priority=?",priority),
                             ("opening_category=?",category),("opened_at>=?",date_from),
                             ("substr(opened_at,1,10)<=?",date_to)]:
        if value is not None:
            clauses.append(expression)
            params.append(str(value))
    with database(request.app.state.settings.history) as db:
        return paginate(db,"incident_analysis"," AND ".join(clauses),params,f"{sort} {direction},number",page,page_size)


@router.get("/{incident_id}")
def detail(incident_id: str,request: Request):
    with database(request.app.state.settings.history) as db:
        return one(db,"SELECT * FROM incident_analysis WHERE number=?",(incident_id,))


@router.get("/{incident_id}/events")
def events(incident_id: str,request: Request,page: Page=1,page_size: Size=25):
    with database(request.app.state.settings.history) as db:
        one(db,"SELECT number FROM incidents WHERE number=?",(incident_id,))
        return paginate(db,"incident_events","number=?",[incident_id],
                        "sys_updated_at,sys_mod_count,source_row",page,page_size)
