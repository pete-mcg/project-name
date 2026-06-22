from collections.abc import Iterator
from pathlib import Path

import pytest

from local_rag.infrastructure.config import Settings
from local_rag.infrastructure.db.migrator import run_migrations
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.repositories.sqlite_app_settings_repository import (
    SqliteAppSettingsRepository,
)


@pytest.fixture
def repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[SqliteAppSettingsRepository]:
    data_dir = tmp_path / "data"
    monkeypatch.setenv("LOCAL_RAG_DATA_DIR", str(data_dir))
    settings = Settings()
    run_migrations(settings.sqlite_path)
    yield SqliteAppSettingsRepository(connect=lambda: connect(settings.sqlite_path))


def test_get_missing_key_returns_none(repo: SqliteAppSettingsRepository) -> None:
    assert repo.get(key="chat_model") is None


def test_set_then_get_returns_value(repo: SqliteAppSettingsRepository) -> None:
    repo.set(key="chat_model", value="phi3:mini")
    assert repo.get(key="chat_model") == "phi3:mini"


def test_set_existing_key_upserts(repo: SqliteAppSettingsRepository) -> None:
    repo.set(key="chat_model", value="phi3:mini")
    repo.set(key="chat_model", value="llama3:8b")
    assert repo.get(key="chat_model") == "llama3:8b"
