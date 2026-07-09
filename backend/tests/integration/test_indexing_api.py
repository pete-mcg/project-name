import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from local_rag.domain.folder import Folder
from local_rag.domain.indexing_run import IndexingRun, RunStatus
from local_rag.infrastructure.config import Settings
from local_rag.infrastructure.db.migrator import run_migrations
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.repositories.sqlite_folder_repository import (
    SqliteFolderRepository,
)


class StubEmbedder:
    def embed(self, *, texts: list[str]) -> list[list[float]]:
        return [[float(len(text)), 1.0, 0.0] for text in texts]


class FakeStartResult:
    def __init__(self, *, run_id: str, already_running: bool) -> None:
        self.run_id = run_id
        self.already_running = already_running


class DoublePostScheduler:
    def __init__(self) -> None:
        self._run = IndexingRun(
            id="run-active",
            started_at=datetime(2026, 5, 15, tzinfo=UTC),
            finished_at=None,
            status=RunStatus.RUNNING,
            total=1,
            processed=0,
            skipped=0,
            failed=0,
        )
        self._calls = 0

    def start_if_idle(self) -> FakeStartResult:
        self._calls += 1
        return FakeStartResult(run_id=self._run.id, already_running=self._calls > 1)

    def current_run_status(self) -> IndexingRun | None:
        return self._run

    def is_running(self) -> bool:
        return True


def _settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data")


def _add_folder(settings: Settings, path: Path) -> None:
    run_migrations(settings.sqlite_path)
    repo = SqliteFolderRepository(connect=lambda: connect(settings.sqlite_path))
    repo.add(
        folder=Folder(
            id="folder-1",
            path=str(path.resolve()),
            added_at=datetime(2026, 5, 15, tzinfo=UTC),
        )
    )


async def _client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with (
        LifespanManager(app),
        AsyncClient(transport=transport, base_url="http://test") as client,
    ):
        yield client


async def _poll_succeeded(client: AsyncClient) -> dict[str, Any]:
    for _ in range(50):
        response = await client.get("/indexing/runs/current")
        if response.status_code == 200 and response.json()["status"] == "succeeded":
            return response.json()
        await asyncio.sleep(0.05)
    pytest.fail("indexing run did not succeed")


async def test_indexing_api__folder_configured_on_startup__kicks_off_run__ac_001_003_001(
    tmp_path: Path,
) -> None:
    from local_rag.main import create_app

    settings = _settings(tmp_path)
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.txt").write_text("alpha document", encoding="utf-8")
    _add_folder(settings, docs)

    app = create_app(settings_override=settings, embedder_override=StubEmbedder())
    async for client in _client(app):
        status = await _poll_succeeded(client)
        count = await client.get("/indexing/documents/count")

        assert status["total"] >= 1
        assert count.status_code == 200
        assert count.json()["count"] > 0


async def test_indexing_api__reindex_requested_after_new_files__picks_up_new_files__ac_001_003_002(
    tmp_path: Path,
) -> None:
    from local_rag.main import create_app

    settings = _settings(tmp_path)
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.txt").write_text("alpha document", encoding="utf-8")
    _add_folder(settings, docs)

    app = create_app(settings_override=settings, embedder_override=StubEmbedder())
    async for client in _client(app):
        await _poll_succeeded(client)
        first_count = (await client.get("/indexing/documents/count")).json()["count"]
        (docs / "b.txt").write_text("beta document", encoding="utf-8")
        post = await client.post("/indexing/runs")
        assert post.status_code == 201
        await _poll_succeeded(client)
        second_count = (await client.get("/indexing/documents/count")).json()["count"]

        assert second_count > first_count


async def test_indexing_api__double_post__returns_409__ac_001_003_003(
    tmp_path: Path,
) -> None:
    from local_rag.main import create_app

    settings = _settings(tmp_path)
    app = create_app(
        settings_override=settings, scheduler_override=DoublePostScheduler()
    )
    async for client in _client(app):
        first = await client.post("/indexing/runs")
        second = await client.post("/indexing/runs")

        assert first.status_code == 201
        assert first.json()["id"] == "run-active"
        assert second.status_code == 409
        assert second.json() == {
            "detail": "indexing already running",
            "runId": "run-active",
        }


async def test_indexing_api__get_current__returns_404_when_no_runs_and_no_folders(
    tmp_path: Path,
) -> None:
    from local_rag.main import create_app

    app = create_app(
        settings_override=_settings(tmp_path), embedder_override=StubEmbedder()
    )
    async for client in _client(app):
        response = await client.get("/indexing/runs/current")

        assert response.status_code == 404
        assert response.json() == {"detail": "no indexing runs yet"}


async def test_indexing_api__empty_collection__returns_zero_document_count(
    tmp_path: Path,
) -> None:
    from local_rag.main import create_app

    app = create_app(
        settings_override=_settings(tmp_path), embedder_override=StubEmbedder()
    )
    async for client in _client(app):
        response = await client.get("/indexing/documents/count")

        assert response.status_code == 200
        assert response.json() == {"count": 0}
