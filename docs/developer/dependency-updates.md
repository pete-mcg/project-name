---
title: Dependency Updates
---

# Dependency Updates

Use this to refresh backend and frontend dependencies, including major upgrades, and update agent skills.

## Update

```sh
task update:deps
```

- **Frontend** runs `pnpm update --latest` to update `frontend/package.json`, `frontend/pnpm-lock.yaml`, and installed packages. This can also update the pnpm version pinned in `packageManager`.
- **Backend** runs `uv sync --upgrade` to update `backend/uv.lock` and installed packages within the constraints in `backend/pyproject.toml`. The current `>=` constraints allow major upgrades.
- **Agent skills** sets `AI_AGENT=codex` for `pnpm dlx skills@latest update --project --yes` so the updater selects `.agents/skills/` even on machines with Claude Code installed. The task then configures each skill for manual invocation by Codex agents.

## Runtime upgrades

The ecosystem and package manager versions are defined across the following files. Ensure these remain consistent.
E.g. A dependabot update to a Docker image version, does not update the files.

**Node.js version**

- frontend/.node-version
- Dockerfile
- frontend/package.json

**pnpm version**

- frontend/package.json
- frontend/pnpm-lock.yaml
- Dockerfile

**Python version**

- backend/.python-version
- Dockerfile
- backend/pyproject.toml
- backend/uv.lock
- .sonarcloud.properties

**uv version**

- Dockerfile
- .github/workflows/ci.yml

The following command checks for consistency:

```sh
task check:versions
```

## Check

After any dependency or runtime upgrade, run the full checks from the repository root:

```sh
task ci
```
