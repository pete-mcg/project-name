"""LLM runtime status check infrastructure port."""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class LlmRuntimeStatus:
    """Status information for an LLM inference runtime."""

    reachable: bool
    start_command: str
    models: tuple[str, ...] = field(default_factory=tuple)
    error_detail: str | None = None


class LlmRuntimeStatusPort(Protocol):
    """LLM runtime availability checker adapter port."""

    def check(self) -> LlmRuntimeStatus:
        """Check if the LLM runtime is available and list models."""
        ...
