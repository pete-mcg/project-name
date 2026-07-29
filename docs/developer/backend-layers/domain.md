---
title: Domain
---

# Domain Layer

## Purpose

The domain layer holds business entities, value objects, and invariants that remain true regardless of delivery or infrastructure.

A project without legitimate domain behaviour should leave this layer empty apart from the package marker. Architectural layers do not need invented behaviour merely to contain code.

When real domain rules emerge, keep this layer pure Python. It must not import `application/`, `infrastructure/`, `api/`, or third-party frameworks.

## Can Import

- The Python standard library.
- Other modules in `domain/`.

## Cannot Import

- `application/`, `infrastructure/`, or `api/`.
- Third-party libraries.

## Rule of Thumb

The domain layer must continue to work when copied into a project without the other layers. If it needs a framework or an external system, it does not belong here.
