"""FastAPI application setup and ASGI server entry point."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from project_name.application.ports.greeting_provider import GreetingProvider
from project_name.bootstrap import create_get_greeting
from project_name.presentation.greeting import create_greeting_router
from project_name.presentation.health import router as health_router

_DEFAULT_STATIC_DIR = Path("/app/static")


def create_app(
    *,
    greeting_provider: GreetingProvider | None = None,
    static_dir: Path | None = None,
) -> FastAPI:
    """Configure FastAPI and register routes using the composed use cases."""
    app = FastAPI(
        title="Project Name",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.include_router(health_router)
    app.include_router(
        create_greeting_router(create_get_greeting(greeting_provider)),
        prefix="/api",
    )

    frontend_dir = static_dir if static_dir is not None else _DEFAULT_STATIC_DIR
    if frontend_dir.is_dir():
        app.mount(
            "/",
            StaticFiles(directory=frontend_dir, html=True),
            name="frontend",
        )
    return app


app = create_app()
