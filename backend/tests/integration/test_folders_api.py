import sqlite3
from collections.abc import AsyncIterator
from contextlib import closing
from pathlib import Path

import pytest
import pytest_asyncio
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient


@pytest_asyncio.fixture
async def client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[tuple[AsyncClient, Path]]:
    data_dir = tmp_path / "data"
    monkeypatch.setenv("LOCAL_RAG_DATA_DIR", str(data_dir))

    from local_rag.main import app

    transport = ASGITransport(app=app)
    async with (
        LifespanManager(app),
        AsyncClient(transport=transport, base_url="http://test") as c,
    ):
        yield c, data_dir


async def test_folders_api__post_valid_folder__returns_201_and_get_lists_it__ac_001_001_001(
    client: tuple[AsyncClient, Path], tmp_path: Path
) -> None:
    c, _ = client
    target = tmp_path / "docs"
    target.mkdir()

    post = await c.post("/folders", json={"path": str(target)})
    assert post.status_code == 201
    body = post.json()
    assert body["path"] == str(target.resolve())
    assert body["id"]

    get = await c.get("/folders")
    assert get.status_code == 200
    payload = get.json()
    assert payload["recoveryFailed"] is False
    assert len(payload["folders"]) == 1
    assert payload["folders"][0]["path"] == str(target.resolve())


async def test_folders_api__post_two_folders_get__returns_both__ac_001_001_002(
    client: tuple[AsyncClient, Path], tmp_path: Path
) -> None:
    c, _ = client
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    assert (await c.post("/folders", json={"path": str(a)})).status_code == 201
    assert (await c.post("/folders", json={"path": str(b)})).status_code == 201

    payload = (await c.get("/folders")).json()
    paths = {f["path"] for f in payload["folders"]}
    assert paths == {str(a.resolve()), str(b.resolve())}


async def test_folders_api__post_missing_path__returns_400_and_not_listed__ac_001_001_003(
    client: tuple[AsyncClient, Path], tmp_path: Path
) -> None:
    c, _ = client
    ghost = tmp_path / "nope" / "missing"
    res = await c.post("/folders", json={"path": str(ghost)})
    assert res.status_code == 400
    assert "detail" in res.json()

    payload = (await c.get("/folders")).json()
    assert payload["folders"] == []


async def test_folders_api__post_duplicate_path__returns_409(
    client: tuple[AsyncClient, Path], tmp_path: Path
) -> None:
    c, _ = client
    d = tmp_path / "dup"
    d.mkdir()
    assert (await c.post("/folders", json={"path": str(d)})).status_code == 201
    second = await c.post("/folders", json={"path": str(d)})
    assert second.status_code == 409


async def test_folders_api__delete__returns_204_and_list_no_longer_contains_it(
    client: tuple[AsyncClient, Path], tmp_path: Path
) -> None:
    c, _ = client
    d = tmp_path / "x"
    d.mkdir()
    folder_id = (await c.post("/folders", json={"path": str(d)})).json()["id"]
    delete = await c.delete(f"/folders/{folder_id}")
    assert delete.status_code == 204
    assert (await c.get("/folders")).json()["folders"] == []


async def test_folders_api__delete_unknown_id__returns_404(
    client: tuple[AsyncClient, Path],
) -> None:
    c, _ = client
    res = await c.delete("/folders/ghost")
    assert res.status_code == 404


async def test_folders_api__corrupt_row__yields_recovery_failed_true_in_get__ac_004_003_003(
    client: tuple[AsyncClient, Path], tmp_path: Path
) -> None:
    c, data_dir = client
    good = tmp_path / "good"
    good.mkdir()
    assert (await c.post("/folders", json={"path": str(good)})).status_code == 201

    with closing(sqlite3.connect(data_dir / "app.db")) as raw:
        raw.execute(
            "INSERT INTO folders(id, path, added_at) VALUES (?, ?, ?)",
            ("badrow", "/bad/p", "not-a-date"),
        )
        raw.commit()

    payload = (await c.get("/folders")).json()
    assert payload["recoveryFailed"] is True
    assert len(payload["folders"]) == 1
    assert payload["folders"][0]["path"] == str(good.resolve())


async def test_folders_api__get_response__uses_camel_case_recovery_failed_key(
    client: tuple[AsyncClient, Path],
) -> None:
    c, _ = client
    payload = (await c.get("/folders")).json()
    assert "recoveryFailed" in payload
    assert "recovery_failed" not in payload
