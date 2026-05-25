"""Select and persist the active chat model."""

from local_rag.application.ports.app_settings_repository import (
    AppSettingsRepositoryPort,
)


class SelectChatModel:
    """Use case for selecting and storing the active chat model."""

    _KEY = "chat_model"

    def __init__(self, *, repo: AppSettingsRepositoryPort) -> None:
        """Initialize the select chat model use case."""
        self._repo = repo

    def __call__(self, *, name: str) -> None:
        """Persist the selected chat model name."""
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("model name required")
        self._repo.set(key=self._KEY, value=cleaned)
