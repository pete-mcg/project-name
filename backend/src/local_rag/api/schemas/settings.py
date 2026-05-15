from pydantic import BaseModel


class ChatModelResponse(BaseModel):
    name: str


class ChatModelUpdateRequest(BaseModel):
    name: str


class AvailableChatModelsResponse(BaseModel):
    reachable: bool
    models: list[str]
    start_command: str
