from typing import Annotated, Literal
from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

Page = Annotated[int, Query(ge=1,le=1000000)]
Size = Annotated[int, Query(ge=1,le=100)]
Title = Annotated[str, Field(min_length=1,max_length=200)]
Description = Annotated[str, Field(min_length=1,max_length=10000)]
Label = Annotated[str, Field(min_length=1,max_length=100)]
Priority = Literal["Low","Medium","High","Critical"]
Status = Literal["Open","Assigned","In Progress","Resolved","Closed"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class TicketCreate(Input):
    title: Title
    description: Description
    employee_id: Label
    category: Label = "General"
    priority: Priority = "Medium"


class TicketPatch(Input):
    title: Title | None = None
    description: Description | None = None
    priority: Priority | None = None
    category: Label | None = None
    status: Status | None = None
    engineer_id: Label | None = None
    note: Description | None = None

    @model_validator(mode="after")
    def check_changes(self):
        if not self.model_fields_set - {"note"} or any(getattr(self,k) is None for k in self.model_fields_set):
            raise ValueError("Supply at least one non-null ticket change")
        return self


class TextInput(Input):
    text: Description


class Intake(Input):
    initial_opening_hour: int | None = Field(None,ge=0,le=23)
    initial_day_of_week: int | None = Field(None,ge=0,le=6)
    initial_month: int | None = Field(None,ge=1,le=12)
    initial_priority: Literal["1 - Critical","2 - High","3 - Moderate","4 - Low"] | None = None
    initial_impact: Literal["1 - High","2 - Medium","3 - Low"] | None = None
    initial_urgency: Literal["1 - High","2 - Medium","3 - Low"] | None = None

    @model_validator(mode="after")
    def has_input(self):
        if not self.model_dump(exclude_none=True):
            raise ValueError("Provide at least one observed intake field")
        return self


class Prediction(BaseModel):
    model_version: str
    limitations: str


class CategoryPrediction(Prediction):
    predicted_category: str


class SLAPrediction(Prediction):
    predicted_recorded_sla_indicator: bool


class DurationPrediction(Prediction):
    predicted_resolution_hours: float

class Ticket(TicketCreate):
    ticket_id: str
    engineer_id: str | None
    status: Status
    created_at: str
    updated_at: str
    archived: int
    source: Literal["synthetic_live"]


class Activity(BaseModel):
    action: str
    detail: dict
    at: str


class TicketDetail(Ticket):
    activity: list[Activity]


class TicketPage(BaseModel):
    page: int
    page_size: int
    total: int
    items: list[Ticket]
