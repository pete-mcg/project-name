import threading
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ChatCancellationHandle:
    message_id: str
    cancelled: threading.Event


class ChatCancellationRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._handles: dict[str, ChatCancellationHandle] = {}

    def register(self, message_id: str) -> ChatCancellationHandle:
        with self._lock:
            if message_id in self._handles:
                raise ValueError("message_id already registered")
            handle = ChatCancellationHandle(
                message_id=message_id,
                cancelled=threading.Event(),
            )
            self._handles[message_id] = handle
            return handle

    def unregister(self, message_id: str) -> None:
        with self._lock:
            self._handles.pop(message_id, None)

    def get(self, message_id: str) -> ChatCancellationHandle | None:
        with self._lock:
            return self._handles.get(message_id)
