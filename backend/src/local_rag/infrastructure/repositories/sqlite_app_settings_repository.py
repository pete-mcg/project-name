"""SQLite-backed application settings repository."""

import sqlite3
from collections.abc import Callable
from typing import override

from local_rag.application.ports.app_settings_repository import (
    AppSettingsRepositoryPort,
)

ConnectionFactory = Callable[[], sqlite3.Connection]


class SqliteAppSettingsRepository(AppSettingsRepositoryPort):
    """Persists and retrieves application configuration key-value pairs."""

    def __init__(self, connect: ConnectionFactory) -> None:
        """Initialize repository with database connection factory."""
        self._connect = connect

    @override
    def get(self, *, key: str) -> str | None:
        """Retrieve a setting value by key."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = ?", (key,)
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return row["value"]

    @override
    def set(self, *, key: str, value: str) -> None:
        """Set or update a setting value by key."""
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    "INSERT INTO app_settings(key, value) VALUES (?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (key, value),
                )
        finally:
            conn.close()
