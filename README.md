# local-rag

A minimalist, lightweight, fully-local RAG chatbot with a browser-based UI. Privacy-minded users point it at folders of their own documents (notes, PDFs, manuals, Word files); the app indexes them and answers natural-language questions using a locally-running open-source model, showing inline citations with source snippets so every answer is verifiable. Conversations are saved locally so they can be revisited.

## Structure

- `backend/` — FastAPI + Clean Architecture service (Python, uv).
- `frontend/` — React 19 + Vite + TypeScript UI (Feature-Sliced Design).
- `Dockerfile` and `docker-compose.yml` — single app image plus local model runtime.
- `.task/` — task plan, progress notes, and conventions.

## Quickstart

```bash
cp .env.example .env
docker compose up -d --build
```

Open <http://localhost:5173> — the app opens directly into the chat view, with a top nav for **Chat** and **Settings**.

> **First run pulls model weights (~2-3 GB) and takes several minutes.** Subsequent runs are fast.

> **Pulling new changes?** The frontend bundle is baked into the single app image, so re-run with `--build` (or `task rebuild`) after updating the repo — otherwise you'll see the previously-built UI.

### User document folders

The app reads user document folders from a host bind-mount. Edit `DOCS_HOST_DIR` in `.env` to point at any folder on your machine; it appears inside the app container at `/docs/sample` (read-only). Default points at `./sample-docs/`.

## Development

Common workflows run through [go-task](https://taskfile.dev). Install it once:

- Windows: `winget install Task.Task`
- macOS: `brew install go-task/tap/go-task`
- Linux: see <https://taskfile.dev/installation/>

Targets (run from repo root):

| Target | Description |
| --- | --- |
| `task install` | Install backend (uv) and frontend (npm) dependencies. |
| `task lint` | Run Ruff (backend) and Oxlint + Oxfmt (frontend) checks. |
| `task test` | Run pytest (backend) and Vitest (frontend). |
| `task up` | Start the Docker Compose stack in the background. |
| `task down` | Stop the Docker Compose stack (volumes preserved). |
| `task compose-smoke` | Bring the stack up, wait for health, hit `/api/health` through the app container, then tear down. Local-only — CI does not run this. |

CI (GitHub Actions) runs `lint` and `test` for both backend and frontend on push and pull request.

## Releases

Release Please runs on pushes to `main` and is pinned to open release PRs against `main`. It opens or updates a release PR from Conventional Commits, then merging that PR updates `CHANGELOG.md`, bumps `VERSION`, backend package metadata, and frontend package metadata, and creates the GitHub release notes.

When a release is created, `publish-release.yml` is the only workflow that publishes the production image to GHCR, tagged as `latest`, the release tag such as `v0.1.1`, the short commit SHA, the build timestamp, and the GitHub run number. Dev images are published by `publish-dev-image.yml` from the `dev` branch. Test images are published by manually running `publish-test-image.yml`, optionally with a specific commit SHA; if omitted, the workflow packages the selected branch ref. Configure `RELEASE_PLEASE_TOKEN` as a PAT if release PRs or release-created tags need to trigger downstream workflows; otherwise the workflow falls back to `GITHUB_TOKEN`.
