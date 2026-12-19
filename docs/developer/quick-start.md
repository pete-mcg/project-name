---
title: Quick start
---

# Quick start

Install the [uv](https://docs.astral.sh/uv/getting-started/installation/) version pinned in `.github/workflows/ci.yml`.
uv uses the Python version in `.python-version`.
Run commands from the repository root.

## Install

```shell
uv sync --locked
```

This installs the package in editable mode alongside its development dependencies.
Changes under `src/project_name/` are available immediately.

## Use the package

```shell
uv run python -c "from project_name import get_greeting; print(get_greeting())"
```

The result is `Hello, world!`. To change it, set `PROJECT_NAME_GREETING` or copy
`.env.example` to `.env` in your working directory and edit the message.

## Check and build

```shell
task ci
```

Task is optional. The [development workflow](development-workflow.md#quality-checks)
lists the equivalent uv commands. `uv build` produces a wheel and source distribution in `dist/`.
Install a built wheel into another project's environment with
`uv pip install /path/to/project_name-0.0.0-py3-none-any.whl`.

## Documentation

Read the [documentation](../index.md) in your editor or on GitHub.
