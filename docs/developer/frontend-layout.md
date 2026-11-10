---
title: Frontend Layout
---

# Frontend Layout

Frontend code lives under `frontend/src`.

Frontend files and folders use `kebab-case`; `__tests__` and FSD `@x` directories are explicit exceptions. See the [naming conventions](contributing.md#naming-conventions).

The project follows [**Feature-Sliced Design (FSD) v2.1**](https://feature-sliced.design/llms-small.txt): organise code by its purpose in the application, with explicit dependency boundaries.

## Start with pages

Keep a page's UI, state, requests and business logic together. Extract code to lower layers when there is a real need for reuse. A page can contain substantial logic; it does not need to be only a composition of features and entities.

Use only the layers and folders that help the project. Do not create an entity for every backend resource or a feature for every interaction.

## Layers

Layers have standard names and responsibilities. From highest to lowest:

| Layer      | Responsibility                                                                                                                                                |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `app`      | Application setup: entrypoint, providers, routing, global styles and store configuration.                                                                     |
| `pages`    | Complete screens, including their local UI, loading/error states and logic.                                                                                   |
| `widgets`  | Large, self-contained UI blocks reused across pages, or independent blocks within a complex page. Keep a block that forms most of a single page in that page. |
| `features` | Important user interactions, usually reused across pages, such as adding an item to a basket.                                                                 |
| `entities` | Reusable business concepts, such as a product: their models, validation, business logic and visual representations. This layer is optional.                   |
| `shared`   | Foundation code: UI kit, API access, configuration and focused libraries. Contains no application business logic.                                             |

Do not introduce custom layers.

## Slices and segments

A **slice** groups code by business meaning, for example `pages/home` or `features/add-to-basket`. Keep related code together and slices independent.

Within a slice, **segments** group code by technical purpose:

| Segment  | Contents                                   |
| -------- | ------------------------------------------ |
| `ui`     | Components, styles and display logic.      |
| `api`    | Requests, response types and data mappers. |
| `model`  | State, schemas and business logic.         |
| `lib`    | Internal library code needed by the slice. |
| `config` | Configuration and feature flags.           |

For example, `pages/home/ui/home-page.tsx` is a UI module in the `home` page slice. Add segments only when needed.

`app` and `shared` have segments directly, without slices: for example, `app/styles` and `shared/api`. Name custom segments by purpose; avoid generic buckets such as `components`, `hooks` or `types`.

Related slices may be grouped in a folder when this improves navigation. A slice group contains only slices: no shared code, segments or group-level public API. Grouping does not change dependency rules.

## Imports and public APIs

- Imports between layers flow from higher to lower. A slice may import from itself and from layers strictly below it. It must not import from higher layers or other slices on the same layer by default.
- Within `app` or `shared`, segments may import one another freely.
- Give each slice, and each segment in `app` and `shared`, a public API, normally `index.ts`. Consumers import through that API, without reaching into internal files.
- Export only what consumers need, using explicit exports rather than `export *`.
- Inside a slice, use relative imports to the actual files. Avoid importing through the slice's own index, which can create circular dependencies. Across slices, use the project's layer aliases, such as `@pages/` and `@shared/`.
- Avoid redundant segment-level index files inside slices. If a broad `shared/ui` or `shared/lib` index causes bundle issues, expose separate public APIs per component or library.

For example, `app` can import `HomePage` from `@pages/home`; it should not import from `@pages/home/ui/home-page`.

Resolve dependencies between sibling slices by composing them in a higher layer, passing props or render props, merging closely related slices, or extracting genuinely reusable code to a suitable lower layer.

Put cross-feature contracts in `entities` for business concepts or `shared` for generic contracts, rather than importing directly between features.

For unavoidable relationships between entities, use an explicit cross-import API: `entities/song/@x/artist.ts` exports what `entities/artist` needs. Keep this exception narrow and avoid circular dependencies.

## Placement decisions

- Keep request functions, backend response types and mappers together in `api`. Simple CRUD access can live in `shared/api`; it does not require an entity. Keep business rules in the owning slice.
- Keep types, helpers and assets close to their use. Avoid collecting unrelated code in `shared/types`, `utils` or `helpers`, or all static files in an `assets` segment. Give shared libraries a focused purpose and document their scope.
- Keep slice-specific images in that slice's `ui`, and business-related assets beside their logic. Reusable images belong in `shared/ui`; global styles and fonts belong in `app`. Files served unchanged can use the framework's `public` folder.
- Put simple page layouts in `shared/ui` or `app/layouts`. Compose layouts that depend on features or widgets in `app`, or inject content through props.
