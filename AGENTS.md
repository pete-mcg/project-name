This repo is for a minimalist, lightweight, fully-local RAG chatbot with a browser-based UI. It serves as an example of best practice coding.

# Project Overview

- **Problem:** Privacy-minded individuals with collections of personal documents (notes, PDFs, manuals, Word files) cannot easily ask natural-language questions across them without sending content to a cloud service.
- **Proposed Solution:** A **minimalist**, **lightweight**, fully-local RAG chatbot with a browser-based UI. The user points it at folders of their own documents; the app indexes them and answers questions using a locally-running open-source model, showing inline citations with source snippets so every answer is verifiable. Conversations are saved locally so they can be revisited.

# Code Conventions

Please see `docs/conventions.md`

# Running the stack / manual smoke

The Docker Compose file lives at `docker/docker-compose.yml`, **not** the repo root. Running bare `docker compose up` from the repo root will fail with `open docker-compose.yml: The system cannot find the file specified` — this is a path issue, not a sandbox/permission issue.

Use one of these from the repo root:
- `task up` / `task down` / `task compose-smoke` (preferred — wraps the correct `-f` flag; see `Taskfile.yml`)
- `docker compose -f docker/docker-compose.yml up -d` (explicit `-f`)

The `compose-smoke` task brings the stack up with `--wait`, hits `http://localhost:5173/api/health` through the frontend proxy, and tears down on exit.
