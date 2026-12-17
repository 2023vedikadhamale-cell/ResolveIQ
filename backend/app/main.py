"""Run from the repository root with python -m uvicorn backend.app.main:app."""
import logging
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from .config import Settings
from .database import database, initialize
from .routes import analytics, assistant, incidents, models, tickets
from .services import TASKS, insights, model_status, report

logger = logging.getLogger("uvicorn.error")


def readiness(settings):
    databases = {}
    for name,path,queries in [
        ("historical",settings.history,["SELECT * FROM incident_analysis LIMIT 1","SELECT * FROM incident_events LIMIT 1",
          "SELECT * FROM support_tickets LIMIT 1","SELECT * FROM historical_kpis"]),
        ("demo",settings.demo,["SELECT * FROM tickets LIMIT 1","SELECT * FROM activity LIMIT 1",
          "SELECT * FROM employees LIMIT 1","SELECT * FROM engineers LIMIT 1"])]:
        try:
            with database(path,writable=name=="demo") as db:
                for sql in queries:
                    db.execute(sql).fetchone()
            databases[name] = True
        except (sqlite3.Error,OSError):
            databases[name] = False
    reports = {}
    for path in [settings.reports/"metrics.json",settings.reports/"examples.json",
                 settings.analytics/"dashboard.json",settings.analytics/"eda_results.json"]:
        try:
            data = report(path)
            reports[path.stem] = True
            if path.stem=="metrics":
                metrics = data
        except HTTPException:
            reports[path.stem] = False
    try:
        insights(settings)
        reports["insights"] = True
    except HTTPException:
        reports["insights"] = False
    states = {k:model_status(k,metrics) if reports["metrics"] else {"available":False,"version":None}
              for k in TASKS}
    healthy = all(databases.values()) and all(reports.values()) and all(v["available"] for v in states.values())
    return {"application":"ResolveIQ","status":"healthy" if healthy else "degraded",
            "databases":databases,"reports":reports,"models":states}


def create_app(settings=None):
    settings = settings or Settings()
    @asynccontextmanager
    async def lifespan(app):
        try:
            initialize(settings)
        except (OSError, ValueError, sqlite3.Error):
            logger.exception("Live demo database initialization failed")
        logger.info("ResolveIQ startup status: %s",readiness(settings)["status"])
        yield

    app = FastAPI(title="ResolveIQ local MVP",version="1.0",lifespan=lifespan)
    app.state.settings = settings
    app.add_middleware(CORSMiddleware,allow_origins=list(settings.origins),
                       allow_methods=["GET","POST","PATCH","DELETE"],allow_headers=["Content-Type"])

    @app.exception_handler(sqlite3.Error)
    async def database_error(request,exc):
        logger.warning("Database error on %s (%s)",request.url.path,type(exc).__name__)
        return JSONResponse(status_code=503,content={"detail":"Database temporarily unavailable"})

    @app.get("/", include_in_schema=False)
    def index():
        return RedirectResponse("/docs")

    @app.get("/health",tags=["System"])
    def health(response: Response):
        info = readiness(settings)
        if info["status"]!="healthy":
            response.status_code = 503
        return info

    @app.get("/api/v1/system/info",tags=["System"])
    def info():
        return {**readiness(settings),"api_version":app.version,"sqlite_version":sqlite3.sqlite_version,
                "authentication":"none; local demonstration"}

    for router in (assistant.router,analytics.router,incidents.router,tickets.router,models.router):
        app.include_router(router)
    return app


app = create_app()
