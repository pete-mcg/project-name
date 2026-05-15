import sqlite3
from collections.abc import Callable

from local_rag.application.ports.app_settings_repository import (
    AppSettingsRepositoryPort,
)

ConnectionFactory = Callable[[], sqlite3.Connection]


class SqliteAppSettingsRepository(AppSettingsRepositoryPort):
    def __init__(self, connect: ConnectionFactory) -> None:
        self._connect = connect

    def get(self, *, key: str) -> str | None:
        conn = self._connect()
        try:
            row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return row["value"]

    def set(self, *, key: str, value: str) -> None:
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
