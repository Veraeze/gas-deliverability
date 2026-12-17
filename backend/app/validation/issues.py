"""The single format used for every error and warning in the application.

Errors stop the analysis. Warnings let it run but need engineering
attention. Each issue says which test (and which field) it is about, so
the interface can show it next to the right row.
"""

from enum import StrEnum

from pydantic import BaseModel


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


class IssueCode(StrEnum):
    # Request structure (reported by Pydantic, translated in app/api/errors.py)
    MALFORMED_REQUEST = "MALFORMED_REQUEST"
    INVALID_INPUT = "INVALID_INPUT"

    # Well and reservoir information
    WELL_NAME_MISSING = "WELL_NAME_MISSING"
    ANALYSIS_DATE_MISSING = "ANALYSIS_DATE_MISSING"
    RESERVOIR_PRESSURE_MISSING = "RESERVOIR_PRESSURE_MISSING"
    RESERVOIR_PRESSURE_NOT_POSITIVE = "RESERVOIR_PRESSURE_NOT_POSITIVE"
    HIGH_RESERVOIR_PRESSURE = "HIGH_RESERVOIR_PRESSURE"

    # Individual observations
    TEST_ID_MISSING = "TEST_ID_MISSING"
    DUPLICATE_TEST_ID = "DUPLICATE_TEST_ID"
    RATE_MISSING = "RATE_MISSING"
    RATE_NOT_POSITIVE = "RATE_NOT_POSITIVE"
    PWF_MISSING = "PWF_MISSING"
    PWF_NOT_POSITIVE = "PWF_NOT_POSITIVE"
    PWF_NOT_BELOW_PR = "PWF_NOT_BELOW_PR"
    DELTA_P2_NOT_POSITIVE = "DELTA_P2_NOT_POSITIVE"
    SMALL_DRAWDOWN = "SMALL_DRAWDOWN"
    DUPLICATE_OBSERVATION = "DUPLICATE_OBSERVATION"
    SAME_PWF_DIFFERENT_RATE = "SAME_PWF_DIFFERENT_RATE"
    RATE_NOT_INCREASING = "RATE_NOT_INCREASING"

    # The test series as a whole
    TOO_MANY_OBSERVATIONS = "TOO_MANY_OBSERVATIONS"
    INSUFFICIENT_POINTS = "INSUFFICIENT_POINTS"
    THREE_POINTS_ONLY = "THREE_POINTS_ONLY"
    NO_DRAWDOWN_VARIATION = "NO_DRAWDOWN_VARIATION"
    NARROW_DRAWDOWN_RANGE = "NARROW_DRAWDOWN_RANGE"

    # The fitted model
    N_NOT_POSITIVE = "N_NOT_POSITIVE"
    N_OUTSIDE_EXPECTED_RANGE = "N_OUTSIDE_EXPECTED_RANGE"
    N_CONFIDENCE_WIDE = "N_CONFIDENCE_WIDE"
    LOW_R_SQUARED = "LOW_R_SQUARED"
    LARGE_RESIDUAL = "LARGE_RESIDUAL"
    LOW_DRAWDOWN_COVERAGE = "LOW_DRAWDOWN_COVERAGE"
    FIT_OUT_OF_NUMERIC_RANGE = "FIT_OUT_OF_NUMERIC_RANGE"

    # The pressure calculator
    SCENARIO_PWF_MISSING = "SCENARIO_PWF_MISSING"
    SCENARIO_PWF_OUT_OF_RANGE = "SCENARIO_PWF_OUT_OF_RANGE"


class Issue(BaseModel):
    severity: Severity
    code: IssueCode
    message: str
    test_id: str | None = None
    # 1-based position of the observation in the submitted list. Useful
    # when the test ID itself is missing.
    row: int | None = None
    field: str | None = None


def error(code: IssueCode, message: str, **where) -> Issue:
    return Issue(severity=Severity.ERROR, code=code, message=message, **where)


def warning(code: IssueCode, message: str, **where) -> Issue:
    return Issue(severity=Severity.WARNING, code=code, message=message, **where)


def has_errors(issues: list[Issue]) -> bool:
    return any(issue.severity == Severity.ERROR for issue in issues)
