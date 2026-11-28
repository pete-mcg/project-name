---
title: Dependency Updates
---

# Dependency Updates

Use this to refresh backend and frontend dependencies, including major upgrades.

## Update

```sh
task deps:update
```

- **Frontend** runs `pnpm update --latest` to update `frontend/package.json`, `frontend/pnpm-lock.yaml`, and installed packages. This can also update the pnpm version pinned in `packageManager`.
- **Backend**: uses `uv lock --upgrade` followed by `uv sync`. This respects the constraints in `backend/pyproject.toml`; the current `>=` constraints allow major upgrades. It updates `backend/uv.lock` and installed packages.

## Runtime upgrades

The ecosystem and package manager versions are defined across the following files. Ensure these remain consistent.
E.g. A dependabot update to a Docker image version, does not update the files.

**Node.js version**

- frontend/.node-version
- Dockerfile
- frontend/package.json

**pnpm version**

- frontend/package.json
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
