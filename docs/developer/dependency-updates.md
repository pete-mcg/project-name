---
title: Dependency Updates
---

# Dependency Updates

Use this when refreshing dependencies to the latest versions allowed by the current version constraints, including major versions.

## Update

```sh
task deps:update
```

The frontend uses [npm-check-updates](https://github.com/raineorshine/npm-check-updates) to update version ranges in `frontend/package.json`, then runs `npm install` to update `frontend/package-lock.json` and installed packages.

The backend uses `uv lock --upgrade` followed by `uv sync`. This respects the constraints in `backend/pyproject.toml`; the current `>=` constraints allow major upgrades. It updates `backend/uv.lock` and installed packages.

Major upgrades can require code changes.

## Check

```sh
task ci
```

Review the manifest and lockfile diffs before committing.
