"""Chat cancellation registry service."""

import threading
from dataclasses import dataclass
from typing import Literal

StopGenerationResult = Literal["active", "finished", "not_found"]


@dataclass(frozen=True, slots=True)
class ChatCancellationHandle:
    """Handle for cancelling a chat message generation."""

    message_id: str
    cancelled: threading.Event


class ChatCancellationRegistry:
    """Registry for managing chat message generation cancellations."""

    def __init__(self) -> None:
        """Initialize the registry."""
        self._lock = threading.Lock()
        self._handles: dict[str, ChatCancellationHandle] = {}
        self._finished: set[str] = set()

    def register(self, message_id: str) -> ChatCancellationHandle:
        """Register a message for cancellation tracking."""
        with self._lock:
            if message_id in self._handles:
                raise ValueError("message_id already registered")
            self._finished.discard(message_id)
            handle = ChatCancellationHandle(
                message_id=message_id,
                cancelled=threading.Event(),
            )
            self._handles[message_id] = handle
            return handle

    def unregister(self, message_id: str) -> None:
        """Unregister a message and mark it as finished."""
        with self._lock:
            if self._handles.pop(message_id, None) is not None:
                self._finished.add(message_id)

    def get(self, message_id: str) -> ChatCancellationHandle | None:
        """Get the cancellation handle for a message."""
        with self._lock:
            return self._handles.get(message_id)

    def stop(self, message_id: str) -> StopGenerationResult:
        """Request cancellation of a message's generation."""
        with self._lock:
            handle = self._handles.get(message_id)
            if handle is not None:
                handle.cancelled.set()
                return "active"
            if message_id in self._finished:
                return "finished"
            return "not_found"
