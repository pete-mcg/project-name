---
title: Dependency Updates
---

# Dependency Updates

Use this to refresh Python dependencies, including major upgrades, and update agent skills.

## Update

```sh
task update:deps
```

- **Python** runs `uv sync --upgrade` to update `uv.lock` and installed packages within the constraints in `pyproject.toml`. The current `>=` constraints allow major upgrades.
- **Agent skills** sets `AI_AGENT=codex` for `npx --yes skills@latest update --project --yes` so the updater selects `.agents/skills/` even on machines with Claude Code installed. The task then configures each skill for manual invocation by Codex agents.

## Runtime upgrades

The ecosystem and package manager versions are defined across the following files. Ensure these remain consistent.

**Python version**

- .python-version
- pyproject.toml
- uv.lock
- .sonarcloud.properties

**uv version**

- .github/workflows/ci.yml

## Check

After any dependency or runtime upgrade, run the full checks from the repository root:

```sh
task ci
```
