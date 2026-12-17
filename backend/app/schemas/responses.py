"""Pydantic models describing what the API sends back.

Field names carry their units (gas_rate_mscf_d, flowing_bhp_psia) so a
value cannot be read in the wrong unit. Every fit statistic is on the
natural-log scale, and the field names say so (r_squared_log, rmse_log).
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.validation.issues import Issue

AnalysisStatus = Literal["completed", "completed_with_warnings", "fit_rejected"]


class WellSummary(BaseModel):
    well_name: str
    field_name: str | None
    reservoir_zone: str | None
    analysis_date: date


class AnalysisSummary(BaseModel):
    well: WellSummary
    reservoir_pressure_psia: float
    observations_supplied: int
    observations_used: int


class MethodDescription(BaseModel):
    equation: str
    regression: str
    statistics_scale: str


class Parameters(BaseModel):
    c: float
    c_units: str
    ln_c: float
    n: float
    n_standard_error: float
    n_confidence_95: tuple[float, float]


class FitStatistics(BaseModel):
    r_squared_log: float
    rmse_log: float
    points_used: int
    degrees_of_freedom: int


class AbsoluteOpenFlow(BaseModel):
    aof_mscf_d: float
    basis: str
    drawdown_coverage: float


class ObservationResult(BaseModel):
    row: int
    test_id: str
    use_in_fit: bool
    gas_rate_mscf_d: float
    flowing_bhp_psia: float
    delta_p_squared_psia2: float
    predicted_rate_mscf_d: float
    residual_log: float
    residual_mscf_d: float
    residual_percent: float


class CurvePointOut(BaseModel):
    flowing_bhp_psia: float
    gas_rate_mscf_d: float
    within_tested_range: bool


class Curve(BaseModel):
    tested_pwf_range_psia: tuple[float, float]
    points: list[CurvePointOut]


class AnalysisResponse(BaseModel):
    status: AnalysisStatus
    summary: AnalysisSummary
    method: MethodDescription
    parameters: Parameters
    fit_statistics: FitStatistics
    # Null when the fit is rejected (n <= 0).
    aof: AbsoluteOpenFlow | None
    observations: list[ObservationResult]
    curve: Curve | None
    issues: list[Issue]
    limitations: list[str]


class ScenarioResponse(BaseModel):
    flowing_bhp_psia: float
    delta_p_squared_psia2: float
    gas_rate_mscf_d: float
    within_tested_range: bool
    note: str


class ValidationFailure(BaseModel):
    """Body of every 422 response."""

    status: Literal["validation_failed"] = "validation_failed"
    issues: list[Issue]
