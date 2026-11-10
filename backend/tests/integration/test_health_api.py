"""Integration tests for the health endpoint."""

from fastapi.testclient import TestClient

from project_name.main import app


def test_get_health__application_is_running__returns_ok() -> None:
    """The health endpoint reports that the application is running."""
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
