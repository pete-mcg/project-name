import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from local_rag.api.folders import router as folders_router
from local_rag.api.health import router as health_router
from local_rag.infrastructure.config import Settings
from local_rag.infrastructure.db.migrator import run_migrations
from local_rag.infrastructure.vector.chroma_client import ChromaVectorStore

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = Settings()
    run_migrations(settings.sqlite_path)
    app.state.settings = settings
    app.state.vector_store = ChromaVectorStore(settings.chroma_path)
    log.info(
        "infrastructure ready (sqlite=%s, chroma=%s)",
        settings.sqlite_path,
        settings.chroma_path,
    )
    yield


app = FastAPI(title="local-rag", lifespan=lifespan)
app.include_router(health_router)
app.include_router(folders_router)
