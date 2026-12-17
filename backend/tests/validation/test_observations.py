import pytest

from app.validation.issues import IssueCode, Severity
from app.validation.observations import validate_analysis_request
from tests.fixtures import synthetic as s


def codes(result, severity=None):
    return [i.code for i in result.issues if severity is None or i.severity == severity]


def only(result, code):
    found = [i for i in result.issues if i.code == code]
    assert found, f"{code} not raised; got {codes(result)}"
    return found


def test_dataset_b_is_valid_with_no_issues(make_request):
    result = validate_analysis_request(make_request())
    assert result.issues == []
    assert len(result.fit_points) == 4


def test_valid_points_keep_entered_values(make_request):
    result = validate_analysis_request(make_request())
    assert [p.gas_rate_mscf_d for p in result.valid_points] == s.B_RATES
    assert [p.flowing_bhp_psia for p in result.valid_points] == s.PWF


def test_three_points_accepted_with_warning(make_request):
    result = validate_analysis_request(make_request(rates=s.B_RATES[:3], pwf=s.PWF[:3]))
    assert not result.has_errors
    assert only(result, IssueCode.THREE_POINTS_ONLY)[0].severity == Severity.WARNING


def test_missing_well_name_and_date(make_request):
    request = make_request()
    request.well.well_name = "   "
    request.well.analysis_date = None
    result = validate_analysis_request(request)
    assert codes(result, Severity.ERROR) == [IssueCode.WELL_NAME_MISSING, IssueCode.ANALYSIS_DATE_MISSING]


@pytest.mark.parametrize("pr, code", [(None, IssueCode.RESERVOIR_PRESSURE_MISSING), (0, IssueCode.RESERVOIR_PRESSURE_NOT_POSITIVE), (-100, IssueCode.RESERVOIR_PRESSURE_NOT_POSITIVE)])
def test_bad_reservoir_pressure(make_request, pr, code):
    result = validate_analysis_request(make_request(pr=pr))
    assert only(result, code)[0].field == "reservoir_pressure_psia"
    assert result.has_errors


@pytest.mark.parametrize("rate, code", [(None, IssueCode.RATE_MISSING), (0, IssueCode.RATE_NOT_POSITIVE), (-50, IssueCode.RATE_NOT_POSITIVE)])
def test_bad_rate_names_the_test(make_request, rate, code):
    result = validate_analysis_request(make_request(rates=[s.B_RATES[0], rate, *s.B_RATES[2:]]))
    issue = only(result, code)[0]
    assert (issue.test_id, issue.row, issue.field) == ("2", 2, "gas_rate_mscf_d")
    assert issue.message.startswith("Test 2:")


@pytest.mark.parametrize("pwf, code", [(None, IssueCode.PWF_MISSING), (0, IssueCode.PWF_NOT_POSITIVE), (-14.7, IssueCode.PWF_NOT_POSITIVE)])
def test_bad_flowing_pressure(make_request, pwf, code):
    result = validate_analysis_request(make_request(pwf=[pwf, *s.PWF[1:]]))
    assert only(result, code)[0].test_id == "1"


@pytest.mark.parametrize("pwf", [2000.0, 2050.0])
def test_pwf_at_or_above_pr_is_an_error(make_request, pwf):
    result = validate_analysis_request(make_request(pwf=[*s.PWF[:2], pwf, s.PWF[3]]))
    issue = only(result, IssueCode.PWF_NOT_BELOW_PR)[0]
    assert issue.severity == Severity.ERROR
    assert issue.test_id == "3"
    assert "must be lower than the reservoir pressure (2,000 psia)" in issue.message


def test_invalid_points_are_reported_not_dropped(make_request):
    rates = [*s.B_RATES, -5.0]
    pwf = [*s.PWF, 1000.0]
    result = validate_analysis_request(make_request(rates=rates, pwf=pwf))
    assert result.has_errors
    assert only(result, IssueCode.RATE_NOT_POSITIVE)[0].test_id == "5"
    assert len(result.valid_points) == 4


def test_missing_test_id_uses_row_number(make_request):
    request = make_request()
    request.observations[2].test_id = ""
    issue = only(validate_analysis_request(request), IssueCode.TEST_ID_MISSING)[0]
    assert issue.row == 3
    assert issue.message.startswith("Row 3:")


