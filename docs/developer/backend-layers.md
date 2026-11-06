---
title: Backend Layers
---

# Backend Layers

Backend code lives under `backend/src/project_name`.

## API

`api/` contains FastAPI routers and the Pydantic schemas used at the HTTP boundary.

### Purpose

The API layer translates HTTP requests and responses without owning application policy.

### What Goes Here

- FastAPI routers.
- Pydantic request and response schemas.
- Translation between application results and public HTTP contracts.

### What Does Not Go Here

- Environment reads or other infrastructure access.
- Business rules.
- Direct construction of infrastructure adapters inside routers.

Routes should be thin: accept validated input, call a use case, and return a validated response. Dependencies are composed in `main.py`, where routers and other delivery mechanisms are registered.

### Can Import

- The Python standard library.
- FastAPI, Pydantic, and other HTTP-boundary libraries.
- Application use cases, ports, and errors.
- `domain/` types needed to translate application results into HTTP contracts.

### Cannot Import

- `infrastructure/`; adapters are supplied by the composition root.
- API modules through tangled or circular import chains.

### Rule of Thumb

A route is a thin shell: validate input, call a use case, translate known results or errors, and return a validated response. If a route owns application policy, move that policy into a use case.

## Application

`application/` contains use cases and the ports they depend on.

### Purpose

The application layer describes what the application does independently of delivery and infrastructure details.

Use cases depend on ports rather than concrete external systems. Unit tests can therefore supply deterministic fakes, while the composition root supplies the real infrastructure adapters.

### What Goes Here

- One use-case class per application action.
- Protocols for infrastructure capabilities required by those use cases.
- Application services only when multiple use cases genuinely share policy.

### What Does Not Go Here

- FastAPI routers or Pydantic HTTP schemas.
- Environment, database, filesystem, or network access.
- Imports from `infrastructure/` or `api/`.

Use cases ask for external capabilities through ports. Implementations belong in
`infrastructure/`.

### Can Import

- The Python standard library.
- `domain/`.
- Other modules in `application/`.

### Cannot Import

- `infrastructure/` or `api/`.
- Third-party libraries that perform I/O or expose delivery frameworks.

### Rule of Thumb

A use case asks for external capabilities through ports and does not know which adapters implement them. Code that connects to an external system belongs in `infrastructure/`.

## Domain

`domain/` contains business entities, value objects, and invariants. It may remain empty until the application has legitimate domain behaviour.

### Purpose

The domain layer holds business entities, value objects, and invariants that remain true regardless of delivery or infrastructure.

A project without legitimate domain behaviour should leave this layer empty apart from the package marker. Architectural layers do not need invented behaviour merely to contain code.

When real domain rules emerge, keep this layer pure Python. It must not import `application/`, `infrastructure/`, `api/`, or third-party frameworks.

### Can Import

- The Python standard library.
- Other modules in `domain/`.

### Cannot Import

- `application/`, `infrastructure/`, or `api/`.
- Third-party libraries.

### Rule of Thumb

The domain layer must continue to work when copied into a project without the other layers. If it needs a framework or an external system, it does not belong here.

## Infrastructure

`infrastructure/` implements application ports using concrete external systems and configuration.

### Purpose

The infrastructure layer implements application ports using concrete external systems.

### What Goes Here

- Adapters that implement ports from `application/ports/`.
- Boundary validation and configuration for external systems such as environment settings, databases, filesystems, and network services.

### What Does Not Go Here

- Use-case policy or domain rules.
- FastAPI routers.
- Imports from `api/`.

An adapter should make a concrete external system match a port the application already needs. If no port requires it, question whether the adapter belongs.

### Can Import

- The Python standard library.
- Third-party libraries used to communicate with external systems.
- `domain/` types needed to translate data at the boundary.
- Application ports and application error types intended for adapters.

### Cannot Import

- `api/`.
- Application use cases or services.

### Rule of Thumb

Every component in this layer is an adapter: it makes a concrete external system satisfy a capability requested by the application. If it does not implement or support an application port, question whether it belongs here.

`main.py` is the composition root that wires the layers together. The Import Linter contract in `backend/pyproject.toml` enforces the layer boundaries.
