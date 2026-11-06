---
title: Frontend Layers
---

# Frontend Layers

Frontend code lives under `frontend/src`.

The project follows Feature-Sliced Design:

- `app/` owns the application shell, route wiring, providers, and global styles.
- `pages/` compose route-level views.
- `widgets/` compose larger, reusable interface blocks.
- `features/` implement user-facing actions and interactions.
- `entities/` hold UI-facing domain types and related behaviour.
- `shared/` holds API clients, schema validation, shared UI primitives, hooks,
  and utilities.

Imports should flow from higher layers to lower layers. Cross-feature contracts should move through `entities` or `shared` rather than direct feature-to-feature imports.

Frontend files and folders use `kebab-case`. This is enforced by `npm run lint:naming` with `eslint-plugin-check-file`; `__tests__` and FSD `@x` directories are explicit exceptions.
