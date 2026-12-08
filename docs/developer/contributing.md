---
title: Contributing
---

# Contributing

## Tech-stack

### General

- Development Approach: Test Driven Development (TDD) _(see [dedicated section](#development-approach))_
- Branching Strategy: Git Flow _(see [dedicated section](development-workflow.md#branching-strategy))_
- Containerisation: Docker
- SAST: SonarQube
- Release Automation: Release Please _(see [dedicated section](development-workflow.md#releases))_
- Dependency Management: GitHub Dependabot
- Documentation: Zensical
- Commit Naming: i.a.w. Conventional Commit _(see [dedicated section](#commits))_
- Branch Naming: i.a.w. Conventional Branch
- Naming Descriptions: i.a.w. kettanaito/naming-cheatsheet _(see [dedicated section](#name-descriptions))_

### Backend

- Ecosystem: Python
- Language: Python
- Package Manager: uv
- Build: Hatchling
- Framework: FastAPI + Uvicorn
- Architecture: Clean Architecture with Hexagonal Architecture (ports and adapters) _(see [dedicated section](backend-layout.md))_
- Testing: pytest & pytest-cov (>= 85%)
- Formatter: Ruff
- Linter: Ruff
- Architecture Linter: Import Linter
- Dependency Linter: deptry
- Type Checking: ty*
- Schema Validation: Pydantic _(see [dedicated section](#api-contract-discipline))_
- Naming Conventions: i.a.w. PEP 8 _(see [dedicated section](#naming-conventions))_

### Frontend

- Ecosystem: Node.js
- Language: TypeScript 7 (strict mode)
- Package Manager: pnpm
- Framework: React 19
- Styling: Tailwind CSS 4 + shadcn/ui + lucide-react
- Build Tool: Vite 8
- Architecture: Feature-Sliced Design (FSD) _(see [dedicated section](frontend-layout.md))_
- Testing: Vitest & @vitest/coverage-v8 (>=85%) (unit/integration) + Playwright (E2E)
- Formatter: Oxfmt*
- Linter: Oxlint (+ ESLint naming checks for TypeScript identifiers and frontend file/folder casing)
- Architecture Linter: steiger
- Dependency Linter: knip
- Schema Validation: Zod _(see [dedicated section](#api-contract-discipline))_
- Naming Conventions: i.a.w. AirBnB & Google Style Guides _(see [dedicated section](#naming-conventions))_

*In beta

TypeScript 7.0 does not expose a compiler API, so the frontend uses the [recommended side-by-side setup](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/#running-side-by-side-with-typescript-6-0): TypeScript 7 provides `tsc`, while the TypeScript 6 compatibility package supports API-based tools such as typescript-eslint. This can be simplified back to a single `typescript` dependency once `typescript-eslint` is no longer needed (for example, if Oxlint adds `naming-convention` support) or once TypeScript 7.1+ is stable and API-based tools no longer require TypeScript 6.

---

## Development Approach

**Test-Driven Development (TDD)**

1. Write failing tests.
2. Implement the minimum to pass.
3. Refactor without changing behaviour.
4. Run the full relevant test suite before declaring done.

- **Unit tests:** required for every behaviour added — domain logic, application services, pure utilities.
- **Integration tests:** required when a task crosses a real boundary — HTTP endpoint, environment, filesystem, database, or other adapter. Prefer lightweight real infrastructure and temporary resources; mock only true externals that cannot run locally.
- **E2E (Playwright):** added once per epic in the final phase task. Golden path only; edge cases stay in unit/integration layers.

TDD applies to behaviour-bearing code: domain logic, application services, repositories, API endpoints, UI components. It does _not_ sensibly apply to pure scaffolding (creating directories, configuring tooling, writing a Dockerfile, wiring CI).

## Testing Strategy

### Backend

| Test type         | Tool                              | Scope                                                        | Location                               |
| ----------------- | --------------------------------- | ------------------------------------------------------------ | -------------------------------------- |
| Unit tests        | pytest                            | Domain logic and application use cases, with fakes for ports | `backend/tests/unit/`                  |
| Integration tests | pytest + httpx (ASGI test client) | API endpoints through real adapters and temporary resources  | `backend/tests/integration/`           |
| Contract tests    | pytest                            | Pydantic schemas and stable request or response shapes       | `backend/tests/integration/contracts/` |
| E2E tests         | Playwright (driven from frontend) | Full user flows hitting the live backend through the UI      | `frontend/tests/e2e/`                  |

Rules:

- Prefer real lightweight adapters and temporary resources.
- Replace a true external with a deterministic fake at its application port.
- One test module per source module is the default; deviate only when grouping by behaviour reads better.

### Frontend

| Test type         | Tool                           | Scope                                       | Location                     |
| ----------------- | ------------------------------ | ------------------------------------------- | ---------------------------- |
| Unit tests        | Vitest                         | Store logic, utility functions, type guards | Co-located `__tests__/` dirs |
| Component tests   | Vitest + React Testing Library | Component rendering, user interactions      | Co-located `__tests__/` dirs |
| Integration tests | Vitest + RTL                   | Multi-component flows                       | `pages/*/__tests__/`         |
| E2E tests         | Playwright                     | Full user flows in browser                  | `frontend/tests/e2e/`        |

Rules:

- Component tests mock API requests at the boundary (the slice's `api/` module or `shared/api/`). Do not hit a real backend from Vitest.
- Page-level integration tests may compose multiple features but still mock API requests.
- E2E specs hit the live frontend and backend without request mocks.

### Test Naming Conventions

See [Naming Conventions](#naming-conventions) section.

## Architecture

- `backend/src/project_name` follows **Clean Architecture with Hexagonal Architecture (ports and adapters)**. See [backend architecture and layout](backend-layout.md)
- `frontend/src/` follows **Feature-Sliced Design**. See [frontend architecture and layout](frontend-layout.md)

---

## API contract discipline

- Request and response bodies validated with **Pydantic** on backend, **Zod** on frontend.
- Frontend imports types derived from Zod schemas — no hand-rolled response types.
- Public JSON properties use `camelCase`. Backend API DTOs keep Python
  `snake_case` fields internally and define Pydantic aliases when a public name
  differs.

---

## Quality Gate

The following must pass:

```shell
task ci
```

**Note:** Ruff and Oxlint support automatic fixes for many lint violations. Apply safe fixes before wasting tokens (`ruff check . --fix` & `pnpm run lint:fix`).

---

## Commits

> Note, feature branches are squash-merged into dev and only by exception merged, and therefore this is more relevant for the squash-merge commit message than in working branches.

**Standard**: Conventional Commits

- Goal: To be short and specific enough to scan en masse, and enable release automation.
- Commit Prefixes: `build | chore | ci | docs | feat | fix | perf | refactor | revert | style | test`
- Pull request titles are checked with commitlint and must use the same prefix format.
- Length of commit message header <= 100 characters
- All commits must be GPG signed before they can be merged.
- Imperative mood, as if you're completing the sentence "If applied, this commit will..."
- Use the following commit message template:

```
<prefix>(<optional scope>): <short imperative description>
```

---

## Naming

### Name Descriptions

**i.a.w. https://github.com/kettanaito/naming-cheatsheet**

- Names must be **S-I-D: short, intuitive, descriptive**.
- Function pattern: `prefix? + action + highContext + lowContext`
  - Prefixes (optional): `is | has | should | min | max | prev | next`
  - Actions: `get | set | reset | remove | delete | compose | handle`

Examples

```md
getUser
getUserMessages
handleClickOutside
shouldDisplayMessage
```

### Naming Conventions

#### Backend

**i.a.w. PEP 8**

Ruff already will check most of these for you, with the current configuration (mostly through rule `N`). Be aware of those not covered:

| Item                                        | Naming Style                                                    | Example                                  | Ruff coverage          |
| ------------------------------------------- | --------------------------------------------------------------- | ---------------------------------------- | ---------------------- |
| Variables                                   | `snake_case`                                                    | `user_name`                              | `N806`                 |
| Functions                                   | `snake_case`                                                    | `calculate_total`                        | `N802`                 |
| Methods                                     | `snake_case`                                                    | `get_value`                              | `N802`                 |
| Classes                                     | `PascalCase`                                                    | `HTTPServerError`                        | `N801`                 |
| Modules                                     | short `lowercase`; `snake_case` allowed for readability         | `user_service`                           | `N999`                 |
| Constants                                   | `SCREAMING_SNAKE_CASE`, usually module-level                    | `MAX_OVERFLOW`                           |                        |
| Instance variables                          | `snake_case`                                                    | `item_count`                             |                        |
| Packages                                    | short `lowercase`; underscores discouraged                      | `mypackage`                              |                        |
| Exceptions                                  | `PascalCase` with `Error` as suffix                             | `ValidationError`                        | `N801`, `N818`         |
| Global variables                            | `snake_case`; usually module-internal                           | `module_cache`                           | `N816`                 |
| Non-public names                            | single leading underscore plus the normal style for that object | `_helper`, `_InternalClass`, `_MAX_SIZE` |                        |
| Keyword conflicts                           | trailing underscore                                             | `class_`                                 |                        |
| Magic / dunder names                        | double leading and trailing underscores; only documented names  | `__init__`                               | `N807`, `PLW3201`      |
| Instance method first argument              | `self`                                                          | `def method(self): ...`                  | `N805`                 |
| Class method first argument                 | `cls`                                                           | `def build(cls): ...`                    | `N804`                 |
| Type variables                              | short `PascalCase`                                              | `T`, `AnyStr`, `Num`                     |                        |
| Covariant type variables                    | short `PascalCase` plus `_co`                                   | `VT_co`                                  | `PLC0105`              |
| Contravariant type variables                | short `PascalCase` plus `_contra`                               | `KT_contra`                              | `PLC0105`              |
| Name-mangled attributes                     | double leading underscore, no trailing underscore               | `__value`                                |                        |
| C/C++ extension modules with Python wrapper | leading underscore                                              | `_socket`                                |                        |
| Names to avoid                              | avoid single-character names `l`, `O`, `I`                      | use `L` instead of `l`                   | `E741`, `E742`, `E743` |

**Rule of Thumb:**

> Almost everything is `snake_case`.
>
> Classes and exceptions are `PascalCase`.
>
> Constants are `SCREAMING_SNAKE_CASE`.
>
> Files are `snake_case`.

#### Frontend

Common TypeScript expectations found across JS/TS Style Guides (Airbnb, Angular, Google, Microsoft, StandardJS, ts.dev).

| Item                      | Naming Style                                                                     | Example                                 | Coverage                                                                                                                            |
| ------------------------- | -------------------------------------------------------------------------------- | --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Variables                 | `camelCase`                                                                      | `userName`                              | Partial; `let`/`var` require `strictCamelCase`, while `const` also allows `StrictPascalCase` and `UPPER_CASE`                       |
| Functions                 | `camelCase`                                                                      | `calculateTotal`                        | Partial; `StrictPascalCase` is also allowed for React/JSX components                                                                |
| Methods                   | `camelCase`                                                                      | `getValue`                              | Yes; names requiring quotes are exempt                                                                                              |
| Properties                | `camelCase`                                                                      | `itemCount`                             | Yes; names requiring quotes are exempt                                                                                              |
| Parameters                | `camelCase`; intentionally unused parameters may use a single leading underscore | `userId`, `_request`                    | Partial; `strictCamelCase` is enforced, but a single leading underscore is allowed on used parameters too                           |
| Classes                   | `PascalCase`                                                                     | `HttpServerError`                       | Yes                                                                                                                                 |
| Interfaces                | `PascalCase`; no `I` prefix                                                      | `UserRepository`                        | Yes; also forbids an `Interface` suffix                                                                                             |
| Type aliases              | `PascalCase`                                                                     | `PaymentStatus`                         | Yes                                                                                                                                 |
| Enums                     | `PascalCase`                                                                     | `OrderState`                            | Yes                                                                                                                                 |
| Enum members              | `PascalCase`                                                                     | `PendingReview`                         | Yes; names requiring quotes are exempt                                                                                              |
| Type parameters           | single `PascalCase` letter, or descriptive `PascalCase`                          | `T`, `TValue`                           | Yes for casing (`StrictPascalCase`; consecutive capitals such as `TValue` are rejected)                                             |
| Constants                 | `SCREAMING_SNAKE_CASE` for module-level immutable values                         | `MAX_RETRY_COUNT`                       | Partial; `UPPER_CASE` is allowed alongside `strictCamelCase` and `StrictPascalCase`, and immutability/shared intent are not proven  |
| Local constants           | `camelCase`, unless they are true shared constants                               | `maxRetryCount`                         | Partial; `StrictPascalCase` and `UPPER_CASE` are also allowed on all `const` variables                                              |
| Static readonly constants | `SCREAMING_SNAKE_CASE`                                                           | `DEFAULT_TIMEOUT_MS`                    | Yes                                                                                                                                 |
| Boolean values            | `camelCase`, usually with `is`, `has`, `can`, or `should`                        | `isEnabled`                             | Partial; prefixes are guidance only, and `const` booleans also allow `StrictPascalCase` and `UPPER_CASE`                            |
| React/JSX components      | `PascalCase`                                                                     | `UserProfile`                           | Partial; `StrictPascalCase` is allowed, but component intent is not detected                                                        |
| Hooks                     | `camelCase`, starting with `use`                                                 | `useUserProfile`                        | Partial; `use` prefix is guidance only, and `StrictPascalCase` (plus `UPPER_CASE` on `const`) is also allowed                       |
| Namespaces                | `PascalCase`                                                                     | `ValidationRules`                       | No                                                                                                                                  |
| Module namespace imports  | `camelCase`                                                                      | `import * as userApi from './user-api'` | Partial; `StrictPascalCase` and `UPPER_CASE` are also allowed                                                                       |
| Files                     | `kebab-case`                                                                     | `user-profile.ts`                       | Partial; `kebab-case` is enforced on `.ts`/`.tsx` files before the first dot (middle extensions are ignored)                        |
| Test files                | same base name as the file under test, with `.test` (`.spec` for E2E)            | `user-profile.test.ts`                  | Partial; only `kebab-case` before the first dot is enforced; matching source base name and `.test`/`.spec` suffixes are not checked |
| Directories               | `kebab-case`                                                                     | `user-profile`                          | Partial; enforced under `src/` and `tests/` for directories containing `.ts`/`.tsx` files (`__tests__` and `@x` are exempt)         |

**Rule of Thumb:**

> Almost everything that holds a value is `camelCase` (variables, functions, methods, parameters and properties)
>
> Anything that names a type is `PascalCase` (classes, interfaces, type aliases, enums, React components and generic type parameters)
>
> Stable, shared constants are `SCREAMING_SNAKE_CASE`.
>
> Intentionally unused parameters may use a single leading underscore, e.g. `_request`.
>
> Files and directories are `kebab-case`, enforced by `eslint-plugin-check-file` through `pnpm run lint:naming`. The existing `__tests__` test directory and Feature-Sliced Design `@x` cross-import directory names are explicit exceptions.

**References:**

- https://raw.githubusercontent.com/airbnb/javascript/master/README.md
- https://raw.githubusercontent.com/angular/angular/main/adev/src/content/best-practices/style-guide.md
- https://github.com/basarat/typescript-book/blob/master/docs/styleguide/styleguide.md
- https://raw.githubusercontent.com/google/styleguide/gh-pages/tsguide.html
- https://raw.githubusercontent.com/standard/standard/master/RULES.md
- https://ts.dev/style/
- https://raw.githubusercontent.com/microsoft/TypeScript-wiki/main/Coding-guidelines.md

#### Test Naming Conventions

These have been adapted from, among others:

- https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-best-practices
- https://testing.googleblog.com/2014/10/testing-on-toilet-writing-descriptive.html
- https://osherove.com/blog/2005/4/3/naming-standards-for-unit-tests.html

And setup to adhere to the discovery conventions of the specific test runner (below),

- pytest searches for `test_<something>()` within files `test_*.py` / `*_test.py`. We prefer `test_*.py` in this repo.
- Vitest searches for `test(...)` / `it(...)` within files `*.test.ts(x)` / `*.spec.ts(x)` by default. We prefer `*.test.ts(x)` within this repo.
- Playwright searches for `test(...)` within files `*.test.ts` / `*.spec.ts`. We prefer `*.spec.ts` within this repo.

**Objective:** Treat the test name as the documentation - a failing test name should tell you both the scenario and the broken behaviour without reading the body.

Each test case name must describe:

```
subject + scenario + expected behaviour
```

Read as `"Given [subject], when [scenario] then [expected behaviour]"`.

##### Cheat Sheet

| Test type                      | File/module naming                                               | Test case naming pattern                                                          |
| ------------------------------ | ---------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| **Backend unit tests**         | `backend/tests/unit/.../test_<source_module>.py`                 | `test_<subject>__<scenario>__<expected_behaviour>()`                              |
| **Backend integration tests**  | `backend/tests/integration/test_<entrypoint_or_feature>.py`      | `test_<subject>__<scenario>__<expected_behaviour>()`                              |
| **Backend contract tests**     | `backend/tests/integration/contracts/test_<contract_subject>.py` | `test_<subject>__<scenario>__<expected_behaviour>()`                              |
| **Frontend unit tests**        | Co-located `__tests__/<unit>.test.ts`                            | `describe('<subject>')` + `it('<scenario> -> <expected behaviour>')`              |
| **Frontend component tests**   | Co-located `__tests__/<component>.component.test.tsx`            | `describe('<subject>')` + `describe('<scenario>')` + `it('<expected behaviour>')` |
| **Frontend integration tests** | `pages/<page>/__tests__/<flow>.integration.test.tsx`             | `describe('<subject>')` + `it('<scenario> -> <expected behaviour>')`              |
| **E2E tests**                  | `frontend/tests/e2e/<journey>.spec.ts`                           | `test('<subject>: <scenario> -> <expected behaviour>')`                           |

##### Semantics

| Test type            | Subject                                                             | Scenario                                                                      | Expected behaviour                                                                     |
| -------------------- | ------------------------------------------------------------------- | ----------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| Backend unit         | Unit of work: function, use case, entity method, domain rule        | Input state, branch, precondition, collaborator behaviour                     | Return value, exception, event, state change, port call                                |
| Backend integration  | API endpoint, feature slice, repository, graph, adapter-backed flow | Real infrastructure or request condition                                      | HTTP response, persistence effect, filesystem effect, graph output, side effect        |
| Backend contract     | Schema, request/response body, error shape, event payload           | Payload, validation case, event type, error condition                         | Accepted/rejected schema, required fields, stable format, matching contract            |
| Frontend unit        | Function, store, reducer, hook, type guard, utility                 | Input, store state, action, edge case                                         | Returned value, state transition, thrown error, emitted command                        |
| Frontend component   | Rendered component or component state                               | User interaction, props, loading/error/success state, accessibility condition | Visible UI result, callback, validation message, focus movement, ARIA state            |
| Frontend integration | Page, feature slice, multi-component flow                           | Cross-component user action or state transition                               | Coordinated UI outcome, navigation, store update, API boundary call                    |
| E2E                  | User journey or product capability                                  | Realistic user path, starting state, role, data setup, browser interaction    | User completes task, reaches desired state, sees confirmation, receives correct result |

##### Examples

```python
# backend/tests/unit/application/test_create_document.py
def test_create_document__title_is_blank__raises_validation_error():
    ...
```

```python
# backend/tests/integration/test_documents_api.py
def test_post_documents__with_sqlite_chroma_and_filesystem__persists_document_and_returns_201():
    ...
```

```python
# backend/tests/integration/contracts/test_error_response_contract.py
def test_error_response__validation_failure__matches_problem_json_contract():
    ...
```

```ts
// frontend/src/entities/document/__tests__/document-store.test.ts
describe("documentStore", () => {
  it("document is opened -> sets selected document", () => {
    // ...
  });
});
```

```tsx
// frontend/src/features/upload/__tests__/upload-button.component.test.tsx
describe("UploadButton", () => {
  describe("user selects a file", () => {
    it("shows the selected filename", () => {
      // ...
    });
  });
});
```

```tsx
// frontend/src/pages/documents/__tests__/document-upload.integration.test.tsx
describe("Document upload flow", () => {
  it("upload completes -> shows generated summary", () => {
    // ...
  });
});
```

```ts
// frontend/tests/e2e/document-upload.spec.ts
test("document upload journey: user uploads a PDF -> sees the generated summary", async ({
  page,
}) => {
  // ...
});
```

---

## Code Comments

Use comments only for "why", not "what". All comments begin with prefix `why:`
