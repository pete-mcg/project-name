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


def test_sqlite_conversation_repository__default_case__round_trip_persists_user_assistant_citations(
    tmp_path: Path,
) -> None:
    repo, db_path = _repo(tmp_path)
    base = datetime(2026, 5, 15, 12, 0, 0, tzinfo=UTC)

    repo.create_conversation(conversation_id="c1", now=base)
    repo.append_user_message(
        conversation_id="c1", message_id="u1", content="Hi?", created_at=base
    )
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


def test_sqlite_conversation_repository__multiple_conversations__keeps_ordinals_isolated(
    tmp_path: Path,
) -> None:
    repo, _ = _repo(tmp_path)
    t = datetime(2026, 5, 15, 12, 0, 0, tzinfo=UTC)

    repo.create_conversation(conversation_id="c1", now=t)
    repo.create_conversation(conversation_id="c2", now=t)
    repo.append_user_message(
        conversation_id="c1", message_id="c1u1", content="a", created_at=t
    )
    repo.append_user_message(
        conversation_id="c1", message_id="c1u2", content="b", created_at=t
    )
    repo.append_user_message(
        conversation_id="c2", message_id="c2u1", content="x", created_at=t
    )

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


def test_sqlite_conversation_repository__append_to_missing_conversation__raises(
    tmp_path: Path,
) -> None:
    repo, _ = _repo(tmp_path)
    t = datetime(2026, 5, 15, tzinfo=UTC)

    # FK violation: no parent conversation row.
    with pytest.raises(ConversationRepositoryError):
        repo.append_user_message(
            conversation_id="missing", message_id="u1", content="Hi", created_at=t
        )


def test_sqlite_conversation_repository__create_conversation_duplicate__raises(
    tmp_path: Path,
) -> None:
    repo, _ = _repo(tmp_path)
    t = datetime(2026, 5, 15, tzinfo=UTC)
    repo.create_conversation(conversation_id="c1", now=t)
    with pytest.raises(ConversationRepositoryError):
        repo.create_conversation(conversation_id="c1", now=t)


