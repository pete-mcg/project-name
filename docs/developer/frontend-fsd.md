---
title: Frontend FSD
---

# Frontend FSD

Frontend code lives under `frontend/src`.

The project follows Feature-Sliced Design:

- `app/` owns the application shell, route wiring, and global styles.
- `pages/` compose route-level views.
- `widgets/` compose larger interface blocks such as chat panels and history sidebars.
- `features/` implement user actions such as sending messages, adding folders, reindexing, and selecting models.
- `entities/` hold UI-facing domain types such as conversations, messages, folders, and citations.
- `shared/` holds API clients, schema validation, shared UI primitives, and utilities.

Imports should flow from higher layers to lower layers. Cross-feature contracts should move through `entities` or `shared` rather than direct feature-to-feature imports.

Frontend files and folders use `kebab-case`. This is enforced by `npm run lint:naming` with `eslint-plugin-check-file`; `__tests__` and FSD `@x` directories are explicit exceptions.
