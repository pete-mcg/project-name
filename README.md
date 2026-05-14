# local-rag

A minimalist, lightweight, fully-local RAG chatbot with a browser-based UI. Privacy-minded users point it at folders of their own documents (notes, PDFs, manuals, Word files); the app indexes them and answers natural-language questions using a locally-running open-source model, showing inline citations with source snippets so every answer is verifiable. Conversations are saved locally so they can be revisited.

## Structure

- `backend/` — FastAPI + Clean Architecture service (Python, uv).
- `frontend/` — React 19 + Vite + TypeScript UI (Feature-Sliced Design).
- `docker/` — Dockerfiles and `docker-compose.yml` for the full stack.
- `.task/` — task plan, progress notes, and conventions.

## Quickstart

```bash
cp .env.example .env
docker compose -f docker/docker-compose.yml up -d
```

Open <http://localhost:5173> — the home page should show "Backend: ok".

> **First run pulls model weights (~2-3 GB) and takes several minutes.** Subsequent runs are fast.

### User document folders

The backend reads user document folders from a host bind-mount. Edit `DOCS_HOST_DIR` in `.env` to point at any folder on your machine; it appears inside the backend container at `/docs/sample` (read-only). Default points at `./sample-docs/`.
