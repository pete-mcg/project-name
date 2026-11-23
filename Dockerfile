# syntax=docker/dockerfile:1

# FRONTEND BUILDER
# why: Keep the pnpm image in FROM so dependabot can discover its version.
FROM ghcr.io/pnpm/pnpm:12.21.0 AS pnpm

FROM node:26.13.0-trixie-slim AS frontend-builder
COPY --from=pnpm /opt/pnpm /opt/pnpm
ENV PATH="/opt/pnpm:${PATH}"

WORKDIR /app/frontend
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN --mount=type=cache,target=/var/cache/pnpm \
    pnpm install --frozen-lockfile --store-dir /var/cache/pnpm

COPY frontend/ ./
RUN pnpm run build

# BACKEND BUILDER
# why: Keep the uv image in FROM so dependabot can discover its version.
FROM ghcr.io/astral-sh/uv:0.13.8 AS uv

FROM python:3.15.1-slim-trixie AS python-base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

FROM python-base AS backend-builder
COPY --from=uv /uv /bin/uv
ENV UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_PYTHON_DOWNLOADS=never

COPY backend/pyproject.toml backend/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-build --no-install-project

COPY backend/ ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-build --no-editable

# FINAL RUNTIME IMAGE
FROM python-base AS runtime
ENV PATH="/app/.venv/bin:${PATH}"

COPY --from=backend-builder /app/.venv /app/.venv
COPY --from=frontend-builder /app/frontend/dist /app/static

RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid 10001 --create-home app
USER 10001:10001

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=10 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]
CMD ["uvicorn", "project_name.main:app", "--host", "0.0.0.0", "--port", "8000"]
