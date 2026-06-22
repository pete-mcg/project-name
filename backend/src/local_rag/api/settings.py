"""Settings API router for managing application configuration."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from local_rag.api.deps import (
    get_get_selected_chat_model,
    get_list_available_chat_models,
    get_select_chat_model,
)
from local_rag.api.schemas.settings import (
    AvailableChatModelsResponse,
    ChatModelResponse,
    ChatModelUpdateRequest,
)
from local_rag.application.use_cases.get_selected_chat_model import (
    GetSelectedChatModel,
)
from local_rag.application.use_cases.list_available_chat_models import (
    ListAvailableChatModels,
)
from local_rag.application.use_cases.select_chat_model import SelectChatModel

router = APIRouter(prefix="/settings", tags=["settings"])

GetSelectedChatModelDep = Annotated[
    GetSelectedChatModel, Depends(get_get_selected_chat_model)
]
SelectChatModelDep = Annotated[SelectChatModel, Depends(get_select_chat_model)]
ListAvailableChatModelsDep = Annotated[
    ListAvailableChatModels, Depends(get_list_available_chat_models)
]


@router.get("/chat-model", response_model=ChatModelResponse)
def get_chat_model(get_selected: GetSelectedChatModelDep) -> ChatModelResponse:
    """Get the currently selected chat model."""
    return ChatModelResponse(name=get_selected())


@router.put("/chat-model", response_model=ChatModelResponse)
def put_chat_model(
    payload: ChatModelUpdateRequest,
    select: SelectChatModelDep,
    get_selected: GetSelectedChatModelDep,
) -> ChatModelResponse:
    """Update the selected chat model."""
    try:
        select(name=payload.name)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "invalid_model_name", "message": str(exc)},
        ) from exc
    return ChatModelResponse(name=get_selected())


@router.get("/chat-model/available", response_model=AvailableChatModelsResponse)
def get_available_chat_models(
    list_available: ListAvailableChatModelsDep,
) -> AvailableChatModelsResponse:
    """List available chat models from the LLM runtime."""
    result = list_available()
    return AvailableChatModelsResponse(
        reachable=result.reachable,
        models=list(result.models),
        start_command=result.start_command,
    )
