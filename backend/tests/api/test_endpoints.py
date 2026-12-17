"""Request and response behaviour of the HTTP API."""

import json

import pytest

from tests.fixtures import synthetic as s

JSON = {"content-type": "application/json"}


def raw_request_with_first_rate(token: str) -> str:
    return json.dumps(s.request_dict()).replace('"gas_rate_mscf_d": 2608.9', f'"gas_rate_mscf_d": {token}', 1)


def assert_failure_shape(response):
    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "validation_failed"
    for issue in body["issues"]:
        assert set(issue) == {"severity", "code", "message", "test_id", "row", "field"}
    return body["issues"]


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_analysis_returns_full_result(client):
    response = client.post("/api/analyses", json=s.request_dict())
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "status", "summary", "method", "parameters", "fit_statistics",
        "aof", "observations", "curve", "issues", "limitations",
    }
    assert body["status"] == "completed"
    assert body["method"]["statistics_scale"] == "natural_log"
    assert body["parameters"]["n"] == pytest.approx(s.B_N, rel=1e-6)
    assert body["fit_statistics"]["r_squared_log"] == pytest.approx(s.B_R_SQUARED_LOG, rel=1e-6)
    assert body["aof"]["aof_mscf_d"] == pytest.approx(s.B_AOF, rel=1e-6)
    assert body["summary"]["observations_supplied"] == 4
    assert len(body["observations"]) == 4
    assert len(body["curve"]["points"]) == 101
    assert body["summary"]["well"]["analysis_date"] == "2026-12-17"


def test_engineering_errors_return_422_with_test_ids(client):
    data = s.request_dict(pwf=[1800.0, 1600.0, 2050.0, 1200.0])
    issues = assert_failure_shape(client.post("/api/analyses", json=data))
    pwf_issue = next(i for i in issues if i["code"] == "PWF_NOT_BELOW_PR")
    assert pwf_issue["test_id"] == "3"
    assert pwf_issue["field"] == "flowing_bhp_psia"
    assert "2,050 psia" in pwf_issue["message"]


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_non_finite_numbers_are_rejected(client, token):
    issues = assert_failure_shape(client.post("/api/analyses", content=raw_request_with_first_rate(token), headers=JSON))
    assert issues[0]["code"] == "INVALID_INPUT"
    assert issues[0]["test_id"] == "1"
    assert "finite number" in issues[0]["message"]


def test_number_as_text_is_rejected(client):
    issues = assert_failure_shape(client.post("/api/analyses", content=raw_request_with_first_rate('"2608.9"'), headers=JSON))
    assert issues[0]["message"] == "Test 1: gas rate must be a number, not text."


def test_invalid_json_is_rejected(client):
    issues = assert_failure_shape(client.post("/api/analyses", content="{not json", headers=JSON))
    assert issues[0]["code"] == "MALFORMED_REQUEST"


def test_unknown_field_is_named(client):
    data = s.request_dict()
    data["observations"][1]["flowing_bhp_psig"] = 1600
    issues = assert_failure_shape(client.post("/api/analyses", json=data))
    assert issues[0]["message"] == "Test 2: \u201cflowing_bhp_psig\u201d is not a recognised field."


def test_bad_date_is_explained(client):
    data = s.request_dict()
    data["well"]["analysis_date"] = "17/12/2026"
    issues = assert_failure_shape(client.post("/api/analyses", json=data))
    assert issues[0]["message"] == "Analysis date must be a date in YYYY-MM-DD format."
    assert issues[0]["field"] == "analysis_date"


def test_missing_observations_list(client):
    data = s.request_dict()
    del data["observations"]
    issues = assert_failure_shape(client.post("/api/analyses", json=data))
    assert issues[0]["message"] == "Observations is required."


def test_too_few_points(client):
    data = s.request_dict(rates=s.B_RATES[:2], pwf=s.PWF[:2])
    issues = assert_failure_shape(client.post("/api/analyses", json=data))
    assert [i["code"] for i in issues] == ["INSUFFICIENT_POINTS"]


def test_rejected_fit_returns_200_without_aof(client):
    response = client.post("/api/analyses", json=s.request_dict(rates=[5000.0, 4000.0, 3000.0, 2000.0]))
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "fit_rejected"
    assert body["aof"] is None and body["curve"] is None


def test_scenario_endpoint(client):
    data = {"analysis": s.request_dict(rates=s.A_RATES), "flowing_bhp_psia": 1000}
    response = client.post("/api/scenarios", json=data)
    assert response.status_code == 200
    assert response.json()["gas_rate_mscf_d"] == pytest.approx(s.A_RATE_AT_1000, rel=1e-9)
    assert response.json()["within_tested_range"] is False


def test_scenario_out_of_range(client):
    data = {"analysis": s.request_dict(), "flowing_bhp_psia": 2500}
    issues = assert_failure_shape(client.post("/api/scenarios", json=data))
    assert issues[0]["code"] == "SCENARIO_PWF_OUT_OF_RANGE"


def test_scenario_errors_inside_analysis_name_the_test(client):
    data = s.request_dict()
    data["observations"][2]["gas_rate_mscf_d"] = "fast"
    issues = assert_failure_shape(client.post("/api/scenarios", json={"analysis": data, "flowing_bhp_psia": 1000}))
    assert issues[0]["test_id"] == "3"
    assert issues[0]["row"] == 3


def test_openapi_docs_available(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/api/health", "/api/analyses", "/api/scenarios", "/api/reports"} <= set(paths)


def test_report_endpoint_returns_pdf(client):
    response = client.post("/api/reports", json=s.request_dict())
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == 'attachment; filename="SYN-1_deliverability_2026-12-17.pdf"'
    assert response.content.startswith(b"%PDF")


def test_report_endpoint_rejects_invalid_inputs(client):
    issues = assert_failure_shape(client.post("/api/reports", json=s.request_dict(pwf=[1800.0, 1600.0, 2050.0, 1200.0])))
    assert issues[0]["code"] == "PWF_NOT_BELOW_PR"


def test_absurd_fit_returns_422_not_500(client):
    from tests.fixtures import synthetic

    body = synthetic.request_dict(pr=1e9, pwf=[1800.0, 1600.0, 1400.0], rates=[1000.0, 2000.0, 3000.0])
    response = client.post("/api/analyses", json=body)
    assert response.status_code == 422
    assert "FIT_OUT_OF_NUMERIC_RANGE" in [i["code"] for i in response.json()["issues"]]