def test_duplicate_test_ids_flag_both(make_request):
    request = make_request()
    request.observations[3].test_id = " 1 "
    issues = only(validate_analysis_request(request), IssueCode.DUPLICATE_TEST_ID)
    assert [i.row for i in issues] == [1, 4]


def test_fewer_than_three_fit_points_is_an_error(make_request):
    request = make_request()
    request.observations[0].use_in_fit = False
    request.observations[1].use_in_fit = False
    result = validate_analysis_request(request)
    assert "2 available" in only(result, IssueCode.INSUFFICIENT_POINTS)[0].message
    assert len(result.valid_points) == 4


def test_excluded_point_reduces_fit_points_but_stays_valid(make_request):
    request = make_request()
    request.observations[0].use_in_fit = False
    result = validate_analysis_request(request)
    assert len(result.valid_points) == 4
    assert [p.test_id for p in result.fit_points] == ["2", "3", "4"]


def test_too_many_observations(make_request):
    n = 51
    result = validate_analysis_request(make_request(rates=[100.0 + i for i in range(n)], pwf=[1900.0 - i for i in range(n)]))
    assert codes(result) == [IssueCode.TOO_MANY_OBSERVATIONS]


def test_identical_observations_are_warned(make_request):
    rates = [*s.B_RATES, s.B_RATES[1]]
    pwf = [*s.PWF, s.PWF[1]]
    issues = only(validate_analysis_request(make_request(rates=rates, pwf=pwf)), IssueCode.DUPLICATE_OBSERVATION)
    assert {i.test_id for i in issues} == {"2", "5"}
    assert all(i.severity == Severity.WARNING for i in issues)


def test_same_pressure_different_rate_is_warned(make_request):
    rates = [*s.B_RATES, 4300.0]
    pwf = [*s.PWF, s.PWF[1]]
    result = validate_analysis_request(make_request(rates=rates, pwf=pwf))
    assert {i.test_id for i in only(result, IssueCode.SAME_PWF_DIFFERENT_RATE)} == {"2", "5"}


def test_rate_not_rising_as_pressure_falls(make_request):
    rates = [2608.9, 4096.7, 4000.0, 6625.2]
    issues = only(validate_analysis_request(make_request(rates=rates)), IssueCode.RATE_NOT_INCREASING)
    assert {i.test_id for i in issues} == {"2", "3"}


def test_identical_drawdowns_in_fit_are_an_error(make_request):
    result = validate_analysis_request(make_request(rates=[100.0, 100.0, 100.0], pwf=[1500.0] * 3))
    assert IssueCode.NO_DRAWDOWN_VARIATION in codes(result, Severity.ERROR)


def test_narrow_drawdown_range_warning(make_request):
    pwf = [1500.0, 1480.0, 1460.0]
    dp2 = [s.PR**2 - p**2 for p in pwf]
    result = validate_analysis_request(make_request(rates=s.exact_rates(0.05, 0.8, dp2), pwf=pwf))
    assert not result.has_errors
    assert only(result, IssueCode.NARROW_DRAWDOWN_RANGE)


def test_small_drawdown_warning(make_request):
    pwf = [1990.0, *s.PWF[1:]]
    issue = only(validate_analysis_request(make_request(pwf=pwf)), IssueCode.SMALL_DRAWDOWN)[0]
    assert issue.test_id == "1"
    assert "only 10 psia" in issue.message


def test_high_reservoir_pressure_advisory(make_request):
    pr = 4000.0
    pwf = [3600.0, 3200.0, 2800.0, 2400.0]
    dp2 = [pr**2 - p**2 for p in pwf]
    result = validate_analysis_request(make_request(pr=pr, pwf=pwf, rates=s.exact_rates(0.05, 0.8, dp2)))
    assert codes(result) == [IssueCode.HIGH_RESERVOIR_PRESSURE]
    assert "Pseudopressure" in result.issues[0].message


def test_validation_never_changes_the_request(make_request):
    request = make_request(rates=[*s.B_RATES[:3], -1.0])
    before = request.model_dump()
    validate_analysis_request(request)
    assert request.model_dump() == before
