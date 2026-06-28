---
title: API
---

# API layer

## Purpose

Mouth and ears of app. Take HTTP in, give HTTP out.
Where the web world meets the brain.

This is also the **composition root**: the one place we pick which real
adapters (SQLite repo, Chroma client, Ollama client) plug into which use case.

## What go here

- `*.py` routers — FastAPI routes (`folders.py`, `chat.py`, `indexing.py`...).
- `schemas/` — Pydantic models for request and response bodies.
- `deps.py` — wire ports to real adapters and hand them to use cases.
- `sse.py` — server-sent-event helpers for the chat stream.

## What NOT go here

- No SQL. No Chroma calls. No file reads. Call a use case instead.
- No business rules ("folder must be readable"). Put in domain or use case.
- No big `if`/`else` chains deciding what to do. Routes should be thin:
  parse input → call use case → shape output.
- No direct `datetime.now()` for things that need to be tested.

## Can import

- FastAPI, Pydantic, starlette.
- `application/` (use cases, ports, services, errors).
- `infrastructure/` (only in `deps.py` to wire things up).
- `domain/` — but **only to read fields** when shaping responses.
  Do not call domain methods or enforce domain rules here. If you feel the
  urge, that work belongs in a use case.

## Cannot import

- `api` files should not import each other in deep tangled ways. Share via
  `deps.py` and `schemas/`.
- Routers should not import `infrastructure/` direct. Get things through
  `deps.py` so tests can swap them.

## Rule of thumb

A route is a thin shell:
1. Read body (Pydantic).
2. Ask `deps.py` for the use case.
3. Call use case.
4. Catch known errors, turn into HTTP status.
5. Return response (Pydantic).

If a route is long, the logic belongs in a use case, not here.
