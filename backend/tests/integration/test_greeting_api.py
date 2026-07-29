"""Integration tests for the greeting endpoint."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from project_name.api.greeting import GreetingResponse
from project_name.main import create_app


def test_get_greeting__env_file_is_present__returns_validated_value(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The endpoint returns the greeting loaded through the full application stack."""
    (tmp_path / ".env").write_text(
        'PROJECT_NAME_GREETING="Hello from the env file!"\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PROJECT_NAME_GREETING", raising=False)

    with TestClient(create_app()) as client:
        response = client.get("/api/greeting")

    assert response.status_code == 200
    assert GreetingResponse.model_validate(response.json()) == GreetingResponse(
        message="Hello from the env file!"
    )


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_api_surface__automatic_documentation_is_requested__returns_not_found(
    path: str,
) -> None:
    """Only the greeting endpoint is exposed as a backend API."""
    with TestClient(create_app()) as client:
        response = client.get(path)

    assert response.status_code == 404
