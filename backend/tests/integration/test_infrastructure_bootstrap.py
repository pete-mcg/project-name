import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_infrastructure_bootstrap__app__bootstraps_sqlite_and_chroma(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_dir = tmp_path / "data"
    monkeypatch.setenv("LOCAL_RAG_DATA_DIR", str(data_dir))

    from local_rag.main import app

    transport = ASGITransport(app=app)
    async with (
        LifespanManager(app),
        AsyncClient(transport=transport, base_url="http://test") as client,
    ):
        response = await client.get("/health")
        assert response.status_code == 200

        sqlite_path = data_dir / "app.db"
        assert sqlite_path.exists()

        with closing(sqlite3.connect(sqlite_path)) as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            names = {r[0] for r in rows}
        assert "schema_bootstrap" in names
        assert any(n.startswith("_yoyo") for n in names)

        vector_store = app.state.vector_store
        collection = vector_store.get_or_create_collection("test_bootstrap")
        vector_store.add(
            collection,
            ids=["a", "b"],
            embeddings=[[0.0, 1.0], [1.0, 0.0]],
            documents=["alpha", "beta"],
            metadatas=[{"k": "1"}, {"k": "2"}],
        )
        result = vector_store.query(
            collection, query_embeddings=[[0.0, 1.0]], n_results=1
        )
        assert result.ids[0][0] == "a"

        chroma_dir = data_dir / "chroma"
        assert chroma_dir.exists()
