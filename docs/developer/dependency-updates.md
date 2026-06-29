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

## Check

```sh
task ci
```

Review the lockfile diffs before committing.
