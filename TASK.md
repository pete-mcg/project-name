# Repository Template Transformation

This is a repository that I use as a reusable template for my other projects.

Presently, it uses a local RAG tool as an example. This is far too complicated because when I clone the repository, I have to first find and delete a LOT of code that is specific to that use case.

## Objective

Replace the current local RAG application with the smallest possible working end-to-end example—approximately “Hello, world” complexity—while retaining and verifying the repository’s engineering configuration.

Apply this rule strictly:

> Every included behavior must prove an engineering seam. If removing it would not make a configuration, architectural boundary, build step, or integration untestable, it does not belong in the template.

The result should be easy to adopt: users should replace a handful of obvious example files, not locate and remove an entire application.

## Minimal example

Implement one disposable vertical slice that proves the following:

- The FastAPI backend starts.
- A typed backend endpoint works.
- The React frontend starts.
- The frontend can call the backend and render its response.
- Backend unit and integration testing work.
- Frontend component and API-client testing work.
- The production container builds and serves the application.
- An end-to-end smoke test can verify the browser-to-backend path.

The frontend must make a real HTTP request to the backend at runtime and render the returned value. It must not use hard-coded data or a frontend-only substitute. The production container and end-to-end smoke test must exercise the complete browser → frontend → backend path. Frontend unit and component tests may still mock the API boundary where appropriate.

It should also:

- Use a single variable from `.env.example` (as most new projects will use `.env`)
- Use pydantic and zod

## Dependencies

Minimize production dependencies in all manifests.

- Retain dependencies essential to the chosen framework and executable vertical slice.
- Retain development dependencies required by the configured quality and testing tools.

## Architecture

Preserve:

- Backend Clean Architecture.
- Frontend Feature-Sliced Design.
- Existing architecture-linter configuration.

Include the smallest amount of code necessary to exercise meaningful architectural boundaries. Where a layer or slice has no legitimate role in the example, preserve its directory using an empty `__init__.py` or `.gitkeep` rather than inventing behavior solely to populate it.

## Naming and placeholders

Remove all local-RAG-specific naming.

Use these documented placeholders consistently:

- `Project Name` for human-readable prose and titles.
- `project-name` for repository, package, image, and other kebab-case identifiers.
- `project_name` for Python packages and other snake-case identifiers.

Do not introduce a template engine or additional placeholder syntax unless it is necessary for the repository to function.

## Versioning and repository identity

This template will become a new GitHub repository with its release history restarting at `v0.1.0`.

Do not create a remote repository, push changes, publish packages, or create releases unless separately requested.

## Files and documentation

- Preserve the existing logo.
- Keep `README.md` concise: retain the logo and direct readers to the documentation rather than duplicating documentation in the README.
- `CONTRIBUTING.md` has been carefully written. Make only the changes needed to remove local-RAG-specific technologies, protocols, examples, and commands or to align it with the minimal template.
- Adapt the existing material under `docs/` wherever it is only local-RAG-specific.
- Remove documentation only when it is intrinsically specific to the local RAG application and cannot reasonably describe the template.
- Preserve configuration files and their intent. Change them only where required to remove local-RAG assumptions, repair obsolete paths or names, or support the minimal example.
- Remove `.task/`.
- Remove generated artifacts, caches, coverage output, local databases, sample documents, and other application-specific runtime data from the repository.

## Configuration preservation

All of the configuration files have been carefully designed. Any changes should be only as required to make it non-local RAG specific.

Do not weaken or remove a configured quality check merely because the simplified example exposes an issue. Prefer adapting the minimal example or making the smallest justified configuration correction.

## Verification

The completed template must satisfy all applicable repository checks, including:

- Backend linting, formatting, type checking, dependency analysis, architecture checks, tests, and coverage
- Frontend linting, formatting, dependency analysis, architecture checks, tests, coverage, and production build
- Documentation build
- Container image build
- Docker Compose startup and health check
- End-to-end verification that the frontend can obtain and render the backend response
- The repository’s standard aggregate CI task

Also verify that:

- No RAG-specific source code, dependencies, environment variables, services, sample documents, or documentation remain.
