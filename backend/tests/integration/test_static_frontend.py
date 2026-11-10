"""Integration tests for serving the built frontend."""

from pathlib import Path

from fastapi.testclient import TestClient

from project_name.main import create_app


class StaticGreetingProvider:
    """Greeting provider for static-serving integration tests."""

    def get_greeting(self) -> str:
        """Return a deterministic greeting."""
        return "Hello from the test provider!"


def test_frontend_mount__built_index_exists__serves_index_after_api_routes(
    tmp_path: Path,
) -> None:
    """Static files are served without shadowing the API."""
    (tmp_path / "index.html").write_text(
        "<!doctype html><title>Project Name</title>",
        encoding="utf-8",
    )
    app = create_app(
        greeting_provider=StaticGreetingProvider(),
        static_dir=tmp_path,
    )

    with TestClient(app) as client:
        frontend_response = client.get("/")
        api_response = client.get("/api/greeting")

    assert frontend_response.status_code == 200
    assert "Project Name" in frontend_response.text
    assert api_response.json() == {"message": "Hello from the test provider!"}
