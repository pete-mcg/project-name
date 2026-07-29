---
title: Infrastructure
---

# Infrastructure Layer

## Purpose

The infrastructure layer implements application ports using concrete external systems.

## What Goes Here

- Adapters that implement ports from `application/ports/`.
- Boundary validation and configuration for external systems such as environment settings, databases, filesystems, and network services.

## What Does Not Go Here

- Use-case policy or domain rules.
- FastAPI routers.
- Imports from `api/`.

An adapter should make a concrete external system match a port the application already needs. If no port requires it, question whether the adapter belongs.

## Can Import

- The Python standard library.
- Third-party libraries used to communicate with external systems.
- `domain/` types needed to translate data at the boundary.
- Application ports and application error types intended for adapters.

## Cannot Import

- `api/`.
- Application use cases or services.

## Rule of Thumb

Every component in this layer is an adapter: it makes a concrete external system satisfy a capability requested by the application. If it does not implement or support an application port, question whether it belongs here.
