import pytest

from app.engineering.evaluation import TestPoint as Point
from app.engineering.evaluation import check_fit, drawdown_coverage, evaluate_points
from app.engineering.regression import fit_back_pressure
from app.validation.issues import IssueCode, Severity
from tests.fixtures import synthetic as s


def points(rates, pwf=s.PWF, use=None):
    use = use or [True] * len(rates)
    return [
        Point(row=i + 1, test_id=str(i + 1), gas_rate_mscf_d=q, flowing_bhp_psia=p, use_in_fit=u)
        for i, (q, p, u) in enumerate(zip(rates, pwf, use, strict=True))
    ]


def codes(issues):
    return [i.code for i in issues]


def evaluate(rates, pwf=s.PWF, pr=s.PR):
    pts = points(rates, pwf)
    dp2 = [pr**2 - p**2 for p in pwf]
    fit = fit_back_pressure(dp2, rates)
    evaluations = evaluate_points(fit, pr, pts)
    return fit, evaluations, check_fit(fit, pr, evaluations)


def test_dataset_b_predictions_and_residuals():
    _, evaluations, _ = evaluate(s.B_RATES)
    for e, q, expected in zip(evaluations, s.B_RATES, s.B_PREDICTED, strict=True):
        assert e.predicted_rate_mscf_d == pytest.approx(expected, rel=1e-8)
        assert e.residual_mscf_d == pytest.approx(q - expected, rel=1e-6)
        assert e.residual_percent == pytest.approx((q - expected) / expected * 100, rel=1e-6)
    assert evaluations[0].residual_log == pytest.approx(0.0117926, rel=1e-5)


def test_log_residuals_sum_to_zero():
    """A property of least squares with an intercept."""
    _, evaluations, _ = evaluate(s.B_RATES)
    assert sum(e.residual_log for e in evaluations) == pytest.approx(0, abs=1e-12)


def test_exact_data_has_zero_residuals_and_no_fit_warnings():
    _, evaluations, issues = evaluate(s.A_RATES)
    assert all(abs(e.residual_percent) < 1e-7 for e in evaluations)
    assert issues == []


def test_excluded_point_still_gets_a_prediction():
    rates = list(s.A_RATES) + [9000.0]
    pwf = list(s.PWF) + [1000.0]
    pts = points(rates, pwf, use=[True, True, True, True, False])
    fit = fit_back_pressure(s.DELTA_P2, s.A_RATES)
    evaluations = evaluate_points(fit, s.PR, pts)
    assert evaluations[-1].predicted_rate_mscf_d == pytest.approx(s.A_RATE_AT_1000, rel=1e-9)
    assert not evaluations[-1].use_in_fit
    assert IssueCode.LARGE_RESIDUAL not in codes(check_fit(fit, s.PR, evaluations))


@pytest.mark.parametrize("n, warned", [(0.5, False), (1.0, False), (0.45, True), (1.1, True)])
def test_n_range_warning(n, warned):
    _, _, issues = evaluate(s.exact_rates(0.02, n))
    assert (IssueCode.N_OUTSIDE_EXPECTED_RANGE in codes(issues)) is warned


def test_negative_n_rejects_the_fit():
    _, _, issues = evaluate([5000, 4000, 3000, 2000])
    assert codes(issues) == [IssueCode.N_NOT_POSITIVE]
    assert issues[0].severity == Severity.ERROR


def test_dataset_b_has_no_fit_warnings():
    """Its interval of n (0.635 to 0.922, +/-0.144) is just inside the 0.15 limit."""
    _, _, issues = evaluate(s.B_RATES)
    assert issues == []


def test_three_points_warn_about_wide_interval_of_n():
    _, _, issues = evaluate(s.B_RATES[:3], pwf=s.PWF[:3])
    wide = [i for i in issues if i.code == IssueCode.N_CONFIDENCE_WIDE]
    assert len(wide) == 1
    assert "0.004 to 1.555" in wide[0].message


def test_large_residual_names_the_test():
    rates = list(s.A_RATES)
    rates[1] *= 1.25
    _, _, issues = evaluate(rates)
    flagged = [i for i in issues if i.code == IssueCode.LARGE_RESIDUAL]
    assert [i.test_id for i in flagged] == ["2"]
    assert "above the fitted rate" in flagged[0].message


def test_low_r_squared_warning():
    fit, _, issues = evaluate([3000, 4800, 4300, 6000])
    assert fit.r_squared_log == pytest.approx(0.81975, rel=1e-4)
    assert IssueCode.LOW_R_SQUARED in codes(issues)


def test_drawdown_coverage_value():
    _, evaluations, _ = evaluate(s.B_RATES)
    assert drawdown_coverage(s.PR, evaluations) == pytest.approx(0.64)


def test_low_coverage_warning():
    pwf = [1960.0, 1930.0, 1900.0, 1870.0]
    dp2 = [s.PR**2 - p**2 for p in pwf]
    _, _, issues = evaluate(s.exact_rates(0.05, 0.8, dp2), pwf=pwf)
    assert IssueCode.LOW_DRAWDOWN_COVERAGE in codes(issues)
