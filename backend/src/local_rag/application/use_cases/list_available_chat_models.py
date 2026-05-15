from dataclasses import dataclass

from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatusPort


@dataclass(frozen=True, slots=True)
class AvailableChatModels:
    reachable: bool
    models: tuple[str, ...]
    start_command: str


class ListAvailableChatModels:
    def __init__(self, *, probe: LlmRuntimeStatusPort) -> None:
        self._probe = probe

    def __call__(self) -> AvailableChatModels:
        status = self._probe.check()
        return AvailableChatModels(
            reachable=status.reachable,
            models=status.models,
            start_command=status.start_command,
        )
