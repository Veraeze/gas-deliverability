"""Engineering validation of an analysis request.

Runs after Pydantic has confirmed every number is a real, finite number
(or null). Checks the engineering rules and collects every problem in one
pass, so the user can fix everything at once.

Rules:
- Errors stop the analysis.
- Warnings allow it but need engineering attention.
- No value is ever changed, and no observation is ever dropped silently.
  The only points left out of the fit are those the user unticked.
"""

from collections import defaultdict
from dataclasses import dataclass, field

from app import config
from app.engineering.evaluation import TestPoint
from app.format import fmt
from app.schemas.requests import AnalysisRequest, Observation
from app.validation.issues import Issue, IssueCode, error, has_errors, warning


@dataclass
class ValidationResult:
    issues: list[Issue] = field(default_factory=list)
    # Observations with no errors, in the order submitted.
    valid_points: list[TestPoint] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return has_errors(self.issues)

    @property
    def fit_points(self) -> list[TestPoint]:
        return [p for p in self.valid_points if p.use_in_fit]


def validate_analysis_request(request: AnalysisRequest) -> ValidationResult:
    result = ValidationResult()
    issues = result.issues

    _check_well(request, issues)
    pr = _check_reservoir_pressure(request.reservoir_pressure_psia, issues)

    if len(request.observations) > config.MAX_OBSERVATIONS:
        issues.append(
            error(
                IssueCode.TOO_MANY_OBSERVATIONS,
                f"{len(request.observations)} observations were submitted. The maximum is "
                f"{config.MAX_OBSERVATIONS}.",
            )
        )
        return result

    duplicate_ids = _duplicate_test_ids(request.observations)
    for row, obs in enumerate(request.observations, start=1):
        point = _check_observation(row, obs, pr, duplicate_ids, issues)
        if point is not None:
            result.valid_points.append(point)

    _check_series(result, pr, issues)
    return result


def _check_well(request: AnalysisRequest, issues: list[Issue]) -> None:
    if not (request.well.well_name or "").strip():
        issues.append(error(IssueCode.WELL_NAME_MISSING, "Enter a well name or identifier.", field="well_name"))
    if request.well.analysis_date is None:
        issues.append(error(IssueCode.ANALYSIS_DATE_MISSING, "Enter the analysis date.", field="analysis_date"))


def _check_reservoir_pressure(pr: float | None, issues: list[Issue]) -> float | None:
    """Return Pr if it is usable for the per-test checks, otherwise None."""
    where = {"field": "reservoir_pressure_psia"}
    if pr is None:
        issues.append(error(IssueCode.RESERVOIR_PRESSURE_MISSING, "Enter the average reservoir pressure in psia.", **where))
        return None
    if pr <= 0:
        issues.append(
            error(
                IssueCode.RESERVOIR_PRESSURE_NOT_POSITIVE,
                f"Average reservoir pressure must be greater than 0 psia (entered {fmt(pr)}).",
                **where,
            )
        )
        return None
    if pr > config.PRESSURE_SQUARED_ADVISORY_PSIA:
        issues.append(
            warning(
                IssueCode.HIGH_RESERVOIR_PRESSURE,
                f"Average reservoir pressure is {fmt(pr)} psia. The pressure-squared method assumes "
                "gas viscosity times Z-factor is roughly constant, which becomes less reliable above "
                f"about {fmt(config.PRESSURE_SQUARED_ADVISORY_PSIA)} psia. Pseudopressure analysis "
                "is the more rigorous approach at these pressures.",
                **where,
            )
        )
    return pr


def _normalised_id(test_id: str | None) -> str:
    return (test_id or "").strip().casefold()


def _duplicate_test_ids(observations: list[Observation]) -> set[str]:
    counts: dict[str, int] = defaultdict(int)
    for obs in observations:
        key = _normalised_id(obs.test_id)
        if key:
            counts[key] += 1
    return {key for key, count in counts.items() if count > 1}


def _check_observation(
    row: int,
    obs: Observation,
    pr: float | None,
    duplicate_ids: set[str],
    issues: list[Issue],
) -> TestPoint | None:
    """Check one observation. Returns it as a TestPoint if it has no errors."""
    test_id = (obs.test_id or "").strip()
    label = f"Test {test_id}" if test_id else f"Row {row}"
    where = {"test_id": test_id or None, "row": row}
    found_error = False

    def add_error(code: IssueCode, message: str, field_name: str) -> None:
        nonlocal found_error
        found_error = True
        issues.append(error(code, f"{label}: {message}", field=field_name, **where))

    if not test_id:
        add_error(IssueCode.TEST_ID_MISSING, "enter a test identifier or sequence number.", "test_id")
    elif _normalised_id(test_id) in duplicate_ids:
        add_error(
            IssueCode.DUPLICATE_TEST_ID,
            "another test has the same identifier. Each test needs its own identifier.",
            "test_id",
        )

    rate = obs.gas_rate_mscf_d
    if rate is None:
        add_error(IssueCode.RATE_MISSING, "enter the gas production rate in Mscf/d.", "gas_rate_mscf_d")
    elif rate <= 0:
        add_error(
            IssueCode.RATE_NOT_POSITIVE,
            f"gas rate must be greater than 0 Mscf/d (entered {fmt(rate)}).",
            "gas_rate_mscf_d",
        )

    pwf = obs.flowing_bhp_psia
    if pwf is None:
        add_error(IssueCode.PWF_MISSING, "enter the flowing bottom-hole pressure in psia.", "flowing_bhp_psia")
    elif pwf <= 0:
        add_error(
            IssueCode.PWF_NOT_POSITIVE,
            f"flowing bottom-hole pressure must be greater than 0 psia (entered {fmt(pwf)}).",
            "flowing_bhp_psia",
        )
    elif pr is not None:
        if pwf >= pr:
            add_error(
                IssueCode.PWF_NOT_BELOW_PR,
                f"flowing bottom-hole pressure ({fmt(pwf)} psia) must be lower than the reservoir "
                f"pressure ({fmt(pr)} psia).",
                "flowing_bhp_psia",
            )
        elif pr**2 - pwf**2 <= 0:
            # Cannot happen for ordinary values once Pwf < Pr, but the rule
            # is part of the method, so it is checked explicitly.
            add_error(
                IssueCode.DELTA_P2_NOT_POSITIVE,
                "the pressure-squared drawdown (Pr\u00b2 \u2212 Pwf\u00b2) is not positive.",
                "flowing_bhp_psia",
            )

    if found_error or pr is None:
        return None

    if pr - pwf < config.MIN_DRAWDOWN_FRACTION * pr:
        issues.append(
            warning(
                IssueCode.SMALL_DRAWDOWN,
                f"{label}: the drawdown is only {fmt(pr - pwf)} psia, under "
                f"{fmt(config.MIN_DRAWDOWN_FRACTION * 100, 0)}% of reservoir pressure. Small gauge "
                "errors have a large effect on \u0394p\u00b2 at this drawdown.",
                field="flowing_bhp_psia",
                **where,
            )
        )

    return TestPoint(row=row, test_id=test_id, gas_rate_mscf_d=rate, flowing_bhp_psia=pwf, use_in_fit=obs.use_in_fit)


