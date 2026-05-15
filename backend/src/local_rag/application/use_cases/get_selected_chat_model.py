from local_rag.application.ports.app_settings_repository import (
    AppSettingsRepositoryPort,
)


class GetSelectedChatModel:
    _KEY = "chat_model"

    def __init__(self, *, repo: AppSettingsRepositoryPort, default: str) -> None:
        self._repo = repo
        self._default = default

    def __call__(self) -> str:
        return self._repo.get(key=self._KEY) or self._default
