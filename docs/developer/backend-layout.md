---
title: Backend Layout
---

# Backend Layout

Backend code lives under `backend/src/project_name`.

The backend follows **Clean Architecture** with **Hexagonal Architecture** (ports and adapters).

- Clean Architecture separates domain rules, application use cases, and external details, with dependencies pointing inward.
- Hexagonal Architecture describes how delivery mechanisms and infrastructure connect to the application through ports and adapters.

Both describe the backend's structure:

- `domain/` — entities, value objects, domain services. Pure Python. No I/O, no framework imports.
- `application/` — use cases, ports (interfaces) for infrastructure. Depends on `domain` only.
- `infrastructure/` — adapters for environment configuration and other external systems. Implements `application` ports.
- `presentation/` — entry points and input/output translation for delivery mechanisms such as HTTP APIs or command-line interfaces. The template uses FastAPI routers and Pydantic schemas. Depends on `application`.
- `bootstrap.py` — composition root that creates infrastructure adapters and wires them into application use cases.
- `main.py` — FastAPI setup and ASGI server entry point. Registers routes using the use cases from `bootstrap.py`, configures middleware and lifespan when needed, mounts the built frontend, and exposes `app`.

Dependencies point inward. `domain` knows nothing about anything else. Cross a layer only via an interface defined in the layer being entered.

These concepts map to the backend layers as follows:

| Hexagonal concept | Implementation                                                       |
| ----------------- | -------------------------------------------------------------------- |
| Application core  | `application/` and `domain/`                                         |
| Incoming port     | A public use-case operation in `application/`                        |
| Incoming adapter  | An HTTP router, CLI command, or other handler in `presentation/`     |
| Outgoing port     | A protocol in `application/ports/` describing an external capability |
| Outgoing adapter  | An implementation of that protocol in `infrastructure/`              |

- `bootstrap.py` wires outgoing adapters into use cases.
- Incoming ports can be public use-case methods; they do not require separate protocols.
- Unit tests call use cases directly with fakes for outgoing ports, without delivery frameworks or external systems.

## Presentation

`presentation/` contains the entry points that expose application use cases to the outside world. These may be HTTP APIs, command-line interfaces, or other delivery mechanisms. The template currently uses FastAPI routers and Pydantic schemas at the HTTP boundary.

### Multiple Delivery Mechanisms

When an application has multiple delivery mechanisms, it is worth splitting `presentation/` into subfolders by mechanism:

```text
presentation/
├── http/       # HTTP routes, request/response schemas, error mapping
├── cli/        # Commands, argument parsing, terminal output
├── web/        # Server-rendered pages, forms, HTML templates
├── gui/        # Desktop windows and event handlers
├── tui/        # Interactive terminal screens
└── grpc/       # gRPC service handlers and message translation
```

Only create the folders an application actually needs. The template keeps its HTTP endpoints directly in `presentation/` while HTTP is its only delivery mechanism.

### Purpose

The presentation layer translates external input into use-case calls and application results into suitable output, without owning application policy.

### What Goes Here

- Entry points such as FastAPI routers or command-line handlers.
- Input and output schemas, such as Pydantic request and response models.
- Translation between external contracts and application inputs or results.

### What Does Not Go Here

- Environment reads or other infrastructure access.
- Business rules.
- Direct construction of infrastructure adapters inside presentation handlers.

Presentation handlers should be thin: accept validated input, call a use case, and translate the result into suitable output. Dependencies are composed in `bootstrap.py`. The FastAPI setup in `main.py` registers routers using those use cases.

### Can Import

- The Python standard library.
- FastAPI, Pydantic, and other libraries needed by the delivery mechanism.
- `application/` use cases, ports, and errors.
- `domain/` types needed to translate application results into external contracts.

### Cannot Import

- `infrastructure/`; adapters are supplied by the composition root.
- `presentation/` modules through tangled or circular import chains.

### Rule of Thumb

A presentation handler is a thin shell: validate input, call a use case, and translate known results or errors into output. If a handler owns application policy, move that policy into a use case.

## Application

`application/` contains use cases (`application/use_cases/`) and the ports (`application/ports/`) they depend on.

### Purpose

The application layer describes what the application does independently of delivery and infrastructure details.

Use cases depend on ports rather than concrete external systems. Unit tests can therefore supply deterministic fakes, while the composition root supplies the real infrastructure adapters.

### What Goes Here

- One use-case class per application action.
- Protocols for infrastructure capabilities required by those use cases.
- Application services only when multiple use cases genuinely share policy.

### What Does Not Go Here

- Presentation handlers or delivery-specific schemas.
- Environment, database, filesystem, or network access.
- Imports from `infrastructure/` or `presentation/`.

Use cases ask for external capabilities through ports. Implementations belong in `infrastructure/`.

### Can Import

- The Python standard library.
- `domain/`.
- Other modules in `application/`.

### Cannot Import

- `infrastructure/` or `presentation/`.
- Third-party libraries that perform I/O or expose delivery frameworks.

### Rule of Thumb

A use case asks for external capabilities through ports and does not know which adapters implement them. Code that connects to an external system belongs in `infrastructure/`.

## Domain

`domain/` contains business entities, value objects, and invariants. It may remain empty until the application has legitimate domain behaviour.

### Purpose

The domain layer holds business entities, value objects, and invariants that remain true regardless of delivery or infrastructure.

A project without legitimate domain behaviour should leave this layer empty apart from the package marker. Architectural layers do not need invented behaviour merely to contain code.

When real domain rules emerge, keep this layer pure Python. It must not import `application/`, `infrastructure/`, `presentation/`, or third-party frameworks.

### Can Import

- The Python standard library.
- Other modules in `domain/`.

### Cannot Import

- `application/`, `infrastructure/`, or `presentation/`.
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
- Presentation handlers.
- Imports from `presentation/`.

An adapter should make a concrete external system match a port the application already needs. If no port requires it, question whether the adapter belongs.

### Can Import

- The Python standard library.
- Third-party libraries used to communicate with external systems.
- `domain/` types needed to translate data at the boundary.
- `application/` ports and application error types intended for adapters.

### Cannot Import

- `presentation/`.

### Rule of Thumb

Every component in this layer is an adapter: it makes a concrete external system satisfy a capability requested by the application. If it does not implement or support an application port, question whether it belongs here.

`bootstrap.py` is the composition root that creates infrastructure adapters and wires them into application use cases. `main.py` owns FastAPI setup: route registration, middleware and lifespan configuration when needed, frontend mounting, and exposing `app` for the ASGI server. The Import Linter contract in `backend/pyproject.toml` enforces the layer boundaries and prevents the layers from importing either module.