def _check_series(result: ValidationResult, pr: float | None, issues: list[Issue]) -> None:
    """Checks on the test series as a whole."""
    _check_duplicates(result.valid_points, issues)

    fit_points = result.fit_points
    if len(fit_points) < config.MIN_FIT_POINTS:
        issues.append(
            error(
                IssueCode.INSUFFICIENT_POINTS,
                f"At least {config.MIN_FIT_POINTS} valid test points marked \u201cUse in fit\u201d are "
                f"needed for the regression. {len(fit_points)} available.",
            )
        )
        return

    if len(fit_points) == config.MIN_FIT_POINTS:
        issues.append(
            warning(
                IssueCode.THREE_POINTS_ONLY,
                f"Only {config.MIN_FIT_POINTS} test points are in the fit. With so few observations "
                "the confidence in C and n is limited. A conventional multi-point test uses four or more.",
            )
        )

    _check_rate_trend(fit_points, issues)

    delta_p2 = [pr**2 - p.flowing_bhp_psia**2 for p in fit_points]
    smallest, largest = min(delta_p2), max(delta_p2)
    if largest == smallest:
        issues.append(
            error(
                IssueCode.NO_DRAWDOWN_VARIATION,
                "Every test in the fit has the same flowing pressure, so the slope n cannot be "
                "determined. The tests must be run at different drawdowns.",
            )
        )
    elif largest < config.MIN_DELTA_P2_SPREAD_RATIO * smallest:
        issues.append(
            warning(
                IssueCode.NARROW_DRAWDOWN_RANGE,
                f"The largest pressure-squared drawdown is only {fmt(largest / smallest)} times the "
                "smallest. Such a narrow spread makes the fitted slope n sensitive to small errors.",
            )
        )


def _check_duplicates(points: list[TestPoint], issues: list[Issue]) -> None:
    for i, a in enumerate(points):
        for b in points[i + 1 :]:
            if a.flowing_bhp_psia != b.flowing_bhp_psia:
                continue
            if a.gas_rate_mscf_d == b.gas_rate_mscf_d:
                code = IssueCode.DUPLICATE_OBSERVATION
                message = (
                    f"Tests {a.test_id} and {b.test_id} have identical rate and pressure "
                    f"({fmt(a.gas_rate_mscf_d)} Mscf/d at {fmt(a.flowing_bhp_psia)} psia). "
                    "Check whether one is a repeated entry; if both are kept, that point counts twice in the fit."
                )
            else:
                code = IssueCode.SAME_PWF_DIFFERENT_RATE
                message = (
                    f"Tests {a.test_id} and {b.test_id} have the same flowing pressure "
                    f"({fmt(a.flowing_bhp_psia)} psia) but different rates "
                    f"({fmt(a.gas_rate_mscf_d)} and {fmt(b.gas_rate_mscf_d)} Mscf/d). Check both entries."
                )
            for point in (a, b):
                issues.append(warning(code, message, test_id=point.test_id, row=point.row))


def _check_rate_trend(fit_points: list[TestPoint], issues: list[Issue]) -> None:
    """In a stabilised test, a lower flowing pressure must give a higher rate."""
    ordered = sorted(fit_points, key=lambda p: p.flowing_bhp_psia, reverse=True)
    for higher_p, lower_p in zip(ordered, ordered[1:]):
        if lower_p.flowing_bhp_psia == higher_p.flowing_bhp_psia:
            continue
        if lower_p.gas_rate_mscf_d <= higher_p.gas_rate_mscf_d:
            message = (
                f"Test {lower_p.test_id} flowed at a lower pressure ({fmt(lower_p.flowing_bhp_psia)} psia) "
                f"than test {higher_p.test_id} ({fmt(higher_p.flowing_bhp_psia)} psia) but did not give a "
                f"higher rate ({fmt(lower_p.gas_rate_mscf_d)} vs {fmt(higher_p.gas_rate_mscf_d)} Mscf/d). "
                "This suggests flow that had not stabilised or a measurement error."
            )
            for point in (higher_p, lower_p):
                issues.append(warning(IssueCode.RATE_NOT_INCREASING, message, test_id=point.test_id, row=point.row))
