from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatus
from local_rag.infrastructure.config import Settings


class StubProbe:
    def __init__(self, status: LlmRuntimeStatus) -> None:
        self._status = status

    def check(self) -> LlmRuntimeStatus:
        return self._status


def _settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data")


@asynccontextmanager
async def _client(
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


def _reachable_probe(models: tuple[str, ...] = ("phi3:mini",)) -> StubProbe:
    return StubProbe(
        LlmRuntimeStatus(reachable=True, start_command="ollama serve", models=models)
    )


async def test_settings_api__get__returns_default_when_nothing_persisted__ac_004_001_001(
    tmp_path: Path,
) -> None:
    async with _client(tmp_path, _reachable_probe()) as (client, app):
        response = await client.get("/settings/chat-model")
        default = app.state.settings.ollama_chat_model

    assert response.status_code == 200
    assert response.json() == {"name": default}


async def test_settings_api__put_then_get__returns_new_value__ac_004_001_001(
    tmp_path: Path,
) -> None:
    async with _client(tmp_path, _reachable_probe()) as (client, _app):
        put = await client.put("/settings/chat-model", json={"name": "llama3:8b"})
        get = await client.get("/settings/chat-model")

    assert put.status_code == 200
    assert put.json() == {"name": "llama3:8b"}
    assert get.json() == {"name": "llama3:8b"}


async def test_settings_api__persistence__survives_restart__ac_004_001_001(
    tmp_path: Path,
) -> None:
    async with _client(tmp_path, _reachable_probe()) as (client, _app):
        await client.put("/settings/chat-model", json={"name": "llama3:8b"})

    async with _client(tmp_path, _reachable_probe()) as (client, _app):
        get = await client.get("/settings/chat-model")

    assert get.json() == {"name": "llama3:8b"}


async def test_settings_api__available__returns_empty_models_list__ac_004_001_002(
    tmp_path: Path,
) -> None:
    probe = _reachable_probe(models=())
    async with _client(tmp_path, probe) as (client, _app):
        response = await client.get("/settings/chat-model/available")

    assert response.status_code == 200
    assert response.json() == {
        "reachable": True,
        "models": [],
        "startCommand": "ollama serve",
    }


async def test_settings_api__available__returns_unreachable_with_empty_models__ac_004_001_002(
    tmp_path: Path,
) -> None:
    probe = StubProbe(
        LlmRuntimeStatus(
            reachable=False, start_command="ollama serve", error_detail="down"
        )
    )
    async with _client(tmp_path, probe) as (client, _app):
        response = await client.get("/settings/chat-model/available")

    assert response.json() == {
        "reachable": False,
        "models": [],
        "startCommand": "ollama serve",
    }


async def test_settings_api__put_empty_name__returns_400_invalid_model_name(
    tmp_path: Path,
) -> None:
    async with _client(tmp_path, _reachable_probe()) as (client, _app):
        response = await client.put("/settings/chat-model", json={"name": ""})

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "invalid_model_name"


async def test_settings_api__put_whitespace_name__returns_400_invalid_model_name(
    tmp_path: Path,
) -> None:
    async with _client(tmp_path, _reachable_probe()) as (client, _app):
        response = await client.put("/settings/chat-model", json={"name": "   "})

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "invalid_model_name"
