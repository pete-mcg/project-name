# syntax=docker/dockerfile:1

# why: This Dockerfile is split into multiple stages to reduce the final image size. There is:
# a frontend-builder stage that builds the frontend assets;
# a backend-builder stage that builds the backend dependencies;
# and a final runtime stage that contains only the minimally necessary files from these stages to run the application.

# why: This Dockerfile is structured to maximise cache hits and minimise rebuild times.
# It is ordered such that things which change infrequently are placed nearer the top (e.g. dependencies),
# and things that change frequently are nearer the bottom (e.g. application code),
# as Docker builds images in layers and caches them.
# Because Dockerfile has separate frontend and backend build stages,
# changing backend code doesn't normally invalidate the frontend build cache, and vice versa.

# FRONTEND BUILDER

# why: Keep the pnpm image in FROM so dependabot can discover its version.
FROM ghcr.io/pnpm/pnpm:12.23.0 AS pnpm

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
FROM ghcr.io/astral-sh/uv:0.13.10 AS uv

FROM python:3.15.1-slim-trixie AS python-base
# why: PYTHONDONTWRITEBYTECODE=1; we don't start multiple Python processes in this container,
# so we get no benefit from creating __pycache__ directories.
# why: PYTHONUNBUFFERED=1; we want to see backend logs in real time, not buffered.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

FROM python-base AS backend-builder
COPY --from=uv /uv /bin/uv
# why: UV_LINK_MODE=copy; we want to put actual copies of the cached packages into /app/.venv, rather than say symlinking them.
# This is so the .venv directory is self-contained and can be copied to the final runtime image.
# why: UV_PROJECT_ENVIRONMENT=/app/.venv; we want the virtual environment to be created in /app/.venv.
# why: UV_PYTHON_DOWNLOADS=never; we don't want to download another Python interpreter when we later run `uv sync`;
# use the Python interpreter that was downloaded in python-base.
ENV UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_PYTHON_DOWNLOADS=never

COPY backend/pyproject.toml backend/uv.lock ./
# why: --no-dev; we don't want to install dev dependencies in the final runtime image.
# why: --no-build; we don't want to build any packages in the final runtime image (risk mitigation).
# why: --no-install-project; we want to install only the dependencies, not the project_name package itself - that will be installed in the next step.
# Separating the steps makes rebuilds faster, because the project_name package is likely to change more frequently than its dependencies.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-build --no-install-project

COPY backend/ ./
# why: --no-editable; we don't want to install the project_name package in editable mode in the final runtime image.
# why: After this command, the backend package will exist inside .venv, meaning we can copy the installed application without copying
# the original src/ directory separately.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-build --no-editable

# FINAL RUNTIME IMAGE

FROM python-base AS runtime
ENV PATH="/app/.venv/bin:${PATH}"

# why: The backend consists of an installed Python package and its dependencies. The frontend consists of static assets.
COPY --from=backend-builder /app/.venv /app/.venv
COPY --from=frontend-builder /app/frontend/dist /app/static

# why: Security best practice; don't run the application as root.
# Creates a group named `app` with group ID 10001 and a user named `app` with user ID 10001, and assigns the user to the group.
# Not to be confused with the `app/` directory.
# `app` is just a conventional name for the user and group. The group name and user name can be changed to any other names.
# Group ID and User ID can be any arbitrary numbers that are non-root (i.e., not 0).
# 10001 is just a convention for non-root users. GID does not have to equal UID; they can be the same or different numbers.
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid 10001 --create-home app
USER 10001:10001

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=10 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]

CMD ["uvicorn", "project_name.main:app", "--host", "0.0.0.0", "--port", "8000"]
