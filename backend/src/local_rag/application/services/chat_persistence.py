"""Chat persistence service."""

import uuid
from dataclasses import dataclass

from local_rag.application.ports.clock import ClockPort
from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryError,
    ConversationRepositoryPort,
)
from local_rag.domain.citation import Citation
from local_rag.domain.conversation import MessageStatus


@dataclass(slots=True)
class ChatPersistenceSession:
    """Session for persisting chat messages to storage."""

    repository: ConversationRepositoryPort
    clock: ClockPort
    conversation_id: str
    _conversation_created: bool = False
    _disabled: bool = False

    @property
    def saving_unavailable(self) -> bool:
        """Check if saving is unavailable due to repository errors."""
        return self._disabled

    def save_user_message(self, *, message_id: str, content: str) -> None:
        """Save a user message to the conversation."""
        if self._disabled:
            return
        try:
            now = self.clock.now()
            if not self._conversation_created:
                self.repository.create_conversation(
                    conversation_id=self.conversation_id, now=now
                )
                self._conversation_created = True
            self.repository.append_user_message(
                conversation_id=self.conversation_id,
                message_id=message_id,
                content=content,
                created_at=now,
            )
        except ConversationRepositoryError:
            self._disabled = True

    def save_assistant_message(
        self,
        *,
        message_id: str,
        content: str,
        status: MessageStatus,
        citations: list[Citation],
    ) -> None:
        """Save an assistant message to the conversation."""
        if self._disabled:
            return
        try:
            self.repository.append_assistant_message(
                conversation_id=self.conversation_id,
                message_id=message_id,
                content=content,
                status=status,
                created_at=self.clock.now(),
                citations=citations,
            )
        except ConversationRepositoryError:
            self._disabled = True


def open_session(
    *,
    repository: ConversationRepositoryPort,
    clock: ClockPort,
    conversation_id: str | None,
) -> ChatPersistenceSession:
    """Open a new chat persistence session."""
    cid = conversation_id or uuid.uuid4().hex
    session = ChatPersistenceSession(
        repository=repository,
        clock=clock,
        conversation_id=cid,
    )
    if conversation_id is not None:
        session._conversation_created = True
    return session
