"""SQLite-backed conversation and message repository."""

import sqlite3
from collections.abc import Callable
from datetime import datetime
from typing import cast

from local_rag.application.ports.conversation_repository import (
    ConversationCorruptError,
    ConversationRepositoryError,
)
from local_rag.domain.citation import Citation
from local_rag.domain.conversation import (
    ConversationDetail,
    ConversationSummary,
    MessageRole,
    MessageStatus,
    PersistedMessage,
)

ConnectionFactory = Callable[[], sqlite3.Connection]
TITLE_LIMIT = 80


class SqliteConversationRepository:
    """Persists and retrieves conversations with messages and citations."""

    def __init__(self, connect: ConnectionFactory) -> None:
        """Initialize repository with database connection factory."""
        self._connect = connect

    def create_conversation(self, *, conversation_id: str, now: datetime) -> None:
        """Create a new conversation."""
        try:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(
                        "INSERT INTO conversations(id, created_at, last_message_at) "
                        "VALUES (?, ?, ?)",
                        (conversation_id, now.isoformat(), now.isoformat()),
                    )
            finally:
                conn.close()
        except sqlite3.Error as exc:
            raise ConversationRepositoryError(
                f"Failed to create conversation {conversation_id!r}"
            ) from exc

    def append_user_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: str,
        created_at: datetime,
    ) -> None:
        """Add a user message to a conversation."""
        self._append_message(
            conversation_id=conversation_id,
            message_id=message_id,
            role="user",
            content=content,
            status="complete",
            created_at=created_at,
            citations=[],
        )

    def append_assistant_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: str,
        status: MessageStatus,
        created_at: datetime,
        citations: list[Citation],
    ) -> None:
        """Add an assistant message with citations to a conversation."""
        self._append_message(
            conversation_id=conversation_id,
            message_id=message_id,
            role="assistant",
            content=content,
            status=status,
            created_at=created_at,
            citations=citations,
        )

    def conversation_exists(self, *, conversation_id: str) -> bool:
        """Check if a conversation exists."""
        try:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT 1 FROM conversations WHERE id = ?",
                    (conversation_id,),
                ).fetchone()
            finally:
                conn.close()
        except sqlite3.Error as exc:
            raise ConversationRepositoryError(
                f"Failed to check conversation {conversation_id!r}"
            ) from exc
        return row is not None

    def list_conversations(self) -> list[ConversationSummary]:
        """List all conversations with derived titles and last message timestamp."""
        try:
            conn = self._connect()
            try:
                rows = conn.execute(
                    """
                    SELECT c.id, m.content AS title_source, c.last_message_at
                    FROM conversations c
                    JOIN messages m
                      ON m.id = (
                        SELECT first_user.id
                        FROM messages first_user
                        WHERE first_user.conversation_id = c.id
                          AND first_user.role = 'user'
                        ORDER BY first_user.ordinal ASC
                        LIMIT 1
                      )
                    ORDER BY c.last_message_at DESC
                    """
                ).fetchall()
            finally:
                conn.close()
            return [
                ConversationSummary(
                    id=row["id"],
                    title=_conversation_title(row["title_source"]),
                    last_message_at=datetime.fromisoformat(row["last_message_at"]),
                )
                for row in rows
            ]
        except (sqlite3.Error, ValueError) as exc:
            raise ConversationRepositoryError("Failed to list conversations") from exc

    def get_conversation(self, *, conversation_id: str) -> ConversationDetail | None:
        """Retrieve a conversation with all messages and citations in order."""
        try:
            rows = self._fetch_conversation_rows(conversation_id)
            if rows is None:
                return None
            conversation_row, message_rows, citations_by_message = rows
            return _conversation_detail(
                conversation_row, message_rows, citations_by_message
            )
        except ConversationCorruptError:
            raise
        except sqlite3.Error as exc:
            raise ConversationRepositoryError(
                f"Failed to get conversation {conversation_id!r}"
            ) from exc
        except (KeyError, ValueError, TypeError) as exc:
            raise ConversationCorruptError(
                f"Conversation {conversation_id!r} cannot be loaded"
            ) from exc

    def delete_conversation(self, *, conversation_id: str) -> bool:
        """Delete a conversation and all its messages and citations."""
        try:
            conn = self._connect()
            try:
                with conn:
                    result = conn.execute(
                        "DELETE FROM conversations WHERE id = ?",
                        (conversation_id,),
                    )
            finally:
                conn.close()
        except sqlite3.Error as exc:
            raise ConversationRepositoryError(
                f"Failed to delete conversation {conversation_id!r}"
            ) from exc
        return result.rowcount > 0

    def _append_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        role: str,
        content: str,
        status: MessageStatus,
        created_at: datetime,
        citations: list[Citation],
    ) -> None:
        """Insert a message with citations and update conversation timestamp."""
        try:
            conn = self._connect()
            try:
                with conn:
                    self._insert_message(
                        conn=conn,
                        conversation_id=conversation_id,
                        message_id=message_id,
                        role=role,
                        content=content,
                        status=status,
                        created_at=created_at,
                        citations=citations,
                    )
            finally:
                conn.close()
        except sqlite3.Error as exc:
            raise ConversationRepositoryError(
                f"Failed to append {role} message to conversation {conversation_id!r}"
            ) from exc

    def _fetch_conversation_rows(
        self,
        conversation_id: str,
    ) -> tuple[sqlite3.Row, list[sqlite3.Row], dict[str, list[Citation]]] | None:
        conn = self._connect()
        try:
            conversation_row = conn.execute(
                "SELECT id, created_at, last_message_at FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if conversation_row is None:
                return None
            message_rows = conn.execute(
                "SELECT id, conversation_id, role, content, created_at, status, ordinal "
                "FROM messages WHERE conversation_id = ? ORDER BY ordinal ASC",
                (conversation_id,),
            ).fetchall()
            citations_by_message = _load_citations(
                conn, [row["id"] for row in message_rows]
            )
            return conversation_row, message_rows, citations_by_message
        finally:
            conn.close()

    def _insert_message(
        self,
        *,
        conn: sqlite3.Connection,
        conversation_id: str,
        message_id: str,
        role: str,
        content: str,
        status: MessageStatus,
        created_at: datetime,
        citations: list[Citation],
    ) -> None:
        next_ordinal = _next_message_ordinal(conn, conversation_id)
        conn.execute(
            "INSERT INTO messages(id, conversation_id, role, content, "
            "created_at, status, ordinal) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                message_id,
                conversation_id,
                role,
                content,
                created_at.isoformat(),
                status,
                next_ordinal,
            ),
        )
        parent_updated = conn.execute(
            "UPDATE conversations SET last_message_at = ? WHERE id = ?",
            (created_at.isoformat(), conversation_id),
        ).rowcount
        if parent_updated == 0:
            raise sqlite3.IntegrityError(f"No parent conversation {conversation_id!r}")
        _insert_citations(conn, message_id=message_id, citations=citations)


