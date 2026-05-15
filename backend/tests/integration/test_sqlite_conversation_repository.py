import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryError,
)
from local_rag.domain.citation import Citation
from local_rag.infrastructure.db.migrator import run_migrations
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.repositories.sqlite_conversation_repository import (
    SqliteConversationRepository,
)


def _repo(tmp_path: Path) -> tuple[SqliteConversationRepository, Path]:
    db_path = tmp_path / "data" / "app.db"
    run_migrations(db_path)
    return SqliteConversationRepository(connect=lambda: connect(db_path)), db_path


def test_round_trip_persists_user_assistant_citations(tmp_path: Path) -> None:
    repo, db_path = _repo(tmp_path)
    base = datetime(2026, 5, 15, 12, 0, 0, tzinfo=UTC)

    repo.create_conversation(conversation_id="c1", now=base)
    repo.append_user_message(conversation_id="c1", message_id="u1", content="Hi?", created_at=base)
    later = base + timedelta(seconds=2)
    citations = [
        Citation(
            source_filename="a.txt",
            snippet="alpha",
            source_path="/d/a.txt",
            chunk_id="ch1",
            ordinal=1,
        ),
        Citation(
            source_filename="b.txt",
            snippet="bravo",
            source_path="/d/b.txt",
            chunk_id="ch2",
            ordinal=2,
        ),
    ]
    repo.append_assistant_message(
        conversation_id="c1",
        message_id="a1",
        content="Hello",
        status="complete",
        created_at=later,
        citations=citations,
    )

    conn = connect(db_path)
    try:
        conv_row = conn.execute(
            "SELECT created_at, last_message_at FROM conversations WHERE id = ?",
            ("c1",),
        ).fetchone()
        msg_rows = conn.execute(
            "SELECT id, role, content, status, ordinal FROM messages "
            "WHERE conversation_id = ? ORDER BY ordinal",
            ("c1",),
        ).fetchall()
        cit_rows = conn.execute(
            "SELECT source_filename, snippet, citation_index FROM citations "
            "WHERE message_id = ? ORDER BY citation_index",
            ("a1",),
        ).fetchall()
    finally:
        conn.close()

    assert conv_row["created_at"] == base.isoformat()
    assert conv_row["last_message_at"] == later.isoformat()
    assert [(r["id"], r["role"], r["status"], r["ordinal"]) for r in msg_rows] == [
        ("u1", "user", "complete", 0),
        ("a1", "assistant", "complete", 1),
    ]
    assert [(r["source_filename"], r["citation_index"]) for r in cit_rows] == [
        ("a.txt", 1),
        ("b.txt", 2),
    ]


def test_ordinal_isolated_per_conversation(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path)
    t = datetime(2026, 5, 15, 12, 0, 0, tzinfo=UTC)

    repo.create_conversation(conversation_id="c1", now=t)
    repo.create_conversation(conversation_id="c2", now=t)
    repo.append_user_message(conversation_id="c1", message_id="c1u1", content="a", created_at=t)
    repo.append_user_message(conversation_id="c1", message_id="c1u2", content="b", created_at=t)
    repo.append_user_message(conversation_id="c2", message_id="c2u1", content="x", created_at=t)

    conn = repo._connect()
    try:
        rows = conn.execute(
            "SELECT conversation_id, ordinal FROM messages ORDER BY conversation_id, ordinal"
        ).fetchall()
    finally:
        conn.close()
    assert [(r["conversation_id"], r["ordinal"]) for r in rows] == [
        ("c1", 0),
        ("c1", 1),
        ("c2", 0),
    ]


def test_append_to_missing_conversation_raises(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path)
    t = datetime(2026, 5, 15, tzinfo=UTC)

    # FK violation: no parent conversation row.
    with pytest.raises(ConversationRepositoryError):
        repo.append_user_message(
            conversation_id="missing", message_id="u1", content="Hi", created_at=t
        )


def test_create_conversation_duplicate_raises(tmp_path: Path) -> None:
    repo, _ = _repo(tmp_path)
    t = datetime(2026, 5, 15, tzinfo=UTC)
    repo.create_conversation(conversation_id="c1", now=t)
    with pytest.raises(ConversationRepositoryError):
        repo.create_conversation(conversation_id="c1", now=t)


def test_sqlite_error_wrapped_as_repository_error(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "app.db"
    run_migrations(db_path)

    def broken_connect() -> sqlite3.Connection:
        raise sqlite3.OperationalError("disk full")

    repo = SqliteConversationRepository(connect=broken_connect)
    with pytest.raises(ConversationRepositoryError):
        repo.create_conversation(conversation_id="c1", now=datetime(2026, 5, 15, tzinfo=UTC))
