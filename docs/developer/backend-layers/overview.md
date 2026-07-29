---
title: Overview
---

# Overview

Backend code lives under `backend/src/project_name`.

## API

`api/` contains FastAPI routers and the Pydantic schemas used at the HTTP boundary.

See [API layer](api.md).

## Application

`application/` contains use cases and the ports they depend on.

See [Application layer](application.md).

## Domain

`domain/` contains business entities, value objects, and invariants. It may remain empty until the application has legitimate domain behaviour.

See [Domain layer](domain.md).

## Infrastructure

`infrastructure/` implements application ports using concrete external systems and configuration.

See [Infrastructure layer](infrastructure.md).

`main.py` is the composition root that wires the layers together. The Import Linter contract in `backend/pyproject.toml` enforces the layer boundaries.