def test_sqlite_conversation_repository__sqlite_error__wrapped_as_repository_error(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "data" / "app.db"
    run_migrations(db_path)

    def broken_connect() -> sqlite3.Connection:
        raise sqlite3.OperationalError("disk full")

    repo = SqliteConversationRepository(connect=broken_connect)
    with pytest.raises(ConversationRepositoryError):
        repo.create_conversation(
            conversation_id="c1", now=datetime(2026, 5, 15, tzinfo=UTC)
        )


def test_sqlite_conversation_repository__list_conversations__returns_first_user_question_title_and_latest_timestamp__ac_003_002_001(
    tmp_path: Path,
) -> None:
    repo, _ = _repo(tmp_path)
    base = datetime(2026, 5, 15, 12, 0, 0, tzinfo=UTC)
    long_question = " ".join(["Alpha"] * 30)

    repo.create_conversation(conversation_id="old", now=base)
    repo.append_user_message(
        conversation_id="old",
        message_id="old-u1",
        content="  Old\n question   with spaces? ",
        created_at=base + timedelta(minutes=1),
    )
    repo.create_conversation(conversation_id="new", now=base)
    repo.append_user_message(
        conversation_id="new",
        message_id="new-u1",
        content=long_question,
        created_at=base + timedelta(minutes=3),
    )
    repo.create_conversation(conversation_id="middle", now=base)
    repo.append_user_message(
        conversation_id="middle",
        message_id="middle-u1",
        content="Middle?",
        created_at=base + timedelta(minutes=2),
    )
    repo.create_conversation(conversation_id="assistant-only", now=base)
    repo.append_assistant_message(
        conversation_id="assistant-only",
        message_id="assistant-only-a1",
        content="No user question",
        status="complete",
        created_at=base + timedelta(minutes=4),
        citations=[],
    )

    summaries = repo.list_conversations()

    assert [item.id for item in summaries] == ["new", "middle", "old"]
    assert summaries[0].last_message_at == base + timedelta(minutes=3)
    assert summaries[0].title == f"{long_question[:77]}..."
    assert len(summaries[0].title) == 80
    assert summaries[2].title == "Old question with spaces?"


def test_sqlite_conversation_repository__get_conversation__returns_messages_and_citations_in_order__ac_003_002_002(
    tmp_path: Path,
) -> None:
    repo, _ = _repo(tmp_path)
    base = datetime(2026, 5, 15, 12, 0, 0, tzinfo=UTC)

    repo.create_conversation(conversation_id="c1", now=base)
    repo.append_user_message(
        conversation_id="c1",
        message_id="u1",
        content="First?",
        created_at=base + timedelta(seconds=1),
    )
    repo.append_assistant_message(
        conversation_id="c1",
        message_id="a1",
        content="Answer.",
        status="complete",
        created_at=base + timedelta(seconds=2),
        citations=[
            Citation(
                source_filename="b.txt",
                snippet="bravo",
                source_path="/docs/b.txt",
                chunk_id="b",
                ordinal=2,
            ),
            Citation(
                source_filename="a.txt",
                snippet="alpha",
                source_path="/docs/a.txt",
                chunk_id="a",
                ordinal=1,
            ),
        ],
    )
    repo.append_user_message(
        conversation_id="c1",
        message_id="u2",
        content="Follow?",
        created_at=base + timedelta(seconds=3),
    )

    detail = repo.get_conversation(conversation_id="c1")

    assert detail is not None
    assert detail.id == "c1"
    assert [message.id for message in detail.messages] == ["u1", "a1", "u2"]
    assert [message.ordinal for message in detail.messages] == [0, 1, 2]
    assert [citation.source_filename for citation in detail.messages[1].citations] == [
        "b.txt",
        "a.txt",
    ]


def test_sqlite_conversation_repository__get_conversation_missing__returns_none(
    tmp_path: Path,
) -> None:
    repo, _ = _repo(tmp_path)

    assert repo.get_conversation(conversation_id="missing") is None


def test_sqlite_conversation_repository__delete_conversation__removes_parent_messages_and_citations__ac_003_004_001(
    tmp_path: Path,
) -> None:
    repo, db_path = _repo(tmp_path)
    base = datetime(2026, 5, 15, 12, 0, 0, tzinfo=UTC)

    repo.create_conversation(conversation_id="delete-me", now=base)
    repo.append_user_message(
        conversation_id="delete-me",
        message_id="delete-u1",
        content="Delete?",
        created_at=base,
    )
    repo.append_assistant_message(
        conversation_id="delete-me",
        message_id="delete-a1",
        content="Yes.",
        status="complete",
        created_at=base,
        citations=[
            Citation(
                source_filename="a.txt",
                snippet="alpha",
                source_path="/docs/a.txt",
                chunk_id="a",
                ordinal=1,
            )
        ],
    )
    repo.create_conversation(conversation_id="keep-me", now=base)
    repo.append_user_message(
        conversation_id="keep-me",
        message_id="keep-u1",
        content="Keep?",
        created_at=base,
    )

    assert repo.delete_conversation(conversation_id="delete-me") is True

    conn = connect(db_path)
    try:
        conversations = conn.execute(
            "SELECT id FROM conversations ORDER BY id"
        ).fetchall()
        messages = conn.execute("SELECT id FROM messages ORDER BY id").fetchall()
        citations = conn.execute("SELECT message_id FROM citations").fetchall()
    finally:
        conn.close()
    assert [row["id"] for row in conversations] == ["keep-me"]
    assert [row["id"] for row in messages] == ["keep-u1"]
    assert citations == []


def test_sqlite_conversation_repository__delete_conversation_missing__returns_false(
    tmp_path: Path,
) -> None:
    repo, _ = _repo(tmp_path)

    assert repo.delete_conversation(conversation_id="missing") is False
