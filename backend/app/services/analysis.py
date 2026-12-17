"""Runs one complete analysis: validate, fit, evaluate, derive.

This is the only place that knows the order of the steps. The analysis,
scenario and (later) report endpoints all call it, so the sequence is
written once and every output comes from the same numbers.

It does not import FastAPI: it takes a request model and returns a
response model, or raises AnalysisInputError with the issues found.
"""

from app.engineering import backpressure, limitations
from app.engineering.evaluation import check_fit, drawdown_coverage, evaluate_points
from app.engineering.regression import fit_back_pressure
from app.format import fmt
from app.schemas.requests import AnalysisRequest, ScenarioRequest
from app.schemas.responses import (
    AbsoluteOpenFlow,
    AnalysisResponse,
    AnalysisSummary,
    Curve,
    CurvePointOut,
    FitStatistics,
    MethodDescription,
    ObservationResult,
    Parameters,
    ScenarioResponse,
    WellSummary,
)
from app.validation.issues import Issue, IssueCode, Severity, error, has_errors
from app.validation.observations import validate_analysis_request


class AnalysisInputError(Exception):
    """The inputs cannot be analysed. Carries every issue found, warnings included."""

    def __init__(self, issues: list[Issue]):
        super().__init__(f"{len(issues)} input issue(s)")
        self.issues = issues


def run_analysis(request: AnalysisRequest) -> AnalysisResponse:
    validation = validate_analysis_request(request)
    if validation.has_errors:
        raise AnalysisInputError(validation.issues)

    pr = request.reservoir_pressure_psia
    fit_points = validation.fit_points
    fit = fit_back_pressure(
        [pr**2 - p.flowing_bhp_psia**2 for p in fit_points],
        [p.gas_rate_mscf_d for p in fit_points],
    )

    fit_pwf = [p.flowing_bhp_psia for p in fit_points]
    tested_range = (min(fit_pwf), max(fit_pwf))

    try:
        # Every observation is evaluated, including those excluded from the fit.
        evaluations = evaluate_points(fit, pr, validation.valid_points)
        fit_issues = check_fit(fit, pr, evaluations)
        issues = validation.issues + fit_issues

        if has_errors(fit_issues):
            status = "fit_rejected"
            aof = None
            curve = None
        else:
            status = "completed_with_warnings" if issues else "completed"
            aof = AbsoluteOpenFlow(
                aof_mscf_d=backpressure.absolute_open_flow(fit.c, fit.n, pr),
                basis="Theoretical extrapolation to Pwf = 0 psia. Not an achievable operating rate.",
                drawdown_coverage=drawdown_coverage(pr, evaluations),
            )
            curve = Curve(
                tested_pwf_range_psia=tested_range,
                points=[
                    CurvePointOut(
                        flowing_bhp_psia=pt.flowing_bhp_psia,
                        gas_rate_mscf_d=pt.gas_rate_mscf_d,
                        within_tested_range=pt.within_tested_range,
                    )
                    for pt in backpressure.deliverability_curve(fit.c, fit.n, pr, tested_range)
                ],
            )
    except ArithmeticError:
        # The regression ran, but its C and n give rates too large or too
        # small to represent. Only nonsensical data gets here.
        raise AnalysisInputError(
            validation.issues
            + [
                error(
                    IssueCode.FIT_OUT_OF_NUMERIC_RANGE,
                    f"Fitted n = {fit.n:.3g} gives rates outside the computable range. Check the test data.",
                )
            ]
        ) from None

    well = request.well
    return AnalysisResponse(
        status=status,
        summary=AnalysisSummary(
            well=WellSummary(
                well_name=well.well_name.strip(),
                field_name=_blank_to_none(well.field_name),
                reservoir_zone=_blank_to_none(well.reservoir_zone),
                analysis_date=well.analysis_date,
            ),
            reservoir_pressure_psia=pr,
            observations_supplied=len(request.observations),
            observations_used=fit.points_used,
        ),
        method=MethodDescription(
            equation=limitations.METHOD_EQUATION,
            regression=limitations.METHOD_REGRESSION,
            statistics_scale=limitations.STATISTICS_SCALE,
        ),
        parameters=Parameters(
            c=fit.c,
            c_units=f"Mscf/d / (psia\u00b2)^{fit.n:.4f}",
            ln_c=fit.ln_c,
            n=fit.n,
            n_standard_error=fit.n_standard_error,
            n_confidence_95=fit.n_confidence_95,
        ),
        fit_statistics=FitStatistics(
            r_squared_log=fit.r_squared_log,
            rmse_log=fit.rmse_log,
            points_used=fit.points_used,
            degrees_of_freedom=fit.degrees_of_freedom,
        ),
        aof=aof,
        observations=[ObservationResult(**vars(e)) for e in evaluations],
        curve=curve,
        issues=issues,
        limitations=limitations.LIMITATIONS,
    )


def run_scenario(request: ScenarioRequest) -> ScenarioResponse:
    """Predicted rate at one chosen flowing pressure, from a fresh analysis."""
    analysis = run_analysis(request.analysis)
    if analysis.status == "fit_rejected":
        raise AnalysisInputError([i for i in analysis.issues if i.severity == Severity.ERROR])

    pr = analysis.summary.reservoir_pressure_psia
    pwf = request.flowing_bhp_psia
    where = {"field": "flowing_bhp_psia"}
    if pwf is None:
        raise AnalysisInputError(
            [error(IssueCode.SCENARIO_PWF_MISSING, "Enter a flowing bottom-hole pressure in psia.", **where)]
        )
    if not 0 <= pwf <= pr:
        raise AnalysisInputError(
            [
                error(
                    IssueCode.SCENARIO_PWF_OUT_OF_RANGE,
                    f"The selected flowing pressure ({fmt(pwf)} psia) must be between 0 and the "
                    f"reservoir pressure ({fmt(pr)} psia).",
                    **where,
                )
            ]
        )

    params = analysis.parameters
    rate = backpressure.rate_at_pressure(params.c, params.n, pr, pwf)
    low, high = analysis.curve.tested_pwf_range_psia
    within = low <= pwf <= high

    if within:
        note = f"{fmt(pwf)} psia lies inside the tested range ({fmt(low)} to {fmt(high)} psia)."
    elif pwf < low:
        note = (
            f"{fmt(pwf)} psia is below the lowest tested flowing pressure ({fmt(low)} psia). "
            "This rate is extrapolated beyond the test data."
        )
    else:
        note = (
            f"{fmt(pwf)} psia is above the highest tested flowing pressure ({fmt(high)} psia). "
            "This rate is extrapolated beyond the test data."
        )
    if pwf == 0:
        note += " At 0 psia the rate equals the theoretical AOF."

    return ScenarioResponse(
        flowing_bhp_psia=pwf,
        delta_p_squared_psia2=pr**2 - pwf**2,
        gas_rate_mscf_d=rate,
        within_tested_range=within,
        note=note,
    )


def _blank_to_none(text: str | None) -> str | None:
    text = (text or "").strip()
    return text or None


