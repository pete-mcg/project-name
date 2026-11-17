---
title: Dependency Updates
---

# Dependency Updates

Use this when refreshing dependencies to the latest versions allowed by the current version constraints, including major versions.

## Update

```sh
task deps:update
```

- **Frontend**: uses [npm-check-updates](https://github.com/raineorshine/npm-check-updates) to update version ranges in `frontend/package.json`, then runs `npm install` to update `frontend/package-lock.json` and installed packages.
- **Backend**: uses `uv lock --upgrade` followed by `uv sync`. This respects the constraints in `backend/pyproject.toml`; the current `>=` constraints allow major upgrades. It updates `backend/uv.lock` and installed packages.

## Runtime upgrades

Dependabot can update Docker image versions, but does not update the runtime version files. For each Node or Python upgrade:

1. In `Dockerfile`, update the number after `FROM node:` or `FROM python:`. Keep the suffix (such as `-trixie-slim`) unchanged. Skip this if Dependabot already updated it.
2. Copy that number, without the suffix, into `.node-version` for Node or `backend/.python-version` for Python (for example, `26.13.0` or `3.15.1`).
3. If raising the minimum supported version, update `engines.node` in `frontend/package.json` or `requires-python` in `backend/pyproject.toml`. For example, `>=26.0.0` means Node 26.0.0 or newer.
4. **Node:** [install](https://nodejs.org/en/download/) the selected version locally, then run `node --version` to confirm it matches `.node-version`.
5. **Node:** from `frontend/`, run `npm install --save-dev @types/node@26`. Replace `26` with the first number of your Node version. This updates the TypeScript definitions and lockfile.
6. **Python:** from `backend/`, run `uv sync`. It selects the Python version from `.python-version` and updates the lockfile if needed.

## Check

After any dependency or runtime upgrade, run this from the repository root:

```sh
task ci
```
