"""Chat API router for answering questions and managing messages."""

import threading
import uuid
from collections.abc import Iterator
from typing import Annotated, Protocol

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response, StreamingResponse

from local_rag.api.deps import (
    ChatPersistenceFactory,
    get_answer_question,
    get_chat_cancellation_registry,
    get_chat_persistence_factory,
    get_get_selected_chat_model,
    get_indexing_scheduler,
    get_llm_runtime_status_probe,
    get_queryable_document_count,
)
from local_rag.api.schemas.chat import (
    ChatCitationEventPayload,
    ChatDoneEventPayload,
    ChatErrorEventPayload,
    ChatMessageRequest,
    ChatTokenEventPayload,
    ChatWarningEventPayload,
)
from local_rag.api.sse import format_sse
from local_rag.application.errors import QuestionTooLargeError
from local_rag.application.ports.chat_model import (
    ChatModelError,
    ModelNotAvailableError,
)
from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatusPort
from local_rag.application.services.chat_cancellation_registry import ChatCancellationRegistry
from local_rag.application.services.chat_persistence import ChatPersistenceSession
from local_rag.application.services.indexing_scheduler import IndexingScheduler
from local_rag.application.use_cases.answer_question import (
    AnswerQuestion,
    AnswerQuestionResult,
    ChatMessage,
)
from local_rag.application.use_cases.get_selected_chat_model import (
    GetSelectedChatModel,
)
from local_rag.domain.citation import Citation
from local_rag.domain.conversation import MessageStatus

router = APIRouter(prefix="/chat", tags=["chat"])

AnswerQuestionDep = Annotated[AnswerQuestion, Depends(get_answer_question)]
ChatCancellationRegistryDep = Annotated[
    ChatCancellationRegistry,
    Depends(get_chat_cancellation_registry),
]
IndexingSchedulerDep = Annotated[IndexingScheduler, Depends(get_indexing_scheduler)]
QueryableDocumentCountDep = Annotated[int, Depends(get_queryable_document_count)]
ChatPersistenceFactoryDep = Annotated[
    ChatPersistenceFactory,
    Depends(get_chat_persistence_factory),
]
LlmRuntimeStatusProbeDep = Annotated[
    LlmRuntimeStatusPort,
    Depends(get_llm_runtime_status_probe),
]
GetSelectedChatModelDep = Annotated[
    GetSelectedChatModel,
    Depends(get_get_selected_chat_model),
]


class AnswerQuestionPort(Protocol):
    """Protocol for the AnswerQuestion use case callable."""

    def __call__(
        self,
        *,
        question: str,
        conversation_history: list[ChatMessage] | None = None,
        cancellation_event: threading.Event | None = None,
        model_name: str | None = None,
    ) -> AnswerQuestionResult:
        """Call the answer question use case."""
        ...


