import sqlite3
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryError,
)
from local_rag.application.use_cases.get_conversation import GetConversation
from local_rag.domain.citation import Citation
from local_rag.infrastructure.config import Settings
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.repositories.sqlite_conversation_repository import (
    SqliteConversationRepository,
)


def _settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data")


async def _client(tmp_path: Path) -> AsyncIterator[tuple[AsyncClient, FastAPI]]:
    from local_rag.main import create_app

    app = create_app(settings_override=_settings(tmp_path), embedder_override=object())
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client, app


def _repo(app: FastAPI) -> SqliteConversationRepository:
    return SqliteConversationRepository(
        connect=lambda: connect(app.state.settings.sqlite_path)
    )


def _seed_conversations(repo: SqliteConversationRepository) -> None:
    base = datetime(2026, 5, 15, 12, 0, 0, tzinfo=UTC)
    repo.create_conversation(conversation_id="c1", now=base)
    repo.append_user_message(
        conversation_id="c1",
        message_id="c1-u1",
        content="First question?",
        created_at=base + timedelta(minutes=1),
    )
    repo.append_assistant_message(
        conversation_id="c1",
        message_id="c1-a1",
        content="First answer.",
        status="complete",
        created_at=base + timedelta(minutes=2),
        citations=[
            Citation(
                source_filename="notes.txt",
                snippet="alpha",
                source_path="/docs/notes.txt",
                chunk_id="chunk-1",
                ordinal=1,
            )
        ],
    )
    repo.create_conversation(conversation_id="c2", now=base)
    repo.append_user_message(
        conversation_id="c2",
        message_id="c2-u1",
        content="Second question?",
        created_at=base + timedelta(minutes=3),
    )


async def test_ac_003_002_001_get_conversations_lists_titles_and_latest_timestamps_sorted(
    tmp_path: Path,
) -> None:
    async for client, app in _client(tmp_path):
        _seed_conversations(_repo(app))
        response = await client.get("/conversations")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "c2",
            "title": "Second question?",
            "lastMessageAt": "2026-05-15T12:03:00Z",
        },
        {
            "id": "c1",
            "title": "First question?",
            "lastMessageAt": "2026-05-15T12:02:00Z",
        },
    ]


async def test_ac_003_002_002_get_conversation_returns_full_messages_with_citations(
    tmp_path: Path,
) -> None:
    async for client, app in _client(tmp_path):
        _seed_conversations(_repo(app))
        response = await client.get("/conversations/c1")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == "c1"
    assert [message["id"] for message in body["messages"]] == ["c1-u1", "c1-a1"]
    assert body["messages"][1]["citations"] == [
        {
            "sourceFilename": "notes.txt",
            "snippet": "alpha",
            "sourcePath": "/docs/notes.txt",
            "chunkId": "chunk-1",
            "ordinal": 1,
        }
    ]


async def test_ac_003_002_004_unreadable_conversation_returns_error_and_list_still_works(
    tmp_path: Path,
) -> None:
    from local_rag.api.deps import get_get_conversation

    class FailingGetConversation(GetConversation):
        def __call__(self, *, conversation_id: str):
            raise ConversationRepositoryError("conversation cannot be loaded")

    async for client, app in _client(tmp_path):
        repo = _repo(app)
        _seed_conversations(repo)
        app.dependency_overrides[get_get_conversation] = lambda repo=repo: (
            FailingGetConversation(repo=repo)
        )
        detail = await client.get("/conversations/c1")
        app.dependency_overrides.clear()
        listing = await client.get("/conversations")

    assert detail.status_code == 500
    assert detail.json()["detail"]["code"] == "conversation_cannot_be_loaded"
    assert "cannot be loaded" in detail.json()["detail"]["message"].lower()
    assert listing.status_code == 200
    assert [item["id"] for item in listing.json()] == ["c2", "c1"]


async def test_get_conversation_missing_returns_404(tmp_path: Path) -> None:
    async for client, _app in _client(tmp_path):
        response = await client.get("/conversations/missing")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "conversation_not_found"


async def test_ac_003_004_001_delete_conversation_removes_it(tmp_path: Path) -> None:
    async for client, app in _client(tmp_path):
        _seed_conversations(_repo(app))
        response = await client.delete("/conversations/c1")
        listing = await client.get("/conversations")
        sqlite_path = app.state.settings.sqlite_path

    conn = sqlite3.connect(sqlite_path)
    try:
        citations = conn.execute("SELECT COUNT(*) FROM citations").fetchone()[0]
    finally:
        conn.close()

    assert response.status_code == 204
    assert [item["id"] for item in listing.json()] == ["c2"]
    assert citations == 0


async def test_delete_conversation_missing_returns_404(tmp_path: Path) -> None:
    async for client, _app in _client(tmp_path):
        response = await client.delete("/conversations/missing")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "conversation_not_found"


async def test_ac_003_004_003_delete_failure_returns_error_and_row_remains(
    tmp_path: Path,
) -> None:
    from local_rag.api.deps import get_delete_conversation

    class FailingDeleteConversation:
        def __call__(self, *, conversation_id: str) -> bool:
            raise ConversationRepositoryError("permission denied")

    async for client, app in _client(tmp_path):
        _seed_conversations(_repo(app))
        app.dependency_overrides[get_delete_conversation] = lambda: (
            FailingDeleteConversation()
        )
        response = await client.delete("/conversations/c1")
        app.dependency_overrides.clear()
        listing = await client.get("/conversations")

    assert response.status_code == 500
    assert response.json()["detail"]["code"] == "conversation_delete_failed"
    assert [item["id"] for item in listing.json()] == ["c2", "c1"]
