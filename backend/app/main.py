"""Creates the FastAPI application.

Run in development from the backend folder:
    uvicorn app.main:app --reload

Interactive API docs are then at http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.routes import analyses, health, reports, scenarios

app = FastAPI(
    title="gas-deliverability API",
    description="Rawlins\u2013Schellhardt back-pressure analysis of multi-rate gas well tests.",
    version="0.5.0",
)

register_error_handlers(app)
app.include_router(health.router)
app.include_router(analyses.router)
app.include_router(scenarios.router)
app.include_router(reports.router)
