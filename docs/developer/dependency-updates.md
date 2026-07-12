---
title: Dependency Updates
---

# Dependency Updates

Use this when refreshing dependencies to the latest versions allowed by the current version constraints.

## Update

```sh
task deps:update
```

This updates `backend/uv.lock` and `frontend/package-lock.json` without widening the project constraints.

The project manifest (`pyproject.toml` / `package.json`) defines versions you project is compatible with. The lock files (`uv.lock` / `package-lock.json`) records the exact tested resolution used for reproducible installs. You therefore do not need to update the manifest.

## Check

```sh
task ci
```

Review the lockfile diffs before committing.
