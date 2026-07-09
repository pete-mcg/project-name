"""FastAPI application factory and server entrypoint."""

import asyncio
import logging
import os
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import cast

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
from local_rag.application.ports.embedder import EmbedderPort
from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatusPort
from local_rag.application.services.chat_cancellation_registry import (
    ChatCancellationRegistry,
)
from local_rag.application.services.indexing_scheduler import (
    Executor,
    IndexingScheduler,
)
from local_rag.application.use_cases.answer_question import AnswerQuestion
from local_rag.application.use_cases.ingest_one import IngestOne
from local_rag.application.use_cases.run_indexing import RunIndexing
from local_rag.infrastructure.chunking.recursive_chunker import (
    RecursiveCharacterChunker,
)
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
    frontend_paths = _frontend_paths()
    if frontend_paths is None:
        return
    frontend_dir, index_path = frontend_paths
    assets_dir = frontend_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="frontend-assets")
    _register_frontend_route(app, frontend_dir=frontend_dir, index_path=index_path)


def _frontend_paths() -> tuple[Path, Path] | None:
    static_dir = os.environ.get("LOCAL_RAG_STATIC_DIR")
    if static_dir is None:
        return None

    frontend_dir = Path(static_dir).resolve()
    index_path = frontend_dir / "index.html"
    if not index_path.is_file():
        log.warning("frontend static directory is not ready: %s", frontend_dir)
        return None
    return frontend_dir, index_path


def _register_frontend_route(
    app: FastAPI, *, frontend_dir: Path, index_path: Path
) -> None:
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
    embedder_override: object | None = None,
    scheduler_override: object | None = None,
    llm_runtime_status_probe_override: object | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application with all routers and state."""
    app = FastAPI(
        title="local-rag",
        lifespan=_lifespan(
            settings_override=settings_override,
            embedder_override=embedder_override,
            scheduler_override=scheduler_override,
            llm_runtime_status_probe_override=llm_runtime_status_probe_override,
        ),
    )
    _include_routers(app)
    mount_frontend(app)
    return app


def _lifespan(
    *,
    settings_override: Settings | None,
    embedder_override: object | None,
    scheduler_override: object | None,
    llm_runtime_status_probe_override: object | None,
):
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        settings = settings_override or Settings()
        _initialize_app_state(
            app,
            settings=settings,
            embedder_override=embedder_override,
            scheduler_override=scheduler_override,
            llm_runtime_status_probe_override=llm_runtime_status_probe_override,
        )
        try:
            yield
        finally:
            _shutdown_app_state(app)

    return lifespan


def _shutdown_app_state(app: FastAPI) -> None:
    vector_store = getattr(app.state, "vector_store", None)
    if vector_store is not None:
        vector_store.close()


def _initialize_app_state(
    app: FastAPI,
    *,
    settings: Settings,
    embedder_override: object | None,
    scheduler_override: object | None,
    llm_runtime_status_probe_override: object | None,
) -> None:
    run_migrations(settings.sqlite_path)
    vector_store = ChromaVectorStore(settings.chroma_path)
    _configure_base_state(
        app,
        settings=settings,
        vector_store=vector_store,
        llm_runtime_status_probe_override=llm_runtime_status_probe_override,
    )

    folder_repository = SqliteFolderRepository(
        connect=lambda: connect(settings.sqlite_path)
    )
    run_repository = SqliteIndexingRunRepository(
        connect=lambda: connect(settings.sqlite_path)
    )
    if scheduler_override is None:
        _configure_default_services(
            app,
            settings=settings,
            vector_store=vector_store,
            folder_repository=folder_repository,
            run_repository=run_repository,
            embedder_override=embedder_override,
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


def _configure_base_state(
    app: FastAPI,
    *,
    settings: Settings,
    vector_store: ChromaVectorStore,
    llm_runtime_status_probe_override: object | None,
) -> None:
    app.state.settings = settings
    app.state.vector_store = vector_store
    app.state.chat_cancellation_registry = ChatCancellationRegistry()
    app.state.clock = SystemClock()
    app.state.llm_runtime_status_probe = cast(
        LlmRuntimeStatusPort, llm_runtime_status_probe_override
    ) or OllamaRuntimeStatusProbe(
        base_url=settings.ollama_base_url,
        start_command=settings.ollama_start_command,
    )


def _configure_default_services(
    app: FastAPI,
    *,
    settings: Settings,
    vector_store: ChromaVectorStore,
    folder_repository: SqliteFolderRepository,
    run_repository: SqliteIndexingRunRepository,
    embedder_override: object | None,
) -> None:
    embedder: EmbedderPort = cast(
        EmbedderPort,
        embedder_override
        or OllamaEmbedder(
            base_url=settings.ollama_base_url,
            model=settings.ollama_embed_model,
        ),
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
    ingest_one = _ingest_one(settings, embedder=embedder, vector_store=vector_store)
    run_indexing = _run_indexing(
        settings,
        folder_repository=folder_repository,
        run_repository=run_repository,
        vector_store=vector_store,
        ingest_one=ingest_one,
    )
    app.state.indexing_scheduler = IndexingScheduler(
        run_indexing=run_indexing,
        run_repository=run_repository,
        executor=_executor_submitter(),
    )


def _ingest_one(
    settings: Settings, *, embedder: EmbedderPort, vector_store: ChromaVectorStore
) -> IngestOne:
    return IngestOne(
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


def _run_indexing(
    settings: Settings,
    *,
    folder_repository: SqliteFolderRepository,
    run_repository: SqliteIndexingRunRepository,
    vector_store: ChromaVectorStore,
    ingest_one: IngestOne,
) -> RunIndexing:
    return RunIndexing(
        folder_repository=folder_repository,
        filesystem_probe=FilesystemProbe(),
        walker=default_walker(),
        ingest_one=ingest_one,
        run_repository=run_repository,
        vector_store=vector_store,
        collection_name=settings.chroma_collection,
        clock=SystemClock(),
    )


def _executor_submitter() -> Executor:
    loop = asyncio.get_running_loop()

    def submit(fn: Callable[[], None]) -> None:
        loop.run_in_executor(None, fn)

    return submit


def _include_routers(app: FastAPI) -> None:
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


app = create_app()
