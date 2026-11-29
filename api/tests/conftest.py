import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """A TestClient wrapping our app. Any test with a parameter named
    `client` gets one of these."""
    return TestClient(app)