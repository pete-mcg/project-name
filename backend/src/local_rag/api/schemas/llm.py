from pydantic import BaseModel


class LlmStatusResponse(BaseModel):
    reachable: bool
    models: list[str]
    start_command: str
    error: str | None = None
