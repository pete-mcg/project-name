from typing import Literal

from pydantic import BaseModel, Field


class ChatHistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatMessageRequest(BaseModel):
    conversation_id: str | None = None
    question: str
    history: list[ChatHistoryMessage] = Field(default_factory=list)


class ChatTokenEventPayload(BaseModel):
    message_id: str
    token: str
    conversation_id: str | None = None


class ChatCitationEventPayload(BaseModel):
    message_id: str
    source_filename: str
    snippet: str
    source_path: str
    chunk_id: str
    ordinal: int | None


class ChatErrorEventPayload(BaseModel):
    code: str
    message: str
    recoverable: bool
    hint: str | None = None


class ChatDoneEventPayload(BaseModel):
    message_id: str
    status: Literal["complete", "stopped"]


class ChatWarningEventPayload(BaseModel):
    code: str
    message: str
