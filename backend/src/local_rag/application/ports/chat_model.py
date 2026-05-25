"""Chat model inference infrastructure port."""

import threading
from collections.abc import Iterable
from typing import Protocol


class ChatModelError(Exception):
    """Base exception for chat model errors."""


class ModelNotAvailableError(ChatModelError):
    """Raised when a specified model cannot be loaded or respond."""

    def __init__(self, *, model_name: str) -> None:
        """Initialize with the unavailable model name."""
        super().__init__(f"Model '{model_name}' failed to load or respond.")
        self.model_name = model_name


class ChatModelPort(Protocol):
    """Chat model inference adapter port for streaming responses."""

    def stream(
        self,
        *,
        prompt: str,
        cancellation_event: threading.Event | None = None,
        model: str | None = None,
    ) -> Iterable[str]:
        """Stream text completions for a prompt, optionally cancellable."""
        ...