@router.post("/messages")
def create_chat_message(
    payload: ChatMessageRequest,
    answer_question: AnswerQuestionDep,
    registry: ChatCancellationRegistryDep,
    scheduler: IndexingSchedulerDep,
    queryable_document_count: QueryableDocumentCountDep,
    persistence_factory: ChatPersistenceFactoryDep,
    runtime_status_probe: LlmRuntimeStatusProbeDep,
    get_selected_chat_model: GetSelectedChatModelDep,
) -> StreamingResponse:
    """Create a chat message and stream the answer with citations."""
    if not payload.question.strip():
        raise HTTPException(
            status_code=400,
            detail={"code": "empty_input", "message": "Enter text first."},
        )

    if scheduler.is_running() and queryable_document_count == 0:
        return StreamingResponse(
            iter(
                [
                    format_sse(
                        "error",
                        ChatErrorEventPayload(
                            code="indexing_in_progress",
                            message="Indexing is still running. Retry once it completes.",
                            recoverable=True,
                        ),
                    )
                ]
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache"},
        )

    runtime_status = runtime_status_probe.check()
    if not runtime_status.reachable:
        return StreamingResponse(
            iter(
                [
                    format_sse(
                        "error",
                        ChatErrorEventPayload(
                            code="ollama_unreachable",
                            message="Ollama is not reachable.",
                            recoverable=True,
                            hint=runtime_status.start_command,
                        ),
                    )
                ]
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache"},
        )

    message_id = uuid.uuid4().hex
    user_message_id = uuid.uuid4().hex
    conversation_history = [
        ChatMessage(role=item.role, content=item.content) for item in payload.history
    ]
    model_name = get_selected_chat_model()

    session = persistence_factory(payload.conversation_id)
    session.save_user_message(message_id=user_message_id, content=payload.question)

    return StreamingResponse(
        _stream_chat(
            message_id=message_id,
            question=payload.question,
            conversation_history=conversation_history,
            answer_question=answer_question,
            registry=registry,
            session=session,
            runtime_status_probe=runtime_status_probe,
            model_name=model_name,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )


@router.post("/messages/{message_id}/stop", status_code=204)
def stop_chat_message(
    message_id: str,
    registry: ChatCancellationRegistryDep,
) -> Response:
    """Stop an in-flight chat message generation."""
    result = registry.stop(message_id)
    if result in {"active", "finished"}:
        return Response(status_code=204)
    raise HTTPException(
        status_code=404,
        detail={
            "code": "message_not_found",
            "message": "No in-flight or completed message exists for that id.",
        },
    )


def _stream_chat(
    *,
    message_id: str,
    question: str,
    conversation_history: list[ChatMessage],
    answer_question: AnswerQuestionPort,
    registry: ChatCancellationRegistry,
    session: ChatPersistenceSession | None = None,
    runtime_status_probe: LlmRuntimeStatusPort | None = None,
    model_name: str | None = None,
) -> Iterator[str]:
    """Stream chat answer tokens and events as server-sent events."""
    handle = registry.register(message_id)
    partial_answer: list[str] = []
    try:
        if session is not None and session.saving_unavailable:
            yield format_sse(
                "warning",
                ChatWarningEventPayload(
                    code="saving_unavailable",
                    message="Saving is unavailable for this session.",
                ),
            )
        yield format_sse(
            "token",
            _token_payload(
                message_id=message_id,
                token="",
                conversation_id=(
                    session.conversation_id
                    if session is not None and not session.saving_unavailable
                    else None
                ),
            ),
        )
        if handle.cancelled.is_set():
            yield format_sse(
                "done",
                ChatDoneEventPayload(message_id=message_id, status="stopped"),
            )
            _persist_assistant(session, message_id, partial_answer, "stopped", [])
            return
        try:
            result = answer_question(
                question=question,
                conversation_history=conversation_history,
                cancellation_event=handle.cancelled,
                model_name=model_name,
            )
        except QuestionTooLargeError as exc:
            yield format_sse(
                "error",
                ChatErrorEventPayload(
                    code="question_too_large",
                    message=str(exc),
                    recoverable=False,
                ),
            )
            _persist_assistant(session, message_id, partial_answer, "errored", [])
            return
        for token in result.answer_tokens_stream:
            if handle.cancelled.is_set():
                break
            partial_answer.append(token)
            yield format_sse(
                "token",
                _token_payload(message_id=message_id, token=token),
            )
            if handle.cancelled.is_set():
                break
        if handle.cancelled.is_set():
            yield format_sse(
                "done",
                ChatDoneEventPayload(message_id=message_id, status="stopped"),
            )
            _persist_assistant(session, message_id, partial_answer, "stopped", [])
            return
        for citation in result.citations:
            yield format_sse(
                "citation",
                ChatCitationEventPayload(
                    message_id=message_id,
                    source_filename=citation.source_filename,
                    snippet=citation.snippet,
                    source_path=citation.source_path,
                    chunk_id=citation.chunk_id,
                    ordinal=citation.ordinal,
                ),
            )
        yield format_sse(
            "done",
            ChatDoneEventPayload(message_id=message_id, status="complete"),
        )
        _persist_assistant(session, message_id, partial_answer, "complete", list(result.citations))
    except ModelNotAvailableError as exc:
        yield format_sse(
            "error",
            ChatErrorEventPayload(
                code="model_failed",
                message=f"Model '{exc.model_name}' failed to load or respond.",
                recoverable=True,
                hint=exc.model_name,
            ),
        )
        _persist_assistant(session, message_id, partial_answer, "errored", [])
        return
    except ChatModelError:
        if handle.cancelled.is_set():
            yield format_sse(
                "done",
                ChatDoneEventPayload(message_id=message_id, status="stopped"),
            )
            _persist_assistant(session, message_id, partial_answer, "stopped", [])
            return
        runtime_status = runtime_status_probe.check() if runtime_status_probe is not None else None
        if runtime_status is not None and not runtime_status.reachable:
            yield format_sse(
                "error",
                ChatErrorEventPayload(
                    code="ollama_unreachable",
                    message="Ollama is not reachable.",
                    recoverable=True,
                    hint=runtime_status.start_command,
                ),
            )
        else:
            yield format_sse(
                "error",
                ChatErrorEventPayload(
                    code="llm_stream_lost",
                    message="Local model stream was interrupted.",
                    recoverable=True,
                ),
            )
        _persist_assistant(session, message_id, partial_answer, "errored", [])
    finally:
        registry.unregister(message_id)


def _persist_assistant(
    session: ChatPersistenceSession | None,
    message_id: str,
    partial_answer: list[str],
    status: MessageStatus,
    citations: list[Citation],
) -> None:
    """Save an assistant message to the persistence session."""
    if session is None:
        return
    session.save_assistant_message(
        message_id=message_id,
        content="".join(partial_answer),
        status=status,
        citations=citations,
    )


def _token_payload(
    *,
    message_id: str,
    token: str,
    conversation_id: str | None = None,
) -> dict[str, str]:
    """Create a token event payload dictionary."""
    payload = ChatTokenEventPayload(
        message_id=message_id,
        token=token,
        conversation_id=conversation_id,
    ).model_dump(by_alias=True, mode="json", exclude_none=True)
    return payload  # type: ignore[return-value]
