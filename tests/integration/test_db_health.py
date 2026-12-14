"""Integration tests verifying live MySQL connectivity."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


def test_mysql_health_endpoint_live() -> None:
    settings = get_settings()
    if not settings.is_database_configured:
        pytest.skip("MySQL environment variables are not configured.")

    client = TestClient(app)
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "connected",
        "dialect": "mysql+pymysql",
    }
