# Configuration Files

This repository keeps most project behaviour in explicit config files. Use this page as a map when you need to understand what a file controls, where it lives, and which upstream reference explains its syntax.

## Root Project Config

| File | What it controls | Reference docs |
| --- | --- | --- |
| `.editorconfig` | Cross-editor defaults: LF line endings, UTF-8, final newline. | [EditorConfig](https://spec.editorconfig.org/) |
| `.gitignore` | Git ignore rules for generated files, caches, dependencies, and local-only state. | [gitignore documentation](https://git-scm.com/docs/gitignore) |
| `.gitattributes` | Git path attributes such as text normalization and generated-file hints. | [gitattributes documentation](https://git-scm.com/docs/gitattributes) |
| `.dockerignore` | Files excluded from Docker build context. | [Docker build context docs](https://docs.docker.com/build/concepts/context/#dockerignore-files) |
| `Taskfile.yml` | Developer task runner commands for install, lint, tests, Docker, and docs. | [Taskfile schema reference](https://taskfile.dev/docs/reference/schema) |
| `Dockerfile` | Multi-stage app image build: frontend build, Python backend runtime, static asset copy, healthcheck, and Uvicorn command. | [Dockerfile reference](https://docs.docker.com/reference/dockerfile/) |
| `docker-compose.yml` | Local stack: Ollama, model bootstrap, backend app, health checks, ports, volumes, and document bind mount. | [Compose file reference](https://docs.docker.com/reference/compose-file/) |
| `sonar-project.properties` | Sonar analysis project settings. | [Sonar analysis parameters](https://docs.sonarsource.com/sonarqube-server/analyzing-source-code/analysis-parameters/) |
| `.mcp.json` | Local MCP server configuration; currently starts the shadcn MCP server through `npx`. | [Model Context Protocol specification](https://modelcontextprotocol.io/specification/) |
| `AGENTS.md` | Repository instructions for AI coding agents. | [AGENTS.md open format](https://agents.md/) |
| `CLAUDE.md` | Claude-specific agent instruction entry point. | [Claude Code memory docs](https://docs.anthropic.com/en/docs/claude-code/memory) |

## Release And Commit Automation

| File | What it controls | Reference docs |
| --- | --- | --- |
| `commitlint.config.js` | Conventional Commit validation, including the 50-character header limit used by PR title checks. | [commitlint configuration](https://commitlint.js.org/reference/configuration.html) |
| `release-please-config.json` | Release Please manifest-mode settings, changelog sections, SemVer bump behaviour, and extra files whose versions are updated during releases. | [Release Please manifest releaser](https://github.com/googleapis/release-please/blob/main/docs/manifest-releaser.md), [configuration schema](https://github.com/googleapis/release-please/blob/main/schemas/config.json) |
| `.release-please-manifest.json` | Current released version state for Release Please manifest mode. | [Release Please manifest releaser](https://github.com/googleapis/release-please/blob/main/docs/manifest-releaser.md) |
| `VERSION` | Plain-text project version updated by Release Please. | [Release Please extra files](https://github.com/googleapis/release-please/blob/main/docs/manifest-releaser.md#updating-arbitrary-files) |
| `CHANGELOG.md` | Generated release notes maintained by Release Please. | [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), [Release Please](https://github.com/googleapis/release-please) |

## GitHub Config

| File | What it controls | Reference docs |
| --- | --- | --- |
| `.github/workflows/ci.yml` | CI checks for backend quality, frontend quality, Docker image build, and documentation build. | [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) |
| `.github/workflows/pr-title.yml` | PR title validation using commitlint. | [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [commitlint](https://commitlint.js.org/) |
| `.github/workflows/publish-test-image.yml` | Manual workflow for publishing test images to GitHub Container Registry. | [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [Publishing Docker images](https://docs.github.com/en/actions/use-cases-and-examples/publishing-packages/publishing-docker-images) |
| `.github/workflows/publish-dev-image.yml` | Push-to-`dev` workflow for publishing development images to GitHub Container Registry. | [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) |
| `.github/workflows/publish-release.yml` | Push-to-`main` workflow that runs Release Please and publishes production images when a release is created. | [release-please-action](https://github.com/googleapis/release-please-action), [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) |
| `.github/workflows/deploy.yml` | Placeholder manual deployment workflow. | [GitHub Actions deployment docs](https://docs.github.com/en/actions/deployment/about-deployments/about-continuous-deployment) |
| `.github/dependabot.yml` | Weekly dependency update configuration for npm, pip, GitHub Actions, and Docker Compose. | [Dependabot options reference](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference) |
| `.github/CODEOWNERS` | Placeholder ownership rules for automatic review requests. | [GitHub CODEOWNERS](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) |
| `.github/pull_request_template.md` | Default pull request checklist and review prompt. | [PR templates](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/about-issue-and-pull-request-templates) |
| `.github/ISSUE_TEMPLATE/bug_report.yml` | Structured bug report issue form. | [Issue forms syntax](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-issue-forms) |
| `.github/ISSUE_TEMPLATE/feature_request.yml` | Structured feature request issue form. | [Issue forms syntax](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-issue-forms) |

## Backend Config

Most backend configuration lives in `backend/pyproject.toml`.

| File or section | What it controls | Reference docs |
| --- | --- | --- |
| `backend/pyproject.toml` `[project]` | Backend package metadata, Python version, and runtime dependencies. | [pyproject.toml specification](https://packaging.python.org/en/latest/specifications/pyproject-toml/), [Project metadata](https://packaging.python.org/en/latest/specifications/declaring-project-metadata/) |
| `backend/pyproject.toml` `[dependency-groups]` | Development dependency group used by `uv sync`. | [uv dependency groups](https://docs.astral.sh/uv/concepts/projects/dependencies/#dependency-groups) |
| `backend/pyproject.toml` `[build-system]` and `[tool.hatch.*]` | Hatchling build backend and wheel package discovery for the `src/` layout. | [Hatch build configuration](https://hatch.pypa.io/latest/config/build/) |
| `backend/pyproject.toml` `[tool.pytest.ini_options]` | pytest test paths, `src` import path, and async test mode. | [pytest configuration](https://docs.pytest.org/en/stable/reference/customize.html) |
| `backend/pyproject.toml` `[tool.coverage.*]` | Coverage.py source, branch coverage, reporting, and 85% threshold. | [Coverage.py configuration](https://coverage.readthedocs.io/en/latest/config.html) |
| `backend/pyproject.toml` `[tool.ruff.*]` | Ruff lint and format settings, selected rule families, complexity, nesting, and test-file ignores. | [Ruff configuration](https://docs.astral.sh/ruff/configuration/) |
| `backend/pyproject.toml` `[tool.importlinter]` | Clean Architecture layer contract for backend package imports. | [Import Linter configuration](https://import-linter.readthedocs.io/en/stable/usage.html) |
| `backend/pyproject.toml` `[tool.deptry]` | Dependency analysis settings and per-rule ignores. | [deptry configuration](https://deptry.com/usage/#configuration) |
| `backend/pyproject.toml` `[tool.ty.*]` | Astral ty type-checker source roots, environment roots, and warning-as-error behaviour. | [ty configuration](https://docs.astral.sh/ty/reference/configuration/) |
| `backend/uv.lock` | Locked backend dependency graph generated by uv. | [uv lockfile docs](https://docs.astral.sh/uv/concepts/projects/layout/#the-lockfile) |

## Frontend Config

| File | What it controls | Reference docs |
| --- | --- | --- |
| `frontend/package.json` | npm package metadata, scripts, runtime dependencies, and dev dependencies. | [npm package.json](https://docs.npmjs.com/cli/v11/configuring-npm/package-json) |
| `frontend/package-lock.json` | Locked npm dependency graph used by `npm ci`. | [npm package-lock.json](https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json) |
| `frontend/tsconfig.json` | TypeScript project references and shared path aliases. | [TypeScript tsconfig reference](https://www.typescriptlang.org/tsconfig/) |
| `frontend/tsconfig.app.json` | Strict TypeScript compiler options for browser app and tests. | [TypeScript compiler options](https://www.typescriptlang.org/docs/handbook/compiler-options.html) |
| `frontend/tsconfig.node.json` | TypeScript compiler options for Node-side config files. | [TypeScript project references](https://www.typescriptlang.org/docs/handbook/project-references.html) |
| `frontend/vite.config.ts` | Vite React/Tailwind plugins, path aliases, dev server port, and `/api` proxy. | [Vite config reference](https://vite.dev/config/) |
| `frontend/vitest.config.ts` | Vitest React test setup, jsdom environment, aliases, coverage includes/excludes, and thresholds. | [Vitest config reference](https://vitest.dev/config/) |
| `frontend/playwright.config.ts` | Playwright E2E test directory, setup/teardown, browser project, tracing, timeout, and serial execution. | [Playwright test configuration](https://playwright.dev/docs/api/class-testconfig) |
| `frontend/.oxlintrc.json` | Oxlint rules, correctness category severity, environments, complexity, and max-depth. | [Oxlint configuration](https://oxc.rs/docs/guide/usage/linter/config.html) |
| `frontend/eslint.config.cjs` | ESLint naming and file/folder casing rules not covered by Oxlint. | [ESLint configuration files](https://eslint.org/docs/latest/use/configure/configuration-files), [typescript-eslint naming convention](https://typescript-eslint.io/rules/naming-convention/), [eslint-plugin-check-file](https://www.npmjs.com/package/eslint-plugin-check-file) |
| `frontend/knip.json` | Knip entry points and project file globs for dependency analysis. | [Knip configuration](https://knip.dev/reference/configuration) |
| `frontend/steiger.config.js` | Feature-Sliced Design architecture linting rules and local ignores. | [Steiger](https://github.com/feature-sliced/steiger), [Feature-Sliced Design](https://feature-sliced.design/) |
| `frontend/typedoc.json` | TypeDoc Markdown reference generation entry points and output path under `docs/reference/frontend`. | [TypeDoc options](https://typedoc.org/options/), [typedoc-plugin-markdown](https://typedoc-plugin-markdown.org/docs/options) |
| `frontend/components.json` | shadcn/ui style, Tailwind CSS location, path aliases, and icon library. | [shadcn components.json](https://ui.shadcn.com/docs/components-json) |
| `frontend/index.html` | Vite HTML entry document. | [Vite index.html and project root](https://vite.dev/guide/#index-html-and-project-root) |

## Documentation Config

| File | What it controls | Reference docs |
| --- | --- | --- |
| `zensical.toml` | Documentation site metadata, navigation, theme features, palettes, and mkdocstrings Python handler settings. | [Zensical documentation](https://zensical.org/), [mkdocstrings](https://mkdocstrings.github.io/) |
| `scripts/export_openapi.py` | Script used by docs tasks and CI to export the FastAPI OpenAPI schema into `docs/reference/openapi.json`. | [FastAPI OpenAPI docs](https://fastapi.tiangolo.com/how-to/extending-openapi/) |
| `docs/reference/openapi.json` | Generated OpenAPI contract checked by docs builds and used as API reference material. | [OpenAPI specification](https://spec.openapis.org/oas/latest.html) |
| `docs/reference/frontend/**` | Generated TypeDoc Markdown output. Regenerate with `task docs:generate`. | [TypeDoc](https://typedoc.org/), [typedoc-plugin-markdown](https://typedoc-plugin-markdown.org/) |
