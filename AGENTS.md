This repository is a reusable full-stack web application template (Python/FastAPI backend, TypeScript/React frontend). It includes a simple greeting app as a reference example, with scaffolding and tooling ready for new projects.

# Rules

1. Adhere to [contributing.md](docs/developer/contributing.md)
2. Always British English.
3. Design for future projects, not just the greeting example. Consider what people will build with the stack in [contributing.md](docs/developer/contributing.md). Do not restrict configuration or tooling only because the greeting example does not need it.
4. Keep static analysis strict, but purposeful. This is an agent-first development environment, where developer inconvenience is no longer the primary limiting factor. This template deliberately uses stricter linting, type, architectural and validation rules. This is because unlike human developers, AI agents do not get fatigued or frustrated by strict checks. However, excessive or poorly designed rules still cause harm: they can make agents waste tokens, add unnecessary abstractions, suppress warnings, or do unrelated refactoring just to pass a check. Keep this in mind when you add or change rules: the objective isn't just to maximise the number of rules, it is to catch real bugs and keep code clean and consistent.
