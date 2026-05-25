"""Conversation domain models."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from local_rag.domain.citation import Citation

MessageStatus = Literal["complete", "stopped", "errored"]
MessageRole = Literal["user", "assistant"]


@dataclass(frozen=True, slots=True)
class PersistedMessage:
    """A message in a persisted conversation."""

    id: str
    conversation_id: str
    role: MessageRole
    content: str
    created_at: datetime
    status: MessageStatus
    ordinal: int
    citations: list[Citation] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Conversation:
    """A conversation with timestamps."""

    id: str
    created_at: datetime
    last_message_at: datetime


@dataclass(frozen=True, slots=True)
class ConversationSummary:
    """Summary of a conversation with title and timestamp."""

    id: str
    title: str
    last_message_at: datetime


@dataclass(frozen=True, slots=True)
class ConversationDetail:
    """Full conversation details including all messages."""

    id: str
    created_at: datetime
    last_message_at: datetime
    messages: list[PersistedMessage]
