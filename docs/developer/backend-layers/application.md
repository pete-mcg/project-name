---
title: Application
---

# Application Layer

## Purpose

The application layer describes what the application does independently of delivery and infrastructure details.

Use cases depend on ports rather than concrete external systems. Unit tests can therefore supply deterministic fakes, while the composition root supplies the real infrastructure adapters.

## What Goes Here

- One use-case class per application action.
- Protocols for infrastructure capabilities required by those use cases.
- Application services only when multiple use cases genuinely share policy.

## What Does Not Go Here

- FastAPI routers or Pydantic HTTP schemas.
- Environment, database, filesystem, or network access.
- Imports from `infrastructure/` or `api/`.

Use cases ask for external capabilities through ports. Implementations belong in
`infrastructure/`.

## Can Import

- The Python standard library.
- `domain/`.
- Other modules in `application/`.

## Cannot Import

- `infrastructure/` or `api/`.
- Third-party libraries that perform I/O or expose delivery frameworks.

## Rule of Thumb

A use case asks for external capabilities through ports and does not know which adapters implement them. Code that connects to an external system belongs in `infrastructure/`.
