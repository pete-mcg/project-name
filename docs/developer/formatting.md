---
title: Formatting
---

# Formatting

The backend and frontend have their own formatters. You can optionally format the repository-level files outside those directories with:

```sh
task format:root
```

The equivalent command is:

```sh
npx --yes oxfmt@latest "." "!**/.claude/**" "!**/.agents/**" "!**/backend/**" "!**/frontend/**"
```

This command formats files in place. It excludes the backend, frontend, Claude, and agent directories so their dedicated tooling and configuration remain in control.
