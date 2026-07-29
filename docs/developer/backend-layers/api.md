---
title: API
---

# API Layer

## Purpose

The API layer translates HTTP requests and responses without owning application policy.

## What Goes Here

- FastAPI routers.
- Pydantic request and response schemas.
- Translation between application results and public HTTP contracts.

## What Does Not Go Here

- Environment reads or other infrastructure access.
- Business rules.
- Direct construction of infrastructure adapters inside routers.

Routes should be thin: accept validated input, call a use case, and return a validated response. Dependencies are composed in `main.py`, where routers and other delivery mechanisms are registered.

## Can Import

- The Python standard library.
- FastAPI, Pydantic, and other HTTP-boundary libraries.
- Application use cases, ports, and errors.
- `domain/` types needed to translate application results into HTTP contracts.

## Cannot Import

- `infrastructure/`; adapters are supplied by the composition root.
- API modules through tangled or circular import chains.

## Rule of Thumb

A route is a thin shell: validate input, call a use case, translate known results or errors, and return a validated response. If a route owns application policy, move that policy into a use case.
