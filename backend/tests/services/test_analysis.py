import pytest

from app.services.analysis import AnalysisInputError, run_analysis, run_scenario
from app.schemas.requests import ScenarioRequest
from app.validation.issues import IssueCode
from tests.fixtures import synthetic as s


def test_dataset_a_end_to_end(make_request):
    result = run_analysis(make_request(rates=s.A_RATES))
    assert result.status == "completed"
    assert result.parameters.n == pytest.approx(s.A_N, rel=1e-9)
    assert result.parameters.c == pytest.approx(s.A_C, rel=1e-9)
    assert result.aof.aof_mscf_d == pytest.approx(s.A_AOF, rel=1e-9)
    assert result.issues == []


def test_dataset_b_end_to_end(make_request):
    result = run_analysis(make_request())
    assert result.parameters.n == pytest.approx(s.B_N, rel=1e-6)
    assert result.parameters.n_confidence_95 == pytest.approx(s.B_N_CONFIDENCE_95, rel=1e-6)
    assert result.fit_statistics.r_squared_log == pytest.approx(s.B_R_SQUARED_LOG, rel=1e-6)
    assert result.fit_statistics.rmse_log == pytest.approx(s.B_RMSE_LOG, rel=1e-6)
    assert result.aof.aof_mscf_d == pytest.approx(s.B_AOF, rel=1e-6)
    assert result.aof.drawdown_coverage == pytest.approx(0.64)
    assert [o.predicted_rate_mscf_d for o in result.observations] == pytest.approx(s.B_PREDICTED, rel=1e-8)
    assert result.parameters.c_units == "Mscf/d / (psia\u00b2)^0.7781"


def test_curve_is_attached(make_request):
    curve = run_analysis(make_request()).curve
    assert curve.tested_pwf_range_psia == (1200, 1800)
    assert len(curve.points) == 101
    assert curve.points[0].gas_rate_mscf_d == pytest.approx(s.B_AOF, rel=1e-6)


def test_three_points_complete_with_warnings(make_request):
    result = run_analysis(make_request(rates=s.B_RATES[:3], pwf=s.PWF[:3]))
    assert result.status == "completed_with_warnings"
    codes = {i.code for i in result.issues}
    assert {IssueCode.THREE_POINTS_ONLY, IssueCode.N_CONFIDENCE_WIDE} <= codes


def test_excluded_point_counts_and_is_still_reported(make_request):
    request = make_request(rates=[*s.A_RATES, 9000.0], pwf=[*s.PWF, 1000.0])
    request.observations[4].use_in_fit = False
    result = run_analysis(request)
    assert result.summary.observations_supplied == 5
    assert result.summary.observations_used == 4
    assert result.parameters.n == pytest.approx(s.A_N, rel=1e-9)
    excluded = result.observations[4]
    assert excluded.use_in_fit is False
    assert excluded.predicted_rate_mscf_d == pytest.approx(s.A_RATE_AT_1000, rel=1e-9)


def test_fit_rejected_when_rate_falls_with_drawdown(make_request):
    result = run_analysis(make_request(rates=[5000.0, 4000.0, 3000.0, 2000.0]))
    assert result.status == "fit_rejected"
    assert result.aof is None
    assert result.curve is None
    assert result.parameters.n < 0
    assert IssueCode.N_NOT_POSITIVE in {i.code for i in result.issues}


def test_absurd_fit_is_reported_not_crashed(make_request):
    # Reservoir pressure 1e9 psia makes every drawdown nearly identical, so the
    # fitted n is enormous and the predicted rates overflow a float.
    request = make_request(pr=1e9, pwf=[1800.0, 1600.0, 1400.0], rates=[1000.0, 2000.0, 3000.0])
    with pytest.raises(AnalysisInputError) as caught:
        run_analysis(request)
    assert IssueCode.FIT_OUT_OF_NUMERIC_RANGE in [i.code for i in caught.value.issues]


def test_invalid_inputs_raise_with_all_issues(make_request):
    request = make_request(pwf=[2050.0, *s.PWF[1:]], rates=[*s.B_RATES[:3], -1.0])
    with pytest.raises(AnalysisInputError) as caught:
        run_analysis(request)
    codes = [i.code for i in caught.value.issues]
    assert IssueCode.PWF_NOT_BELOW_PR in codes
    assert IssueCode.RATE_NOT_POSITIVE in codes


def test_limitations_are_included(make_request):
    limitations = " ".join(run_analysis(make_request()).limitations)
    for phrase in ["empirical", "pseudopressure", "flow-after-flow", "AOF is a theoretical", "natural-log scale", "high reservoir pressure", "may change"]:
        assert phrase in limitations


def scenario(pwf, **kwargs):
    return ScenarioRequest.model_validate({"analysis": s.request_dict(**kwargs), "flowing_bhp_psia": pwf})


def test_scenario_rate_dataset_a():
    result = run_scenario(scenario(1000.0, rates=s.A_RATES))
    assert result.gas_rate_mscf_d == pytest.approx(s.A_RATE_AT_1000, rel=1e-9)
    assert result.delta_p_squared_psia2 == 3_000_000
    assert result.within_tested_range is False
    assert "below the lowest tested" in result.note


def test_scenario_inside_tested_range():
    result = run_scenario(scenario(1500.0, rates=s.A_RATES))
    assert result.within_tested_range is True
    assert result.gas_rate_mscf_d == pytest.approx(0.05 * (2000**2 - 1500**2) ** 0.8, rel=1e-9)


def test_scenario_at_zero_is_aof_and_at_pr_is_zero():
    assert run_scenario(scenario(0.0, rates=s.A_RATES)).gas_rate_mscf_d == pytest.approx(s.A_AOF, rel=1e-9)
    assert run_scenario(scenario(2000.0, rates=s.A_RATES)).gas_rate_mscf_d == 0


@pytest.mark.parametrize("pwf, code", [(None, IssueCode.SCENARIO_PWF_MISSING), (-1.0, IssueCode.SCENARIO_PWF_OUT_OF_RANGE), (2000.5, IssueCode.SCENARIO_PWF_OUT_OF_RANGE)])
def test_scenario_rejects_bad_pressure(pwf, code):
    with pytest.raises(AnalysisInputError) as caught:
        run_scenario(scenario(pwf))
    assert [i.code for i in caught.value.issues] == [code]


def test_scenario_refuses_rejected_fit():
    with pytest.raises(AnalysisInputError) as caught:
        run_scenario(scenario(1000.0, rates=[5000.0, 4000.0, 3000.0, 2000.0]))
    assert [i.code for i in caught.value.issues] == [IssueCode.N_NOT_POSITIVE]
