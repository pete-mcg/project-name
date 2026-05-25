"""Application settings repository infrastructure port."""

from typing import Protocol


class AppSettingsRepositoryPort(Protocol):
    """Persistence adapter for application settings."""

    def get(self, *, key: str) -> str | None:
        """Retrieve a setting value by key."""
        ...

    def set(self, *, key: str, value: str) -> None:
        """Store a setting value by key."""
        ...
