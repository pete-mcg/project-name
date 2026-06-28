---
title: Application
---

# Application layer

## Purpose

Brain of app. Say what app *does*. One use case per job:
add folder, run indexing, answer question, list chats.

Also hold **ports** — shapes (Protocols) that say what app needs from outside,
without saying how it works. Infrastructure fill in the how.

## What go here

- `use_cases/` — one class per job. Takes ports in, returns domain things out.
- `ports/` — Protocols app needs (repo, embedder, chat model, clock, walker...).
- `services/` — small helpers shared by use cases (scheduler, prompt window).
- `errors.py` — app-level errors (FolderAlreadyExists, FolderNotUsable...).

## What NOT go here

- No SQL strings. No Chroma calls. No HTTP calls. No file reads.
- No FastAPI router. No Pydantic request/response models.
- No `import sqlite3`, no `import chromadb`, no `import httpx`.
- No real clock (`datetime.now()` belongs behind a port adapter — but small
  use cases may call it through a clock port).

## Can import

- Python standard library.
- `domain/`.
- Other files in `application/`.

## Cannot import

- `infrastructure/`.
- `api/`.
- Any third-party I/O lib (sqlite3, chromadb, httpx, fastapi, etc.).

## Rule of thumb

Use case asks for tools through ports. It does not know who hands the tools over.
If you find yourself writing `connect(...)` or `requests.post(...)`, stop —
that work belongs in `infrastructure/`.
