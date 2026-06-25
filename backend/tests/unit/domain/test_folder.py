from datetime import UTC, datetime

import pytest

from local_rag.domain.folder import Folder


def test_folder__default_case__construct_valid() -> None:
    added = datetime.now(tz=UTC)
    folder = Folder(id="abc", path="/abs/path", added_at=added)
    assert folder.id == "abc"
    assert folder.path == "/abs/path"
    assert folder.added_at == added


def test_folder__default_case__rejects_empty_path() -> None:
    added = datetime.now(tz=UTC)
    with pytest.raises(ValueError):
        Folder(id="x", path="", added_at=added)
    with pytest.raises(ValueError):
        Folder(id="x", path="   ", added_at=added)
