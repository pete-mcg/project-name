from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from local_rag.domain.citation import Citation

MessageStatus = Literal["complete", "stopped", "errored"]
MessageRole = Literal["user", "assistant"]


@dataclass(frozen=True, slots=True)
class PersistedMessage:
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
    id: str
    created_at: datetime
    last_message_at: datetime


@dataclass(frozen=True, slots=True)
class ConversationSummary:
    id: str
    title: str
    last_message_at: datetime


@dataclass(frozen=True, slots=True)
class ConversationDetail:
    id: str
    created_at: datetime
    last_message_at: datetime
    messages: list[PersistedMessage]
