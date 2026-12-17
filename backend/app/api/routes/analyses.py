"""POST /api/analyses: fit the back-pressure equation to submitted test data.

The route only passes the request to the service. All engineering lives
in app/services, app/validation and app/engineering.
"""

from fastapi import APIRouter

from app.schemas.requests import AnalysisRequest
from app.schemas.responses import AnalysisResponse, ValidationFailure
from app.services.analysis import run_analysis

router = APIRouter(tags=["analysis"])


@router.post(
    "/api/analyses",
    response_model=AnalysisResponse,
    responses={422: {"model": ValidationFailure, "description": "The inputs cannot be analysed."}},
)
def create_analysis(request: AnalysisRequest) -> AnalysisResponse:
    return run_analysis(request)
