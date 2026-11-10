# Contributing

## Philosophy

> We prefer obvious, readable code over clever tricks.
> When developers can predict where things live and how they're written, the code feels much simpler.

---

## Tech-stack

### General

- Development Approach: Test Driven Development (TDD) _(see [dedicated section](#development-approach))_
- Branching Strategy: Git Flow _(see [dedicated section](#braching-strategy))_
- Containerisation: Docker
- SAST: SonarQube
- Release Automation: Release Please _(see [dedicated section](#releases))_
- Dependency Management: GitHub Dependabot
- Documentation: Zensical
- Commit Naming: i.a.w. Conventional Commit _(see [dedicated section](#commits))_
- Branch Naming: i.a.w. Conventional Branch
- Naming Descriptions: i.a.w. https://github.com/kettanaito/naming-cheatsheet _(see [dedicated section](#name-descriptions))_

### Backend

- Architecture: Clean Architecture with Hexagonal Architecture (ports and adapters) _(see [dedicated section](#backend_2))_
- Language: Python
- Build: Hatchling
- Framework: FastAPI + Uvicorn
- Testing: pytest & pytest-cov (>= 85%)
- Package Manager: uv
- Formatter: Ruff
- Linter: Ruff
- Architecture Linter: Import Linter
- Dependency Linter: deptry
- Type Checking: Pyrefly
- Schema Validation: Pydantic _(see [dedicated section](#api-contract-discipline))_
- Naming Conventions: i.a.w. PEP 8 _(see [dedicated section](#naming-conventions))_

### Frontend

- Architecture: Feature-Sliced Design (FSD) _(see [dedicated section](#frontend_2))_
- Language: TypeScript 7 (strict mode)
- Framework: React 19
- Styling: Tailwind CSS 4 + shadcn/ui + lucide-react
- Build Tool: Vite 8
- Testing: Vitest & @vitest/coverage-v8 (>=85%) (unit/integration) + Playwright (E2E)
- Package Manager: npm
- Formatter: Oxfmt*
- Linter: Oxlint (+ ESLint naming checks for TypeScript identifiers and frontend file/folder casing)
- Architecture Linter: steiger
- Dependency Linter: knip
- Schema Validation: Zod _(see [dedicated section](#api-contract-discipline))_
- Naming Conventions: i.a.w. AirBnB & Google Style Guides _(see [dedicated section](#naming-conventions))_

*In beta

TypeScript 7.0 does not expose a compiler API, so the frontend uses the [recommended side-by-side setup](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/#running-side-by-side-with-typescript-6-0): TypeScript 7 provides `tsc`, while the TypeScript 6 compatibility package supports API-based tools such as typescript-eslint.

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
- Test name references the AC id when it encodes one.

### Frontend

| Test type         | Tool                           | Scope                                       | Location                     |
| ----------------- | ------------------------------ | ------------------------------------------- | ---------------------------- |
| Unit tests        | Vitest                         | Store logic, utility functions, type guards | Co-located `__tests__/` dirs |
| Component tests   | Vitest + React Testing Library | Component rendering, user interactions      | Co-located `__tests__/` dirs |
| Integration tests | Vitest + RTL                   | Multi-component flows                       | `pages/*/__tests__/`         |
| E2E tests         | Playwright                     | Full user flows in browser                  | `frontend/tests/e2e/`        |

Rules:

- Component tests mock the API client at the boundary (typed Zod-validated client in `shared/api/`). Do not hit a real backend from Vitest.
- Page-level integration tests may compose multiple features but still mock the API client.
- E2E specs hit the live frontend and backend without request mocks.

### Test Naming Conventions

See [Naming Conventions](#naming-conventions) section.

## Architecture

### Backend

`backend/` follows **Clean Architecture with Hexagonal Architecture (ports and adapters)**.

Clean Architecture separates domain rules, application use cases, and external details, with dependencies pointing inward. Hexagonal Architecture describes how delivery mechanisms and infrastructure connect to the application through ports and adapters. Both describe the backend's structure:

- `domain/` — entities, value objects, domain services. Pure Python. No I/O, no framework imports.
- `application/` — use cases, ports (interfaces) for infrastructure. Depends on `domain` only.
- `infrastructure/` — adapters for environment configuration and other external systems. Implements `application` ports.
- `presentation/` — entry points and input/output translation for delivery mechanisms such as HTTP APIs or command-line interfaces. The template uses FastAPI routers and Pydantic schemas. Depends on `application`.
- `bootstrap.py` — composition root that creates infrastructure adapters and wires them into application use cases.
- `main.py` — FastAPI setup and ASGI server entry point. Registers routes using the use cases from `bootstrap.py`, configures middleware and lifespan when needed, mounts the built frontend, and exposes `app`.

Dependencies point inward. `domain` knows nothing about anything else. Cross a layer only via an interface defined in the layer being entered.

See the [backend layout](backend-layout.md).

---

### Frontend

`frontend/src/` follows **Feature-Sliced Design**:

- `app/` — entrypoint, providers, routing.
- `pages/` — route-level compositions.
- `widgets/` — composite UI blocks (e.g. chat panel, history sidebar).
- `features/` — user-facing capabilities (e.g. send-message, add-folder).
- `entities/` — domain entities for the UI (e.g. Conversation, Message, Folder, Citation).
- `shared/` — UI kit (shadcn), API client, hooks, utilities, Zod schemas.

Upper layers may import from lower layers, never reverse. Cross-feature imports go through `entities` or `shared`.

See the [frontend layout](frontend-layout.md).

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

## Releases

Follows **SemVer** (Major.Minor.Patch) and managed with **Release Please**

```
fix: -> patch
feat: -> minor
BREAKING CHANGE / ! -> major
Other prefixes ignored
```

- Is setup to allow for pre-releases, to maintain v0 major.
- "fix" is strictly interpreted as "fix to something **already** released". For fixes to something not yet released, use chore.

---

## Pull Requests

- Adhere to the [Pull Request template](https://github.com/pete-mcg/fast-api-react-template/blob/main/.github/pull_request_template.md).
- **Write small pull requests:** Aim to create small, focused pull requests that fulfill a single purpose. Smaller pull requests are easier and faster to review and merge, leave less room to introduce bugs, and provide a clearer history of changes.
  - Aim for changes that can be reviewed in roughly 15-60 minutes.
  - Max LoC: 400. Over this, is by exception. Useful references:
    - https://graphite.com/guides/code-review-best-practices
    - https://smartbear.com/learn/code-review/best-practices-for-peer-code-review
    - https://google.github.io/eng-practices/review/developer/small-cls.html
- Before merges, the following must pass:
  - CI (quality gate passes)
  - PR Title Quality Check
  - Closed the issues identified by SonarCloud
  - Closed comments by GitHub Copilot

### Reviewing

> Reviewers: please consider these before approval.

- [ ] Does it pass all automated checks?
- [ ] Does it pass all non-automatable conventions (e.g. SLA functions, naming conventions)
- [ ] Is the approach reasonable? (e.g. not over-engineered)
- [ ] Is the PR focussed and fulfiling a single purpose?

### Commit Messages

**feature --> dev (squash merge)**

```
PR Title:
<Conventional Commit message>

PR Body:
<Follow Template>

Commit Title
<PR title> (#<PR Number>)

Commit Body:
<optional terse enumeration from PR body>
```

**dev --> main (merge)**

```
PR Title:
chore: sync main with dev.

PR Body:
<Enumerate all PRs composed>

Commit Title:
<PR title> (#<PR Number>)

Commit Body:
<Empty>
```

---

## Deployment Environments

Intended deployment environments:

- **Production**: live user facing application.
- **Staging**: customer facing deployment - usually used for feature previews and UAT.
- **Testing**: stable internal deployment - usually used to QA new features and changes as part of the development cycle.
- **Development**: unstable internal deployment.

---

## Braching Strategy

Git Flow branching strategy.

main <- dev <- feature | fix etc.

- feature -> dev are SQUASH MERGE only.
- dev -> main are MERGE only.
- hotfix -> main are SQUASH-MERGE only.

Descriptions:

- **main**
  - Contains Production code; each commit should represent a stable working version of the app.
  - Merges into this branch are _not_ to be squashed.
- **dev**
  - Primary integration branch for all new code.
  - Preferred method is squash-merge, unless the source branch is cleaned (follows conventional commits) and merge may be permitted.
- **feature**
  - Used to incorporate new code into the development branch.

**Hotfix Process:**
Create hotfix branch off of main. Raise a PR into main and development.

```
ISA-1504-HOTFIX branch -> PR -> main -> merge
ISA-1504-HOTFIX branch -> PR -> development -> merge
```

Then, delete the hotfix branch.

> Do NOT merge `main` into `dev` just to "catch up". This risks pulling production / release history, tags-related commits, merge structure etc, and leaves non-linear history.
> Do not be confused if `main` is ahead of `dev`. Their commit history does not need to align; it's the code that must be aligned.

---

## Packages

Three packages:

- playground (uses any branch tagged with commit hash)
- dev (uses dev branch tagged with commit hash)
- prod (uses main branch tagged with release)

---

## Dependabot

If a dependabot branch is behind `dev`, comment `@dependabot rebase` within the respective dependabot PR; otherwise, it will rebase itself at the set schedule set in the `.github/dependabot.yml`. If the packages have been since updated since the PR was opened and you do `@depandabot rebase`, dependabot will respond "Looks like these dependencies are up-to-date now, so this is no longer needed." and close the PR automatically.

---

## CI/CD

### CI

> CI pipeline tasks are ordered to fail as early as possible. Very fast checks first before expensive checks.

- Runs on every pull request.
- Runs on every push to `dev` or `main`.
- Ensures that code builds or transpiles.
- Ensures that tests pass.
- Uses SonarQube Cloud Automatic Analysis independently of this workflow.
- Ensures that publish artefact(s) can be created (i.e. container image is created **but not published**)

Must be run as part of every pull request and push to development or main branches.

### CD

- Artefact generation (e.g. container builds) must be manually triggered so as to avoid unnecessary actions usage and clutter in repositories (see `publish-playground-image.yml` for example).
- Automatic deployment (using GitHub actions) may be configured (see `deploy.yml`)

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

| Item                                        | Naming Style                                                    | Example                                  | Ruff coverage  |
| ------------------------------------------- | --------------------------------------------------------------- | ---------------------------------------- | -------------- |
| Variables                                   | `snake_case`                                                    | `user_name`                              | `N806`         |
| Functions                                   | `snake_case`                                                    | `calculate_total`                        | `N802`         |
| Methods                                     | `snake_case`                                                    | `get_value`                              | `N802`         |
| Classes                                     | `PascalCase`                                                    | `HTTPServerError`                        | `N801`         |
| Modules                                     | short `lowercase`; `snake_case` allowed for readability         | `user_service`                           | `N999`         |
| Constants                                   | `SCREAMING_SNAKE_CASE`, usually module-level                    | `MAX_OVERFLOW`                           |                |
| Instance variables                          | `snake_case`                                                    | `item_count`                             |                |
| Packages                                    | short `lowercase`; underscores discouraged                      | `mypackage`                              |                |
| Exceptions                                  | `PascalCase` with `Error` as suffix                             | `ValidationError`                        | `N801`, `N818` |
| Global variables                            | `snake_case`; usually module-internal                           | `module_cache`                           | `N816`         |
| Non-public names                            | single leading underscore plus the normal style for that object | `_helper`, `_InternalClass`, `_MAX_SIZE` |                |
| Keyword conflicts                           | trailing underscore                                             | `class_`                                 |                |
| Magic / dunder names                        | double leading and trailing underscores; only documented names  | `__init__`                               | `N807`         |
| Instance method first argument              | `self`                                                          | `def method(self): ...`                  | `N805`         |
| Class method first argument                 | `cls`                                                           | `def build(cls): ...`                    | `N804`         |
| Type variables                              | short `PascalCase`                                              | `T`, `AnyStr`, `Num`                     |                |
| Covariant type variables                    | short `PascalCase` plus `_co`                                   | `VT_co`                                  | `PLC0105`      |
| Contravariant type variables                | short `PascalCase` plus `_contra`                               | `KT_contra`                              | `PLC0105`      |
| Name-mangled attributes                     | double leading underscore, no trailing underscore               | `__value`                                |                |
| C/C++ extension modules with Python wrapper | leading underscore                                              | `_socket`                                |                |
| Names to avoid                              | avoid single-character variable names `l`, `O`, `I`             | use `L` instead of `l`                   | `E741`         |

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

| Item                      | Naming Style                                                                     | Example                                 | Coverage                                                                      |
| ------------------------- | -------------------------------------------------------------------------------- | --------------------------------------- | ----------------------------------------------------------------------------- |
| Variables                 | `camelCase`                                                                      | `userName`                              | Yes                                                                           |
| Functions                 | `camelCase`                                                                      | `calculateTotal`                        | Partial; `PascalCase` functions are also allowed for React/JSX components     |
| Methods                   | `camelCase`                                                                      | `getValue`                              | Yes                                                                           |
| Properties                | `camelCase`                                                                      | `itemCount`                             | Yes; quoted external property names are exempt                                |
| Parameters                | `camelCase`; intentionally unused parameters may use a single leading underscore | `userId`, `_request`                    | Yes                                                                           |
| Classes                   | `PascalCase`                                                                     | `HttpServerError`                       | Yes                                                                           |
| Interfaces                | `PascalCase`; no `I` prefix                                                      | `UserRepository`                        | Yes                                                                           |
| Type aliases              | `PascalCase`                                                                     | `PaymentStatus`                         | Yes                                                                           |
| Enums                     | `PascalCase`                                                                     | `OrderState`                            | Yes                                                                           |
| Enum members              | `PascalCase`                                                                     | `PendingReview`                         | Yes                                                                           |
| Type parameters           | single `PascalCase` letter, or descriptive `PascalCase`                          | `T`, `TValue`                           | Yes for casing                                                                |
| Constants                 | `SCREAMING_SNAKE_CASE` for module-level immutable values                         | `MAX_RETRY_COUNT`                       | Partial; casing is allowed, but immutability and shared intent are not proven |
| Local constants           | `camelCase`, unless they are true shared constants                               | `maxRetryCount`                         | Yes                                                                           |
| Static readonly constants | `SCREAMING_SNAKE_CASE`                                                           | `DEFAULT_TIMEOUT_MS`                    | Yes                                                                           |
| Boolean values            | `camelCase`, usually with `is`, `has`, `can`, or `should`                        | `isEnabled`                             | Partial; casing is enforced, prefixes are guidance only                       |
| React/JSX components      | `PascalCase`                                                                     | `UserProfile`                           | Partial; `PascalCase` is allowed, but component intent is not detected        |
| Hooks                     | `camelCase`, starting with `use`                                                 | `useUserProfile`                        | Partial; casing is enforced, `use` prefix is guidance only                    |
| Namespaces                | `PascalCase`                                                                     | `ValidationRules`                       | No                                                                            |
| Module namespace imports  | `camelCase`                                                                      | `import * as userApi from './user-api'` | Yes                                                                           |
| Files                     | `kebab-case`                                                                     | `user-profile.ts`                       | Yes                                                                           |
| Test files                | same base name as the file under test, with `.spec` or `.test`                   | `user-profile.spec.ts`                  | Yes                                                                           |
| Directories               | `kebab-case`                                                                     | `user-profile`                          | Yes                                                                           |

**Rule of Thumb:**

> Almost everything that holds a value is `camelCase` (variables, functions, methods, parameters and properties)
>
> Anything that names a type is `PascalCase` (classes, interfaces, type aliases, enums, React components and generic type parameters)
>
> Stable, shared constants are `SCREAMING_SNAKE_CASE`.
>
> Intentionally unused parameters may use a single leading underscore, e.g. `_request`.
>
> Files and directories are `kebab-case`, enforced by `eslint-plugin-check-file` through `npm run lint:naming`. The existing `__tests__` test directory and Feature-Sliced Design `@x` cross-import directory names are explicit exceptions.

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
- Vitest searches for `test(...)` / `it(...)` within files `*.test.ts(x)` / `*.spec.ts(x)`. We prefer `*test.ts(x)` within this repo.
- Playwright searches for `test(...)` within files `*.test.ts` / `*.spec.ts`. We prefer `*.spec.ts` within this repo.

**Objective:** Treat the test name as the documentation - a failing test name should tell you both the scenario and the broken behaviour without reading the body.

Each test case name must describe:

```
subject + scenario + expected behaviour + AC_ID?
```

Read as `"Given [subject], when [scenario] then [expected behaviour]"`, with an optional AC_ID.

##### Cheat Sheet

| Test type                      | File/module naming                                               | Test case naming pattern                                                                   |
| ------------------------------ | ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| **Backend unit tests**         | `backend/tests/unit/.../test_<source_module>.py`                 | `test_<subject>__<scenario>__<expected_behavior>[__ac_<id>]()`                             |
| **Backend integration tests**  | `backend/tests/integration/test_<entrypoint_or_feature>.py`      | `test_<subject>__<scenario>__<expected_behavior>[__ac_<id>]()`                             |
| **Backend contract tests**     | `backend/tests/integration/contracts/test_<contract_subject>.py` | `test_<subject>__<scenario>__<expected_behavior>[__ac_<id>]()`                             |
| **Frontend unit tests**        | Co-located `__tests__/<unit>.test.ts` or `<unit>.test.ts`        | `describe('<subject>')` + `it('<scenario> -> <expected behavior> [AC-<id>]')`              |
| **Frontend component tests**   | Co-located `__tests__/<component>.component.test.tsx`            | `describe('<subject>')` + `describe('<scenario>')` + `it('<expected behavior> [AC-<id>]')` |
| **Frontend integration tests** | `pages/<page>/__tests__/<flow>.integration.test.tsx`             | `describe('<subject>')` + `it('<scenario> -> <expected behavior> [AC-<id>]')`              |
| **E2E tests**                  | `frontend/tests/e2e/<journey>.spec.ts`                           | `test('<subject>: <scenario> -> <expected behavior> @AC-<id>')`                            |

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
def test_create_document__title_is_blank__raises_validation_error__ac_3():
    ...
```

```python
# backend/tests/integration/test_documents_api.py
def test_post_documents__with_sqlite_chroma_and_filesystem__persists_document_and_returns_201__ac_8():
    ...
```

```python
# backend/tests/integration/contracts/test_error_response_contract.py
def test_error_response__validation_failure__matches_problem_json_contract__ac_12():
    ...
```

```ts
// frontend/src/entities/document/__tests__/documentStore.test.ts
describe("documentStore", () => {
  it("document is opened -> sets selected document [AC-3]", () => {
    // ...
  });
});
```

```tsx
// frontend/src/features/upload/__tests__/UploadButton.component.test.tsx
describe("UploadButton", () => {
  describe("user selects a file", () => {
    it("shows the selected filename [AC-8]", () => {
      // ...
    });
  });
});
```

```tsx
// frontend/src/pages/documents/__tests__/documentUpload.integration.test.tsx
describe("Document upload flow", () => {
  it("upload completes -> shows generated summary [AC-8]", () => {
    // ...
  });
});
```

```ts
// frontend/tests/e2e/document-upload.spec.ts
test("document upload journey: user uploads a PDF -> sees the generated summary @AC-8", async ({
  page,
}) => {
  // ...
});
```

---

## Linters

A lot of time can be spent configuring the rules for the linter.
The philosophy here is to use the defaults configured by the creators -- the presumed subject matter experts -- and then add additional rules as required.

### Backend

Out of the box, Ruff (0.15.17) enables a set of rules; in `preview` mode which our config is set to, this default ruleset is being expanded.

Our linter is configured to use the `preview` default ruleset, and extended with the following rules:

- `D` (docstrings)
- `N` (naming)
- `C901` (complexity)
- `PLR1702` (nesting)

### Frontend

Out of the box, oxlint (1.64.0) `warns` on every rule that is in the "correctness" category from the following sources/plugins: ESLint, unicorn, typescript, and oxc.

Our linter is configured to use this same default ruleset, except elevated to `error`, and extended with the following rules:

- `complexity`
- `max-depth`

---

## Code Comments

Use comments only for "why", not "what". All comments begin with prefix `why:`
