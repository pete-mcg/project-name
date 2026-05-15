from collections.abc import Iterable
from typing import Protocol


class ChatModelError(Exception):
    pass


class ChatModelPort(Protocol):
    def stream(self, *, prompt: str) -> Iterable[str]: ...
