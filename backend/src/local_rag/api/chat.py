import uuid
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response, StreamingResponse

from local_rag.api.deps import (
    get_answer_question,
    get_chat_cancellation_registry,
    get_indexing_scheduler,
    get_queryable_document_count,
)
from local_rag.api.schemas.chat import (
    ChatCitationEventPayload,
    ChatDoneEventPayload,
    ChatErrorEventPayload,
    ChatMessageRequest,
    ChatTokenEventPayload,
)
from local_rag.api.sse import format_sse
from local_rag.application.errors import QuestionTooLargeError
from local_rag.application.ports.chat_model import ChatModelError
from local_rag.application.services.chat_cancellation_registry import ChatCancellationRegistry
from local_rag.application.services.indexing_scheduler import IndexingScheduler
from local_rag.application.use_cases.answer_question import AnswerQuestion, ChatMessage

router = APIRouter(prefix="/chat", tags=["chat"])

AnswerQuestionDep = Annotated[AnswerQuestion, Depends(get_answer_question)]
ChatCancellationRegistryDep = Annotated[
    ChatCancellationRegistry,
    Depends(get_chat_cancellation_registry),
]
IndexingSchedulerDep = Annotated[IndexingScheduler, Depends(get_indexing_scheduler)]
QueryableDocumentCountDep = Annotated[int, Depends(get_queryable_document_count)]


@router.post("/messages")
def create_chat_message(
    payload: ChatMessageRequest,
    answer_question: AnswerQuestionDep,
    registry: ChatCancellationRegistryDep,
    scheduler: IndexingSchedulerDep,
    queryable_document_count: QueryableDocumentCountDep,
) -> StreamingResponse:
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

    message_id = uuid.uuid4().hex
    conversation_history = [
        ChatMessage(role=item.role, content=item.content) for item in payload.history
    ]
    return StreamingResponse(
        _stream_chat(
            message_id=message_id,
            question=payload.question,
            conversation_history=conversation_history,
            answer_question=answer_question,
            registry=registry,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )


@router.post("/messages/{message_id}/stop", status_code=204)
def stop_chat_message(
    message_id: str,
    registry: ChatCancellationRegistryDep,
) -> Response:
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
    answer_question: AnswerQuestion,
    registry: ChatCancellationRegistry,
) -> Iterator[str]:
    handle = registry.register(message_id)
    try:
        yield format_sse(
            "token",
            ChatTokenEventPayload(message_id=message_id, token=""),
        )
        if handle.cancelled.is_set():
            yield format_sse(
                "done",
                ChatDoneEventPayload(message_id=message_id, status="stopped"),
            )
            return
        try:
            result = answer_question(
                question=question,
                conversation_history=conversation_history,
                cancellation_event=handle.cancelled,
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
            return
        for token in result.answer_tokens_stream:
            if handle.cancelled.is_set():
                break
            yield format_sse(
                "token",
                ChatTokenEventPayload(message_id=message_id, token=token),
            )
            if handle.cancelled.is_set():
                break
        if handle.cancelled.is_set():
            yield format_sse(
                "done",
                ChatDoneEventPayload(message_id=message_id, status="stopped"),
            )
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
    except ChatModelError:
        if handle.cancelled.is_set():
            yield format_sse(
                "done",
                ChatDoneEventPayload(message_id=message_id, status="stopped"),
            )
            return
        yield format_sse(
            "error",
            ChatErrorEventPayload(
                code="llm_stream_lost",
                message="Local model stream was interrupted.",
                recoverable=True,
            ),
        )
    finally:
        registry.unregister(message_id)
