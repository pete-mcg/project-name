---
title: Contributing
---

# Contributing

## Tech-stack

### General

- Development Approach: Test Driven Development (TDD) _(see [dedicated section](#development-approach))_
- Branching Strategy: Git Flow _(see [dedicated section](development-workflow.md#branching-strategy))_
- SAST: SonarQube
- Release Automation: Release Please _(see [dedicated section](development-workflow.md#releases))_
- Dependency Management: GitHub Dependabot
- Documentation: Markdown
- Commit Naming: i.a.w. Conventional Commit _(see [dedicated section](#commits))_
- Branch Naming: i.a.w. Conventional Branch
- Naming Descriptions: i.a.w. kettanaito/naming-cheatsheet _(see [dedicated section](#name-descriptions))_

### Package

- Ecosystem: Python
- Language: Python
- Package Manager: uv
- Build: Hatchling
- Testing: pytest & pytest-cov (>= 85%)
- Formatter: Ruff
- Linter: Ruff
- Dependency Linter: deptry
- Type Checking: ty
- Schema Validation: Pydantic _(see [dedicated section](#api-contract-discipline))_
- Naming Conventions: i.a.w. PEP 8 _(see [dedicated section](#naming-conventions))_

---

## Development Approach

**Test-Driven Development (TDD)**

1. Write failing tests.
2. Implement the minimum to pass.
3. Refactor without changing behaviour.
4. Run the full relevant test suite before declaring done.

- **Unit tests:** required for every behaviour added — domain logic, application services, pure utilities.
- **Integration tests:** required when a task crosses a real boundary — HTTP endpoint, environment, filesystem, database, or other external dependency. Prefer lightweight real infrastructure and temporary resources; mock only true externals that cannot run locally.

TDD applies to behaviour-bearing code: domain logic, application services, repositories, public API functions. It does _not_ sensibly apply to pure scaffolding (creating directories, configuring tooling, wiring CI).

## Testing Strategy

### Package

| Test type         | Tool                              | Scope                                                        | Location                               |
| ----------------- | --------------------------------- | ------------------------------------------------------------ | -------------------------------------- |
| Unit tests        | pytest                            | Individual functions and classes | `tests/unit/`                          |
| Integration tests | pytest                            | Public API with configuration and temporary resources    | `tests/integration/`                   |
| Contract tests    | pytest                            | Pydantic schemas and stable input or output shapes          | `tests/integration/contracts/`         |

Rules:

- Prefer real lightweight dependencies and temporary resources.
- Replace a true external with a deterministic fake where it is used.
- One test module per source module is the default; deviate only when grouping by behaviour reads better.

### Test Naming Conventions

See [Naming Conventions](#naming-conventions) section.

## Architecture

See the [package layout](package-layout.md).

## API contract discipline

- External inputs validated with **Pydantic** at the boundary.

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

## Naming

### Name Descriptions

**i.a.w. https://github.com/kettanaito/naming-cheatsheet**

- Names must be **S-I-D: short, intuitive, descriptive**.
- Function pattern: `prefix? + action + highContext + lowContext`
  - Prefixes (optional): `is | has | should | min | max | prev | next`
  - Actions: `get | set | reset | remove | delete | compose | handle`

Examples

```md
get_user
get_user_messages
handle_click_outside
should_display_message
```

### Naming Conventions

#### Python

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

#### Test Naming Conventions

These have been adapted from, among others:

- https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-best-practices
- https://testing.googleblog.com/2014/10/testing-on-toilet-writing-descriptive.html
- https://osherove.com/blog/2005/4/3/naming-standards-for-unit-tests.html

And setup to adhere to the discovery conventions of the specific test runner (below),

- pytest searches for `test_<something>()` within files `test_*.py` / `*_test.py`. We prefer `test_*.py` in this repo.

**Objective:** Treat the test name as the documentation - a failing test name should tell you both the scenario and the broken behaviour without reading the body.

Each test case name must describe:

```
subject + scenario + expected behaviour
```

Read as `"Given [subject], when [scenario] then [expected behaviour]"`.

##### Cheat Sheet

| Test type                      | File/module naming                                               | Test case naming pattern                                                         |
| ------------------------------ | ---------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| **Package unit tests**         | `tests/unit/.../test_<source_module>.py`                         | `test_<subject>__<scenario>__<expected_behaviour>()`                             |
| **Package integration tests**  | `tests/integration/test_<entrypoint_or_feature>.py`              | `test_<subject>__<scenario>__<expected_behaviour>()`                             |
| **Package contract tests**     | `tests/integration/contracts/test_<contract_subject>.py`         | `test_<subject>__<scenario>__<expected_behaviour>()`                             |

##### Semantics

| Test type            | Subject                                                             | Scenario                                                                      | Expected behaviour                                                                     |
| -------------------- | ------------------------------------------------------------------- | ----------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| Package unit         | Unit of work: function, use case, entity method, domain rule        | Input state, branch, precondition, collaborator behaviour                     | Return value, exception, event, state change, dependency call                                |
| Package integration  | Public API, feature, repository, graph, configured flow         | Real infrastructure or input condition                                        | Return value, persistence effect, filesystem effect, graph output, side effect         |
| Package contract     | Schema, input/output data, error shape, event payload               | Payload, validation case, event type, error condition                         | Accepted/rejected schema, required fields, stable format, matching contract            |

##### Examples

```python
# tests/unit/test_create_document.py
def test_create_document__title_is_blank__raises_validation_error(): ...
```

```python
# tests/integration/test_documents_api.py
def test_create_document__with_sqlite_chroma_and_filesystem__persists_document_and_returns_document(): ...
```

```python
# tests/integration/contracts/test_error_contract.py
def test_error__validation_failure__matches_error_contract(): ...
```

---

## Code Comments

Use comments only for "why", not "what". All comments begin with prefix `why:`
