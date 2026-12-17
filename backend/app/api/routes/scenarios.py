"""POST /api/scenarios: predicted rate at one selected flowing pressure.

Takes the same inputs as an analysis plus the pressure, and re-runs the
analysis on the server. The client never sends C and n back, so a stale
or edited coefficient cannot produce a wrong answer.
"""

from fastapi import APIRouter

from app.schemas.requests import ScenarioRequest
from app.schemas.responses import ScenarioResponse, ValidationFailure
from app.services.analysis import run_scenario

router = APIRouter(tags=["analysis"])


@router.post(
    "/api/scenarios",
    response_model=ScenarioResponse,
    responses={422: {"model": ValidationFailure, "description": "The inputs or the pressure are invalid."}},
)
def create_scenario(request: ScenarioRequest) -> ScenarioResponse:
    return run_scenario(request)
