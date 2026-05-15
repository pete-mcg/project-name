from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class LlmRuntimeStatus:
    reachable: bool
    start_command: str
    models: tuple[str, ...] = field(default_factory=tuple)
    error_detail: str | None = None


class LlmRuntimeStatusPort(Protocol):
    def check(self) -> LlmRuntimeStatus: ...