def _conversation_title(content: str) -> str:
    """Derive a conversation title from the first user message, truncated if needed."""
    normalized = " ".join(content.split())
    if normalized == "":
        return "(untitled)"
    if len(normalized) > TITLE_LIMIT:
        return f"{normalized[: TITLE_LIMIT - 3]}..."
    return normalized


def _load_citations(
    conn: sqlite3.Connection,
    message_ids: list[str],
) -> dict[str, list[Citation]]:
    citations_by_message: dict[str, list[Citation]] = {
        message_id: [] for message_id in message_ids
    }
    if not message_ids:
        return citations_by_message
    placeholders = ",".join("?" for _ in message_ids)
    citation_rows = conn.execute(
        "SELECT message_id, source_filename, snippet, source_path, chunk_id, "
        f"ordinal FROM citations WHERE message_id IN ({placeholders}) "
        "ORDER BY citation_index ASC",
        message_ids,
    ).fetchall()
    for row in citation_rows:
        citations_by_message[row["message_id"]].append(_citation_from_row(row))
    return citations_by_message


def _conversation_detail(
    conversation_row: sqlite3.Row,
    message_rows: list[sqlite3.Row],
    citations_by_message: dict[str, list[Citation]],
) -> ConversationDetail:
    return ConversationDetail(
        id=conversation_row["id"],
        created_at=datetime.fromisoformat(conversation_row["created_at"]),
        last_message_at=datetime.fromisoformat(conversation_row["last_message_at"]),
        messages=[
            _persisted_message_from_row(row, citations_by_message[row["id"]])
            for row in message_rows
        ],
    )


def _persisted_message_from_row(
    row: sqlite3.Row,
    citations: list[Citation],
) -> PersistedMessage:
    return PersistedMessage(
        id=row["id"],
        conversation_id=row["conversation_id"],
        role=_parse_role(row["role"]),
        content=row["content"],
        created_at=datetime.fromisoformat(row["created_at"]),
        status=_parse_status(row["status"]),
        ordinal=row["ordinal"],
        citations=list(citations),
    )


def _citation_from_row(row: sqlite3.Row) -> Citation:
    return Citation(
        source_filename=row["source_filename"],
        snippet=row["snippet"],
        source_path=row["source_path"],
        chunk_id=row["chunk_id"],
        ordinal=row["ordinal"],
    )


def _next_message_ordinal(conn: sqlite3.Connection, conversation_id: str) -> int:
    row = conn.execute(
        "SELECT COALESCE(MAX(ordinal) + 1, 0) AS next_ordinal "
        "FROM messages WHERE conversation_id = ?",
        (conversation_id,),
    ).fetchone()
    return row["next_ordinal"]


def _insert_citations(
    conn: sqlite3.Connection,
    *,
    message_id: str,
    citations: list[Citation],
) -> None:
    for index, citation in enumerate(citations, start=1):
        conn.execute(
            "INSERT INTO citations(message_id, source_filename, snippet, "
            "source_path, chunk_id, ordinal, citation_index) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                message_id,
                citation.source_filename,
                citation.snippet,
                citation.source_path,
                citation.chunk_id,
                citation.ordinal,
                index,
            ),
        )


def _parse_role(value: str) -> MessageRole:
    """Parse and validate a message role string."""
    if value not in {"user", "assistant"}:
        raise ConversationCorruptError(f"Invalid message role {value!r}")
    return cast(MessageRole, value)


def _parse_status(value: str) -> MessageStatus:
    """Parse and validate a message status string."""
    if value not in {"complete", "stopped", "errored"}:
        raise ConversationCorruptError(f"Invalid message status {value!r}")
    return cast(MessageStatus, value)
