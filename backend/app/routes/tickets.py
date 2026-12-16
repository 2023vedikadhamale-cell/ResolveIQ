from fastapi import APIRouter, Request, Response
from .. import ticket_service
from ..schemas import Page, Size, Ticket, TicketCreate, TicketDetail, TicketPage, TicketPatch

router = APIRouter(prefix="/api/v1/tickets", tags=["Live synthetic tickets"])


@router.post("",status_code=201,response_model=Ticket)
def create(body: TicketCreate, request: Request):
    return ticket_service.create(request.app.state.settings.demo,body)


@router.get("",response_model=TicketPage)
def listing(request: Request,page: Page=1,page_size: Size=25):
    return ticket_service.listing(request.app.state.settings.demo,page,page_size)


@router.get("/{ticket_id}",response_model=TicketDetail)
def detail(ticket_id: str,request: Request):
    return ticket_service.detail(request.app.state.settings.demo,ticket_id)


@router.patch("/{ticket_id}",response_model=Ticket)
def update(ticket_id: str,body: TicketPatch,request: Request):
    return ticket_service.update(request.app.state.settings.demo,ticket_id,body)


@router.delete("/{ticket_id}",status_code=204)
def archive(ticket_id: str,request: Request):
    ticket_service.archive(request.app.state.settings.demo,ticket_id)
    return Response(status_code=204)
