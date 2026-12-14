"""Unit tests for health endpoints, CORS, and centralized exception handling."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.exceptions import DatabaseConnectionError
from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "OrderFlow"
    assert "version" in body
    assert "environment" in body


def test_health_db_endpoint_returns_connected() -> None:
    with patch("app.api.health.check_database_connection", return_value=None):
        response = client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "connected",
        "dialect": "mysql+pymysql",
    }


def test_health_db_endpoint_returns_503_when_unavailable() -> None:
    with patch(
        "app.api.health.check_database_connection",
        side_effect=DatabaseConnectionError("Failed to connect to the MySQL database."),
    ):
        response = client.get("/health/db")
    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "DATABASE_UNAVAILABLE"
    assert body["error"]["path"] == "/health/db"


def test_not_found_uses_centralized_error_format() -> None:
    response = client.get("/nonexistent-route")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "HTTP_404"
    assert body["error"]["path"] == "/nonexistent-route"


def test_cors_headers_for_allowed_origin() -> None:
    response = client.get(
        "/health",
        headers={"Origin": "http://localhost:3000"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
