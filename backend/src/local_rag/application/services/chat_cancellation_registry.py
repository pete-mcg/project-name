import threading
from dataclasses import dataclass
from typing import Literal

StopGenerationResult = Literal["active", "finished", "not_found"]


@dataclass(frozen=True, slots=True)
class ChatCancellationHandle:
    message_id: str
    cancelled: threading.Event


class ChatCancellationRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._handles: dict[str, ChatCancellationHandle] = {}
        self._finished: set[str] = set()

    def register(self, message_id: str) -> ChatCancellationHandle:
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
        with self._lock:
            if self._handles.pop(message_id, None) is not None:
                self._finished.add(message_id)

    def get(self, message_id: str) -> ChatCancellationHandle | None:
        with self._lock:
            return self._handles.get(message_id)

    def stop(self, message_id: str) -> StopGenerationResult:
        with self._lock:
            handle = self._handles.get(message_id)
            if handle is not None:
                handle.cancelled.set()
                return "active"
            if message_id in self._finished:
                return "finished"
            return "not_found"
