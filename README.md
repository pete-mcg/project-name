# local-rag

A minimalist, lightweight, fully-local RAG chatbot with a browser-based UI. Privacy-minded users point it at folders of their own documents (notes, PDFs, manuals, Word files); the app indexes them and answers natural-language questions using a locally-running open-source model, showing inline citations with source snippets so every answer is verifiable. Conversations are saved locally so they can be revisited.

## Structure

- `backend/` — FastAPI + Clean Architecture service (Python, uv).
- `frontend/` — React 19 + Vite + TypeScript UI (Feature-Sliced Design).
- `docker/` — Dockerfiles and `docker-compose.yml` for the full stack.
- `.task/` — task plan, progress notes, and conventions.
