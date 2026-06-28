---
title: Domain
---

# Domain layer

## Purpose

Heart of app. Hold rules and shapes that stay true no matter what.
Folder, Document, Chunk, Citation, Conversation, IndexingRun live here.

## What go here

- Plain Python classes (dataclasses) for things app talks about.
- Rules about what make a thing valid (e.g. folder path must not be empty).
- Small helpers that work only on these things.

## What NOT go here

- No disk. No network. No SQL. No HTTP.
- No FastAPI. No Pydantic. No Chroma. No Ollama. No SQLite.
- No log writing. No file reading.
- No "port" interfaces. Those live one floor up.

## Can import

- Python standard library only.
- Other files in `domain/`.

## Cannot import

- `application/`, `infrastructure/`, `api/`.
- Any third-party library.

## Rule of thumb

If you take this folder to new repo with no other code, it must still run.
If it needs anything else, it does not belong here.
