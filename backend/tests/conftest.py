import pytest

from app.schemas.requests import AnalysisRequest
from tests.fixtures import synthetic


@pytest.fixture
def make_request():
    """Build a validated AnalysisRequest from synthetic data, with overrides."""

    def build(**kwargs) -> AnalysisRequest:
        return AnalysisRequest.model_validate(synthetic.request_dict(**kwargs))

    return build


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)
