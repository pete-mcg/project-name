---
title: Overview
---

# Overview

Backend code lives under `backend/src/local_rag`.

## API

`api/` contains FastAPI routers, request and response schemas, SSE event formatting, and dependency access to application services.

See [API layer](api.md).

## Application

`application/` contains use cases, service coordination, and ports. Ports define the interfaces needed by use cases. Application code does not import infrastructure or API modules.

See [Application layer](application.md).

## Domain

`domain/` contains the project entities and value objects. It is pure Python and has no framework dependencies.

See [Domain layer](domain.md).

## Infrastructure

`infrastructure/` implements application ports with SQLite repositories, document loaders, filesystem access, Chroma vector storage, Ollama clients, migrations, and runtime configuration.

See [Infrastructure layer](infrastructure.md).

The import-linter contract in `backend/pyproject.toml` enforces these layer boundaries.
