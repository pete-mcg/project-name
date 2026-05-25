"""Get the currently selected chat model."""

from local_rag.application.ports.app_settings_repository import (
    AppSettingsRepositoryPort,
)


class GetSelectedChatModel:
    """Use case for retrieving the currently selected chat model."""

    _KEY = "chat_model"

    def __init__(self, *, repo: AppSettingsRepositoryPort, default: str) -> None:
        """Initialize the get selected chat model use case."""
        self._repo = repo
        self._default = default

    def __call__(self) -> str:
        """Return the selected chat model name or default."""
        return self._repo.get(key=self._KEY) or self._default
