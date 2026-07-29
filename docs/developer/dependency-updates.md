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

The project manifests (`pyproject.toml` and `package.json`) define the versions the project is compatible with. The lockfiles (`uv.lock` and `package-lock.json`) record the exact tested resolutions used for reproducible installs. You therefore do not need to update a manifest unless you intend to change a version constraint.

## Check

```sh
task ci
```

Review the lockfile diffs before committing.
