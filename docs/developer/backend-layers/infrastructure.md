---
title: Infrastructure
---

# Infrastructure layer

## Purpose

Hands and feet of app. Do the real work that touch the outside world.
Talk to SQLite, ChromaDB, Ollama, the filesystem, the clock.

Each class here **plugs into a port** from `application/ports/`.
Swap one out and the brain (application) does not care.

## What go here

- `repositories/` — SQLite repos that save/load folders, runs, chats, settings.
- `db/` — SQLite connect helper and SQL migration files.
- `vector/` — ChromaDB client wrapper.
- `embedding/` — Ollama embedder adapter.
- `llm/` — Ollama chat model + runtime probe adapter.
- `loaders/` — read .txt, .md, .pdf, .docx files into text.
- `chunking/` — split text into chunks.
- `fs/` — walk folders, probe paths.
- `clock.py`, `config.py`, `logging.py` — real clock, env config, log setup.

## What NOT go here

- No use case logic. No "if folder is empty, do X then Y". That is application work.
- No domain rules. Those live in `domain/`.
- No FastAPI routes. Those live in `api/`.
- Do not import from `api/`. Infrastructure does not know the web exists.

## Can import

- Python standard library.
- Third-party I/O libs: `sqlite3`, `chromadb`, `httpx`, document loaders, etc.
- `domain/` (to build domain things from rows).
- `application/ports/` and `application/errors.py` (to fit the port shape).

## Cannot import

- `api/`.
- Other parts of `application/` beyond ports and errors (no use cases, no services).

## Rule of thumb

Every file here is an **adapter**. It makes a real thing look like the port the
application asked for. If your class does not match a port, ask why it exists.
