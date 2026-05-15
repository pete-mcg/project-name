import sqlite3
from collections.abc import Callable
from datetime import datetime

from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryError,
)
from local_rag.domain.citation import Citation
from local_rag.domain.conversation import MessageStatus

ConnectionFactory = Callable[[], sqlite3.Connection]


class SqliteConversationRepository:
    def __init__(self, connect: ConnectionFactory) -> None:
        self._connect = connect

    def create_conversation(self, *, conversation_id: str, now: datetime) -> None:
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
        try:
            conn = self._connect()
            try:
                with conn:
                    next_ordinal_row = conn.execute(
                        "SELECT COALESCE(MAX(ordinal) + 1, 0) AS next_ordinal "
                        "FROM messages WHERE conversation_id = ?",
                        (conversation_id,),
                    ).fetchone()
                    next_ordinal = next_ordinal_row["next_ordinal"]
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
            finally:
                conn.close()
        except sqlite3.Error as exc:
            raise ConversationRepositoryError(
                f"Failed to append {role} message to conversation {conversation_id!r}"
            ) from exc
