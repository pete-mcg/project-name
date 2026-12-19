---
title: Package Layout
---

# Package Layout

Package code lives under `src/project_name`.

- `__init__.py` exposes the public `get_greeting()` function and package version.
- `main.py` returns the configured greeting.
- `settings.py` loads greeting configuration from environment variables or `.env`, with a default of `Hello, world!`.
- `py.typed` marks the package as typed.

Tests live under `tests/`. Add modules as the project needs them.
