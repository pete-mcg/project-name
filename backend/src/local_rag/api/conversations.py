"""Conversations API router for managing chat history."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from local_rag.api.deps import (
    get_delete_conversation,
    get_get_conversation,
    get_list_conversations,
)
from local_rag.api.schemas.conversations import (
    ConversationCitationResponse,
    ConversationDetailResponse,
    ConversationMessageResponse,
    ConversationSummaryResponse,
)
from local_rag.application.ports.conversation_repository import (
    ConversationCorruptError,
    ConversationRepositoryError,
)
from local_rag.application.use_cases.delete_conversation import DeleteConversation
from local_rag.application.use_cases.get_conversation import GetConversation
from local_rag.application.use_cases.list_conversations import ListConversations
from local_rag.domain.conversation import ConversationDetail, PersistedMessage

router = APIRouter(prefix="/conversations", tags=["conversations"])

ListConversationsDep = Annotated[ListConversations, Depends(get_list_conversations)]
GetConversationDep = Annotated[GetConversation, Depends(get_get_conversation)]
DeleteConversationDep = Annotated[DeleteConversation, Depends(get_delete_conversation)]


@router.get("", response_model=list[ConversationSummaryResponse])
def list_conversations(
    use_case: ListConversationsDep,
) -> list[ConversationSummaryResponse]:
    """List all saved conversations."""
    try:
        return [
            ConversationSummaryResponse(
                id=conversation.id,
                title=conversation.title,
                last_message_at=conversation.last_message_at,
            )
            for conversation in use_case()
        ]
    except ConversationRepositoryError as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "conversation_cannot_be_loaded",
                "message": "Conversation history cannot be loaded.",
            },
        ) from exc


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: str,
    use_case: GetConversationDep,
) -> ConversationDetailResponse:
    """Get the full details of a conversation."""
    try:
        detail = use_case(conversation_id=conversation_id)
    except (ConversationCorruptError, ConversationRepositoryError) as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "conversation_cannot_be_loaded",
                "message": "Conversation cannot be loaded.",
            },
        ) from exc
    if detail is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "conversation_not_found",
                "message": "Conversation not found.",
            },
        )
    return _detail_response(detail)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    use_case: DeleteConversationDep,
) -> Response:
    """Delete a conversation."""
    try:
        deleted = use_case(conversation_id=conversation_id)
    except ConversationRepositoryError as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "conversation_delete_failed",
                "message": "Conversation deletion failed.",
            },
        ) from exc
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "conversation_not_found",
                "message": "Conversation not found.",
            },
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _detail_response(detail: ConversationDetail) -> ConversationDetailResponse:
    """Convert a ConversationDetail domain object to a response."""
    return ConversationDetailResponse(
        id=detail.id,
        created_at=detail.created_at,
        last_message_at=detail.last_message_at,
        messages=[_message_response(message) for message in detail.messages],
    )


def _message_response(message: PersistedMessage) -> ConversationMessageResponse:
    """Convert a PersistedMessage domain object to a response."""
    return ConversationMessageResponse(
        id=message.id,
        role=message.role,
        content=message.content,
        created_at=message.created_at,
        status=message.status,
        citations=[
            ConversationCitationResponse(
                source_filename=citation.source_filename,
                snippet=citation.snippet,
                source_path=citation.source_path,
                chunk_id=citation.chunk_id,
                ordinal=citation.ordinal,
            )
            for citation in message.citations
        ],
    )
