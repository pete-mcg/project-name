from local_rag.application.ports.app_settings_repository import (
    AppSettingsRepositoryPort,
)


class SelectChatModel:
    _KEY = "chat_model"

    def __init__(self, *, repo: AppSettingsRepositoryPort) -> None:
        self._repo = repo

    def __call__(self, *, name: str) -> None:
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("model name required")
        self._repo.set(key=self._KEY, value=cleaned)
