"""List the available chat models from the LLM runtime."""

from dataclasses import dataclass

from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatusPort


@dataclass(frozen=True, slots=True)
class AvailableChatModels:
    """Information about available chat models and runtime status."""

    reachable: bool
    models: tuple[str, ...]
    start_command: str


class ListAvailableChatModels:
    """Use case for listing available chat models from the LLM runtime."""

    def __init__(self, *, probe: LlmRuntimeStatusPort) -> None:
        """Initialize the list available chat models use case."""
        self._probe = probe

    def __call__(self) -> AvailableChatModels:
        """Return available chat models and LLM runtime status."""
        status = self._probe.check()
        return AvailableChatModels(
            reachable=status.reachable,
            models=status.models,
            start_command=status.start_command,
        )
