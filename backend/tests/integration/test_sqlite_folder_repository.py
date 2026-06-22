import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from local_rag.application.errors import FolderAlreadyExistsError
from local_rag.domain.folder import Folder
from local_rag.infrastructure.config import Settings
from local_rag.infrastructure.db.migrator import run_migrations
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.repositories.sqlite_folder_repository import (
    SqliteFolderRepository,
)


@pytest.fixture
def repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[SqliteFolderRepository]:
    data_dir = tmp_path / "data"
    monkeypatch.setenv("LOCAL_RAG_DATA_DIR", str(data_dir))
    settings = Settings()
    run_migrations(settings.sqlite_path)
    yield SqliteFolderRepository(connect=lambda: connect(settings.sqlite_path))


def _folder(path: str = "/abs/p", id_: str = "id1") -> Folder:
    return Folder(id=id_, path=path, added_at=datetime.now(tz=UTC))


def test_add_then_list_roundtrip(repo: SqliteFolderRepository) -> None:
    f = _folder()
    repo.add(folder=f)
    result = repo.list()
    assert result.recovery_failed is False
    assert len(result.folders) == 1
    assert result.folders[0].path == f.path


def test_add_duplicate_path_raises_folder_already_exists_error(
    repo: SqliteFolderRepository,
) -> None:
    repo.add(folder=_folder(id_="a"))
    with pytest.raises(FolderAlreadyExistsError):
        repo.add(folder=_folder(id_="b"))


def test_delete_removes_row_and_returns_true(repo: SqliteFolderRepository) -> None:
    f = _folder()
    repo.add(folder=f)
    assert repo.delete(folder_id=f.id) is True
    assert repo.list().folders == ()
    assert repo.delete(folder_id=f.id) is False


def test_ac_004_003_003_corrupt_row_is_skipped_and_flag_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_dir = tmp_path / "data"
    monkeypatch.setenv("LOCAL_RAG_DATA_DIR", str(data_dir))
    settings = Settings()
    run_migrations(settings.sqlite_path)
    repo = SqliteFolderRepository(connect=lambda: connect(settings.sqlite_path))

    good = _folder(path="/good/path", id_="good")
    repo.add(folder=good)

    with sqlite3.connect(settings.sqlite_path) as raw:
        raw.execute(
            "INSERT INTO folders(id, path, added_at) VALUES (?, ?, ?)",
            ("bad", "/bad/path", "not-a-date"),
        )
        raw.commit()

    result = repo.list()
    assert result.recovery_failed is True
    assert len(result.folders) == 1
    assert result.folders[0].id == "good"
