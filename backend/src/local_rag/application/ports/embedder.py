from typing import Protocol


class EmbedderError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class EmbedderPort(Protocol):
    def embed(self, *, texts: list[str]) -> list[list[float]]: ...
