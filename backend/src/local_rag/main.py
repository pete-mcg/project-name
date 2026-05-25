"""FastAPI application factory and server entrypoint."""

import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from local_rag.api.chat import router as chat_router
from local_rag.api.conversations import router as conversations_router
from local_rag.api.folders import router as folders_router
from local_rag.api.health import router as health_router
from local_rag.api.indexing import router as indexing_router
from local_rag.api.llm import router as llm_router
from local_rag.api.settings import router as settings_router
from local_rag.application.services.chat_cancellation_registry import ChatCancellationRegistry
from local_rag.application.services.indexing_scheduler import IndexingScheduler
from local_rag.application.use_cases.answer_question import AnswerQuestion
from local_rag.application.use_cases.ingest_one import IngestOne
from local_rag.application.use_cases.run_indexing import RunIndexing
from local_rag.infrastructure.chunking.recursive_chunker import RecursiveCharacterChunker
from local_rag.infrastructure.clock import SystemClock
from local_rag.infrastructure.config import Settings
from local_rag.infrastructure.db.migrator import run_migrations
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.embedding.ollama_embedder import OllamaEmbedder
from local_rag.infrastructure.fs.filesystem_probe import FilesystemProbe
from local_rag.infrastructure.fs.filesystem_walker import default_walker
from local_rag.infrastructure.llm.ollama_chat_model import OllamaChatModel
from local_rag.infrastructure.llm.ollama_runtime_status_probe import (
    OllamaRuntimeStatusProbe,
)
from local_rag.infrastructure.loaders.docx_loader import DocxLoader
from local_rag.infrastructure.loaders.markdown_loader import MarkdownLoader
from local_rag.infrastructure.loaders.pdf_loader import PdfLoader
from local_rag.infrastructure.loaders.txt_loader import TxtLoader
from local_rag.infrastructure.repositories.sqlite_folder_repository import (
    SqliteFolderRepository,
)
from local_rag.infrastructure.repositories.sqlite_indexing_run_repository import (
    SqliteIndexingRunRepository,
)
from local_rag.infrastructure.vector.chroma_client import ChromaVectorStore

log = logging.getLogger(__name__)


def mount_frontend(app: FastAPI) -> None:
    """Serve the built browser UI when LOCAL_RAG_STATIC_DIR is present."""
    static_dir = os.environ.get("LOCAL_RAG_STATIC_DIR")
    if static_dir is None:
        return

    frontend_dir = Path(static_dir).resolve()
    index_path = frontend_dir / "index.html"
    if not index_path.is_file():
        log.warning("frontend static directory is not ready: %s", frontend_dir)
        return

    assets_dir = frontend_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="frontend-assets")

    @app.get("/{path:path}", include_in_schema=False)
    async def serve_frontend(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status_code=404)

        requested = (frontend_dir / path).resolve()
        try:
            requested.relative_to(frontend_dir)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc

        if path and requested.is_file():
            return FileResponse(requested)
        return FileResponse(index_path)


def create_app(
    *,
    settings_override: Settings | None = None,
    embedder_override=None,
    scheduler_override=None,
    llm_runtime_status_probe_override=None,
) -> FastAPI:
    """Create and configure the FastAPI application with all routers and state."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        settings = settings_override or Settings()
        run_migrations(settings.sqlite_path)
        vector_store = ChromaVectorStore(settings.chroma_path)
        app.state.settings = settings
        app.state.vector_store = vector_store
        app.state.chat_cancellation_registry = ChatCancellationRegistry()
        app.state.clock = SystemClock()
        app.state.llm_runtime_status_probe = (
            llm_runtime_status_probe_override
            or OllamaRuntimeStatusProbe(
                base_url=settings.ollama_base_url,
                start_command=settings.ollama_start_command,
            )
        )

        folder_repository = SqliteFolderRepository(connect=lambda: connect(settings.sqlite_path))
        run_repository = SqliteIndexingRunRepository(connect=lambda: connect(settings.sqlite_path))
        if scheduler_override is None:
            embedder = embedder_override or OllamaEmbedder(
                base_url=settings.ollama_base_url,
                model=settings.ollama_embed_model,
            )
            chat_model = OllamaChatModel(
                base_url=settings.ollama_base_url,
                model=settings.ollama_chat_model,
                timeout_s=settings.chat_model_timeout_s,
            )
            app.state.answer_question = AnswerQuestion(
                embedder=embedder,
                vector_store=vector_store,
                chat_model=chat_model,
                collection_name=settings.chroma_collection,
                top_k=settings.retrieval_top_k,
                min_similarity=settings.retrieval_min_similarity,
                input_budget_tokens=settings.chat_input_budget_tokens,
                context_reserve_tokens=settings.chat_context_reserve_tokens,
            )
            ingest_one = IngestOne(
                loaders={
                    ".txt": TxtLoader(),
                    ".md": MarkdownLoader(),
                    ".pdf": PdfLoader(),
                    ".docx": DocxLoader(),
                },
                chunker=RecursiveCharacterChunker(),
                embedder=embedder,
                vector_store=vector_store,
                collection_name=settings.chroma_collection,
            )
            run_indexing = RunIndexing(
                folder_repository=folder_repository,
                filesystem_probe=FilesystemProbe(),
                walker=default_walker(),
                ingest_one=ingest_one,
                run_repository=run_repository,
                vector_store=vector_store,
                collection_name=settings.chroma_collection,
                clock=SystemClock(),
            )
            loop = asyncio.get_running_loop()

            def submit(fn) -> None:
                loop.run_in_executor(None, fn)

            app.state.indexing_scheduler = IndexingScheduler(
                run_indexing=run_indexing,
                run_repository=run_repository,
                executor=submit,
            )
        else:
            app.state.indexing_scheduler = scheduler_override

        log.info(
            "infrastructure ready (sqlite=%s, chroma=%s)",
            settings.sqlite_path,
            settings.chroma_path,
        )
        if scheduler_override is None and folder_repository.list().folders:
            app.state.indexing_scheduler.start_if_idle()
        yield

    app = FastAPI(title="local-rag", lifespan=lifespan)
    api_routers = [
        health_router,
        folders_router,
        indexing_router,
        chat_router,
        llm_router,
        settings_router,
        conversations_router,
    ]
    for router in api_routers:
        app.include_router(router, prefix="/api")
    for router in api_routers:
        app.include_router(router, include_in_schema=False)
    mount_frontend(app)
    return app


app = create_app()
