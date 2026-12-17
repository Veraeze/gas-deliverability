"""Judge a fitted back-pressure model against the data that produced it.

Two jobs:
1. Per-point comparison: predicted rate and residuals for every test,
   including tests the user excluded from the fit (so they can see how
   far off an excluded point is).
2. Fit checks: warnings when the result should be interpreted with
   caution, and an error when the fit has no physical meaning (n <= 0).

Residuals come in two scales and are labelled as such:
- residual_log = ln(q measured) - ln(q predicted): what the fit minimised.
- residual_mscf_d and residual_percent: the same miss in rate terms,
  for engineering judgement. They play no part in R-squared or RMSE.
"""

import math
from dataclasses import dataclass

from app import config
from app.engineering.regression import BackPressureFit
from app.format import fmt
from app.validation.issues import Issue, IssueCode, error, warning


@dataclass(frozen=True)
class TestPoint:
    row: int
    test_id: str
    gas_rate_mscf_d: float
    flowing_bhp_psia: float
    use_in_fit: bool


@dataclass(frozen=True)
class PointEvaluation:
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


def evaluate_points(fit: BackPressureFit, reservoir_pressure_psia: float, points: list[TestPoint]) -> list[PointEvaluation]:
    evaluations = []
    for point in points:
        delta_p2 = reservoir_pressure_psia**2 - point.flowing_bhp_psia**2
        predicted = fit.c * delta_p2**fit.n
        residual = point.gas_rate_mscf_d - predicted
        evaluations.append(
            PointEvaluation(
                row=point.row,
                test_id=point.test_id,
                use_in_fit=point.use_in_fit,
                gas_rate_mscf_d=point.gas_rate_mscf_d,
                flowing_bhp_psia=point.flowing_bhp_psia,
                delta_p_squared_psia2=delta_p2,
                predicted_rate_mscf_d=predicted,
                residual_log=math.log(point.gas_rate_mscf_d) - math.log(predicted),
                residual_mscf_d=residual,
                residual_percent=residual / predicted * 100,
            )
        )
    return evaluations


def drawdown_coverage(reservoir_pressure_psia: float, evaluations: list[PointEvaluation]) -> float:
    """Largest dp2 used in the fit divided by Pr^2.

    1.0 would mean the test reached Pwf = 0. A low value means AOF is
    read off the line far beyond the tested data.
    """
    largest = max(e.delta_p_squared_psia2 for e in evaluations if e.use_in_fit)
    return largest / reservoir_pressure_psia**2


def check_fit(fit: BackPressureFit, reservoir_pressure_psia: float, evaluations: list[PointEvaluation]) -> list[Issue]:
    """Warnings (and the one possible error) about the fitted model."""
    if fit.n <= 0:
        return [
            error(
                IssueCode.N_NOT_POSITIVE,
                f"The fitted exponent n is {fmt(fit.n, 3)}, meaning the gas rate falls as drawdown "
                "increases. That has no physical meaning, so no AOF or deliverability curve is "
                "calculated. Check the test data for errors or flow periods that had not stabilised.",
                field="n",
            )
        ]

    issues: list[Issue] = []

    if not config.N_MIN_EXPECTED <= fit.n <= config.N_MAX_EXPECTED:
        if fit.n > config.N_MAX_EXPECTED:
            causes = (
                "An n above 1.0 often points to flow periods too short to stabilise, wellbore "
                "cleanup during the test, or liquid unloading."
            )
        else:
            causes = (
                "An n below 0.5 often points to liquid loading, a skin that changed during the "
                "test, or a data error."
            )
        issues.append(
            warning(
                IssueCode.N_OUTSIDE_EXPECTED_RANGE,
                f"The fitted exponent n is {fmt(fit.n, 3)}, outside the theoretical range of "
                f"{fmt(config.N_MIN_EXPECTED, 1)} (turbulent) to {fmt(config.N_MAX_EXPECTED, 1)} "
                f"(laminar). {causes} Interpret the results with caution.",
                field="n",
            )
        )

    low, high = fit.n_confidence_95
    half_width = (high - low) / 2
    if half_width > config.N_CONFIDENCE_HALF_WIDTH_WARNING:
        issues.append(
            warning(
                IssueCode.N_CONFIDENCE_WIDE,
                f"The 95% confidence interval of n runs from {fmt(low, 3)} to {fmt(high, 3)} "
                f"(\u00b1{fmt(half_width, 3)}). The data does not pin n down well, and AOF is "
                "sensitive to n. More test points or a wider spread of drawdowns would help.",
                field="n",
            )
        )

    if fit.r_squared_log < config.MIN_R_SQUARED_LOG:
        issues.append(
            warning(
                IssueCode.LOW_R_SQUARED,
                f"R\u00b2 on the log scale (ln q against ln \u0394p\u00b2) is {fmt(fit.r_squared_log, 4)}, "
                f"below {fmt(config.MIN_R_SQUARED_LOG, 2)}. The test points do not follow a single "
                "back-pressure line closely.",
                field="r_squared_log",
            )
        )

    for e in evaluations:
        if e.use_in_fit and abs(e.residual_percent) > config.MAX_POINT_DEVIATION_PERCENT:
            issues.append(
                warning(
                    IssueCode.LARGE_RESIDUAL,
                    f"Test {e.test_id}: the measured rate ({fmt(e.gas_rate_mscf_d, 1)} Mscf/d) is "
                    f"{fmt(abs(e.residual_percent), 1)}% {'above' if e.residual_percent > 0 else 'below'} "
                    f"the fitted rate ({fmt(e.predicted_rate_mscf_d, 1)} Mscf/d). Check this point.",
                    test_id=e.test_id,
                    row=e.row,
                    field="gas_rate_mscf_d",
                )
            )

    coverage = drawdown_coverage(reservoir_pressure_psia, evaluations)
    if coverage < config.MIN_DRAWDOWN_COVERAGE:
        issues.append(
            warning(
                IssueCode.LOW_DRAWDOWN_COVERAGE,
                f"The largest tested drawdown covers only {fmt(coverage * 100, 0)}% of Pr\u00b2. "
                "The AOF is extrapolated far beyond the test data and is highly uncertain.",
                field="aof",
            )
        )

    return issues
