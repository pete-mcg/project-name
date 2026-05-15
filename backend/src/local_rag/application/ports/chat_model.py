import threading
from collections.abc import Iterable
from typing import Protocol


class ChatModelError(Exception):
    pass


class ModelNotAvailableError(ChatModelError):
    def __init__(self, *, model_name: str) -> None:
        super().__init__(f"Model '{model_name}' failed to load or respond.")
        self.model_name = model_name


class ChatModelPort(Protocol):
    def stream(
        self,
        *,
        prompt: str,
        cancellation_event: threading.Event | None = None,
        model: str | None = None,
    ) -> Iterable[str]: ...
