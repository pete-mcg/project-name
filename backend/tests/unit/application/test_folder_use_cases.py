from pathlib import Path

import pytest

from local_rag.application.errors import (
    FolderNotFoundError,
    FolderNotUsableError,
)
from local_rag.application.ports.folder_repository import FolderListResult
from local_rag.application.use_cases.add_folder import AddFolder
from local_rag.application.use_cases.list_folders import ListFolders
from local_rag.application.use_cases.remove_folder import RemoveFolder
from local_rag.domain.folder import Folder


class FakeFolderRepository:
    def __init__(self, *, recovery_failed: bool = False) -> None:
        self._rows: dict[str, Folder] = {}
        self._recovery_failed = recovery_failed

    def add(self, *, folder: Folder) -> None:
        self._rows[folder.id] = folder

    def list(self) -> FolderListResult:
        ordered = tuple(sorted(self._rows.values(), key=lambda f: f.added_at))
        return FolderListResult(folders=ordered, recovery_failed=self._recovery_failed)

    def get(self, *, folder_id: str) -> Folder | None:
        return self._rows.get(folder_id)

    def delete(self, *, folder_id: str) -> bool:
        return self._rows.pop(folder_id, None) is not None


class FakeProbe:
    def __init__(
        self, readable: set[str] | None = None, *, all_readable: bool = False
    ) -> None:
        self._readable = readable or set()
        self._all = all_readable

    def is_readable_directory(self, *, path: str) -> bool:
        return self._all or path in self._readable


def test_folder_use_cases__add_valid_folder__persists_and_returns__ac_001_001_001(
    tmp_path: Path,
) -> None:
    repo = FakeFolderRepository()
    probe = FakeProbe(all_readable=True)
    add = AddFolder(repo=repo, probe=probe)

    folder = add(path=str(tmp_path))

    assert folder.path == str(tmp_path.resolve())
    listed = ListFolders(repo=repo)()
    assert listed.folders == (folder,)
    assert listed.recovery_failed is False


def test_folder_use_cases__two_folders_added__returns_both_in_list__ac_001_001_002(
    tmp_path: Path,
) -> None:
    repo = FakeFolderRepository()
    probe = FakeProbe(all_readable=True)
    add = AddFolder(repo=repo, probe=probe)

    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    add(path=str(a))
    add(path=str(b))

    listed = ListFolders(repo=repo)()
    assert {f.path for f in listed.folders} == {str(a.resolve()), str(b.resolve())}


def test_folder_use_cases__add_nonexistent_path__raises_folder_not_usable_error__ac_001_001_003() -> (
    None
):
    repo = FakeFolderRepository()
    probe = FakeProbe()
    add = AddFolder(repo=repo, probe=probe)

    with pytest.raises(FolderNotUsableError):
        add(path="/does/not/exist/zzz")
    assert repo.list().folders == ()


def test_folder_use_cases__add_unreadable_path__raises_folder_not_usable_error__ac_001_001_003() -> (
    None
):
    repo = FakeFolderRepository()
    probe = FakeProbe()
    add = AddFolder(repo=repo, probe=probe)

    with pytest.raises(FolderNotUsableError) as excinfo:
        add(path="/root/unreadable")
    assert "readable" in excinfo.value.reason


def test_folder_use_cases__remove_unknown_id__raises_folder_not_found_error() -> None:
    repo = FakeFolderRepository()
    remove = RemoveFolder(repo=repo)
    with pytest.raises(FolderNotFoundError):
        remove(folder_id="ghost")


def test_folder_use_cases__list__propagates_recovery_failed_flag() -> None:
    repo = FakeFolderRepository(recovery_failed=True)
    result = ListFolders(repo=repo)()
    assert result.recovery_failed is True
    assert result.folders == ()
