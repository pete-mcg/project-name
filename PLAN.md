# Repository Template Transformation

## Summary

Replace the local-RAG application with one disposable, env-backed greeting slice while preserving the repository’s architecture, quality gates, container workflow, documentation system, and release automation. Reset repository identity to the documented placeholders and version `v0.1.0`; perform no remote, publication, or release actions.

## Runtime and Public Interfaces

- Add `PROJECT_NAME_GREETING="Hello, world!"` as the only `.env.example` variable, with the same default when unset.
- Expose only `GET /api/greeting`, returning HTTP 200 with the Pydantic response `{ "message": string }`. Use this endpoint for the container health check.
- Under `backend/src/project_name/`:
  - Define a `GreetingProvider.get_greeting() -> str` application port and `GetGreeting.execute() -> str` use case.
  - Implement the port with a Pydantic Settings-backed environment adapter.
  - Compose the adapter, use case, and FastAPI router in `main.py`; mount the built frontend at `/` after API routes using `StaticFiles`.
  - Keep `domain/` as an empty package because the example has no legitimate domain model.
- In the frontend:
  - Define `GreetingResponseSchema` with Zod and infer its TypeScript type.
  - Implement `fetchGreeting()` against `/api/greeting`, rejecting non-2xx and schema-invalid responses.
  - Render a single `Project Name` page with loading, success, and `Unable to load greeting.` states; the displayed success value must come from the runtime request.
  - Keep the FSD path `app → pages/home → shared/api`; preserve unused `entities`, `features`, and `widgets` with `.gitkeep`.
- Retain Tailwind and the shadcn scaffold, but remove all unused components. Keep only the shared `cn` utility and its dependencies for conditional status styling. Move aliases into a shared TypeScript base configuration so builds and `npx shadcn@latest info --json` resolve the same paths.

## Repository, Configuration, and Documentation Changes

- Rename all identities consistently:
  - Prose and titles: `Project Name`
  - Packages, image, Compose project: `project-name`
  - Python package and environment prefix: `project_name` / `PROJECT_NAME_`
- Reset `VERSION`, both manifests and lockfiles, package `__version__`, Release Please manifest/config, and the changelog to a single initial `0.1.0` history.
- Reduce dependencies:
  - Backend production: FastAPI, Uvicorn, Pydantic, and pydantic-settings; move HTTPX to development and remove all RAG, database, loader, migration, and async-test dependencies.
  - Frontend production: React, React DOM, Zod, `clsx`, and `tailwind-merge`; remove Radix, icons, animation, component-specific, and other unused packages.
  - Regenerate `uv.lock` and `package-lock.json`.
- Replace Compose with one `app` service, no models, bootstrap services, mounts, databases, or volumes. Retain the Docker image's multi-stage frontend/backend build, non-root runtime, health check, and static serving.
- Make `task up`/`rebuild` wait for health, and add the Playwright smoke test to `task ci`.
- Add a GitHub CI E2E job that installs Chromium and runs the Compose-backed smoke test; retain all existing lint, type, architecture, dependency, coverage, docs, and standalone image-build checks.
- Delete all obsolete backend/frontend code and tests, `.task/**`, `.env.e2e`, `sample-docs/**`, binary fixtures, migrations, and RAG-specific user documentation. Remove the `.task/` ignore rule.
- Keep the existing logo assets. Continue keeping README to the logo, `Project Name`, a one-line template description, generic runtime badges, and the documentation link.
- Surgically update `CONTRIBUTING.md`, `AGENTS.md`, Zensical metadata/navigation, architecture/layer/FSD/config/local-development guides, repository setup instructions, and test examples. Remove the SSE protocol and all Ollama, Chroma, LangGraph, indexing, citation, conversation, and document-ingestion guidance. Fix obsolete documentation links.
- Use `pete-mcg/project-name` where Zensical requires a concrete repository/site URL; repository setup documentation will identify those URLs and the three standard placeholders as adoption-time replacements.

## Test and Acceptance Plan

- Backend:
  - Unit-test `GetGreeting` through a fake `GreetingProvider`.
  - Test the environment-backed provider and package version.
  - Integration-test `.env`/environment → provider → use case → Pydantic → `GET /api/greeting`.
  - Integration-test serving a temporary built frontend index.
- Frontend:
  - API-client tests cover successful parsing, non-2xx responses, and malformed payloads.
  - Component tests mock only the shared API client and cover loading, success, and failure rendering.
- E2E:
  - Replace all existing journeys with one `greeting.spec.ts`.
  - Global setup runs Compose with `.env.example`, `--build`, and `--wait`; teardown removes the isolated `project-name-e2e` stack.
  - Navigate to `/` and assert the `Project Name` heading and exact `Hello, world!` backend value using accessible locators. Use no sleeps, request mocks, or `networkidle`.
- Run and pass:
  - Backend and frontend lint, formatting, dependency, architecture, type, test, and ≥85% coverage checks.
  - Frontend production build and strict documentation build.
  - `npx shadcn@latest info --json`.
  - Standalone Docker image build, Compose health/startup, targeted Playwright test, and final `task ci`.
- Finish with a tracked-file scan proving no old package paths, RAG technologies, environment variables, services, samples, or documentation remain; verify all version locations equal `0.1.0` and remove generated build, coverage, docs, cache, and Playwright output.

## Assumptions

- The untracked `TASK.md` / `PLAN.md` remains untouched and is excluded from the tracked-template no-RAG audit.
- Docker and Playwright Chromium are prerequisites for final verification; Docker was not running during planning.
- No repository creation, commit, push, package publication, image publication, tag, or GitHub release is included.
