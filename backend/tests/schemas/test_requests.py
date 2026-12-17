import json

import pytest
from pydantic import ValidationError

from app.schemas.requests import AnalysisRequest, ScenarioRequest
from tests.fixtures import synthetic as s


def parse_json(text: str) -> AnalysisRequest:
    """Parse the way an API receives it: raw JSON text."""
    return AnalysisRequest.model_validate_json(text)


def with_first_rate(raw_value: str) -> str:
    """Request JSON whose first gas rate is the given raw JSON token."""
    text = json.dumps(s.request_dict())
    return text.replace('"gas_rate_mscf_d": 2608.9', f'"gas_rate_mscf_d": {raw_value}', 1)


def test_valid_request_parses():
    request = parse_json(json.dumps(s.request_dict()))
    assert len(request.observations) == 4
    assert request.observations[0].gas_rate_mscf_d == 2608.9
    assert request.observations[0].use_in_fit is True


def test_whole_numbers_are_accepted_as_numbers():
    assert parse_json(with_first_rate("2609")).observations[0].gas_rate_mscf_d == 2609.0


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_non_finite_numbers_are_rejected(token):
    with pytest.raises(ValidationError, match="finite number"):
        parse_json(with_first_rate(token))


def test_numbers_sent_as_text_are_rejected():
    with pytest.raises(ValidationError):
        parse_json(with_first_rate('"2608.9"'))


def test_non_finite_values_rejected_from_python_data_too():
    data = s.request_dict()
    data["reservoir_pressure_psia"] = float("nan")
    with pytest.raises(ValidationError):
        AnalysisRequest.model_validate(data)


def test_missing_numbers_arrive_as_none_for_engineering_validation():
    data = s.request_dict()
    del data["observations"][0]["gas_rate_mscf_d"]
    data["reservoir_pressure_psia"] = None
    request = AnalysisRequest.model_validate(data)
    assert request.observations[0].gas_rate_mscf_d is None
    assert request.reservoir_pressure_psia is None


def test_unknown_fields_are_rejected():
    data = s.request_dict()
    data["observations"][0]["flowing_bhp_psig"] = 1800
    with pytest.raises(ValidationError, match="Extra inputs"):
        AnalysisRequest.model_validate(data)


def test_bad_date_is_rejected():
    data = s.request_dict()
    data["well"]["analysis_date"] = "17/12/2026"
    with pytest.raises(ValidationError):
        AnalysisRequest.model_validate(data)


def test_scenario_request_wraps_an_analysis():
    scenario = ScenarioRequest.model_validate({"analysis": s.request_dict(), "flowing_bhp_psia": 1000})
    assert scenario.flowing_bhp_psia == 1000
    assert scenario.analysis.well.well_name == "SYN-1"
