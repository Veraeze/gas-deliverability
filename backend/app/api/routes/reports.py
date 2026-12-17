"""POST /api/reports: the analysis as a downloadable PDF.

Re-runs the analysis from the submitted inputs (like the scenario
endpoint), so the report can only ever contain numbers the server
calculated itself.
"""

from fastapi import APIRouter
from fastapi.responses import Response

from app.reporting.pdf_report import build_report, report_filename
from app.schemas.requests import AnalysisRequest
from app.schemas.responses import ValidationFailure
from app.services.analysis import run_analysis

router = APIRouter(tags=["report"])


@router.post(
    "/api/reports",
    response_class=Response,
    responses={
        200: {"content": {"application/pdf": {}}, "description": "The PDF report."},
        422: {"model": ValidationFailure, "description": "The inputs cannot be analysed."},
    },
)
def create_report(request: AnalysisRequest) -> Response:
    result = run_analysis(request)
    return Response(
        content=build_report(result),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{report_filename(result)}"'},
    )
