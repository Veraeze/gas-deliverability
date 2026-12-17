from datetime import datetime, timezone
from io import BytesIO

import pytest
from pypdf import PdfReader

from app.reporting.pdf_report import build_report, report_filename
from app.services.analysis import run_analysis
from tests.fixtures import synthetic as s


def pdf_text(content: bytes) -> str:
    reader = PdfReader(BytesIO(content))
    return "\n".join(page.extract_text() for page in reader.pages)


@pytest.fixture
def result(make_request):
    request = make_request(rates=[*s.B_RATES, 7300.0], pwf=[*s.PWF, 1000.0])
    request.well.field_name = "Synthetic field"
    request.observations[4].use_in_fit = False
    return run_analysis(request)


def test_report_is_a_pdf(result):
    content = build_report(result)
    assert content.startswith(b"%PDF")
    assert len(PdfReader(BytesIO(content)).pages) >= 1


def test_report_contains_the_actual_results(result):
    text = " ".join(pdf_text(build_report(result)).split())
    for expected in [
        "SYN-1",
        "Synthetic field",
        "2026-12-17",
        "2,000.0 psia",
        "4 of 5",
        f"{result.parameters.n:.4f}",
        f"{result.fit_statistics.r_squared_log:.5f}",
        f"{result.fit_statistics.rmse_log:.5f}",
        f"{result.aof.aof_mscf_d:,.0f} Mscf/d",
        "2,608.9",
        "excluded",
    ]:
        assert expected in text, expected


def test_report_contains_method_and_limitations(result):
    text = " ".join(pdf_text(build_report(result)).split())
    assert "not an achievable or safe operating rate" in text
    for limitation in result.limitations:
        assert " ".join(limitation.split()[:5]) in text


def test_report_lists_warnings(make_request):
    result = run_analysis(make_request(rates=s.B_RATES[:3], pwf=s.PWF[:3]))
    text = pdf_text(build_report(result))
    assert "WARN" in text
    assert "Only 3 points in the fit" in text


def test_report_for_rejected_fit_has_no_aof(make_request):
    result = run_analysis(make_request(rates=[5000.0, 4000.0, 3000.0, 2000.0]))
    text = pdf_text(build_report(result))
    assert "Fit rejected" in text
    assert "ERR" in text


def test_report_footer_has_generation_time(result):
    text = pdf_text(build_report(result, generated_at=datetime(2026, 12, 17, 9, 30, tzinfo=timezone.utc)))
    assert "generated 2026-12-17 09:30 UTC" in text


@pytest.mark.parametrize("name, expected", [("SYN-1", "SYN-1"), ("Well A/12 #3", "Well_A_12_3"), ("../..", "well")])
def test_report_filename_is_safe(make_request, name, expected):
    request = make_request()
    request.well.well_name = name
    assert report_filename(run_analysis(request)) == f"{expected}_deliverability_2026-12-17.pdf"
