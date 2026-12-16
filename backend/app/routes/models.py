from fastapi import APIRouter, Request
from ..schemas import CategoryPrediction, DurationPrediction, Intake, SLAPrediction, TextInput
from .. import services

router = APIRouter(prefix="/api/v1",tags=["Models"])


@router.get("/models")
def catalog(request: Request):
    return services.models(request.app.state.settings)


@router.get("/models/metrics")
def metrics(request: Request):
    return services.report(request.app.state.settings.reports/"metrics.json")


@router.get("/models/examples")
def examples(request: Request):
    return services.report(request.app.state.settings.reports/"examples.json")


@router.post("/predict/category",response_model=CategoryPrediction)
def category(body: TextInput,request: Request):
    return services.predict(request.app.state.settings,"ticket",body.text)


@router.post("/predict/sla",response_model=SLAPrediction)
def sla(body: Intake,request: Request):
    return services.predict(request.app.state.settings,"sla",body.model_dump(exclude_none=True))


@router.post("/predict/resolution",response_model=DurationPrediction)
def resolution(body: Intake,request: Request):
    return services.predict(request.app.state.settings,"duration",body.model_dump(exclude_none=True))
