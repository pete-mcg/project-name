from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatus
from local_rag.infrastructure.config import Settings


class StubProbe:
    def __init__(self, results: list[LlmRuntimeStatus]) -> None:
        self._results = list(results)
        self.calls = 0

    def check(self) -> LlmRuntimeStatus:
        self.calls += 1
        if len(self._results) == 1:
            return self._results[0]
        return self._results.pop(0)


def _settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data")


@asynccontextmanager
async def _client_with_probe(
    tmp_path: Path, probe: StubProbe
) -> AsyncGenerator[tuple[AsyncClient, FastAPI]]:
    from local_rag.main import create_app

    app = create_app(
        settings_override=_settings(tmp_path),
        embedder_override=object(),
        scheduler_override=object(),
        llm_runtime_status_probe_override=probe,
    )
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client, app


async def test_llm_status_api__get_llm_status_reachable__returns_models(
    tmp_path: Path,
) -> None:
    probe = StubProbe(
        [
            LlmRuntimeStatus(
                reachable=True,
                start_command="ollama serve",
                models=("phi3:mini",),
            )
        ]
    )

    async with _client_with_probe(tmp_path, probe) as (client, _app):
        response = await client.get("/llm/status")

        assert response.status_code == 200
        assert response.json() == {
            "reachable": True,
            "models": ["phi3:mini"],
            "startCommand": "ollama serve",
            "error": None,
        }


async def test_llm_status_api__get_llm_status_unreachable__returns_error_and_command(
    tmp_path: Path,
) -> None:
    probe = StubProbe(
        [
            LlmRuntimeStatus(
                reachable=False,
                start_command="ollama serve",
                error_detail="connect refused",
            )
        ]
    )

    async with _client_with_probe(tmp_path, probe) as (client, _app):
        response = await client.get("/llm/status")

        assert response.status_code == 200
        assert response.json() == {
            "reachable": False,
            "models": [],
            "startCommand": "ollama serve",
            "error": "connect refused",
        }


async def test_llm_status_api__each_get__recalls_probe_no_stale_cache(
    tmp_path: Path,
) -> None:
    probe = StubProbe(
        [
            LlmRuntimeStatus(
                reachable=False,
                start_command="ollama serve",
                error_detail="down",
            ),
            LlmRuntimeStatus(
                reachable=True,
                start_command="ollama serve",
                models=("phi3:mini",),
            ),
        ]
    )

    async with _client_with_probe(tmp_path, probe) as (client, _app):
        first = await client.get("/llm/status")
        second = await client.get("/llm/status")

        assert first.json()["reachable"] is False
        assert second.json()["reachable"] is True
        assert probe.calls == 2
