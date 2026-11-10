---
title: Architecture Diagram
---

# Architecture Diagram

```mermaid
flowchart
  Browser[Browser] --> App[Project Name container]
  App --> Static[Built React frontend]
  App --> Presentation[Presentation: FastAPI /api/greeting]
  Presentation --> UseCase[GetGreeting use case]
  UseCase --> Port[GreetingProvider port]
  Port --> Environment[Environment adapter]
```

Project Name has three runtime surfaces:

- A FastAPI backend exposes a typed greeting endpoint.
- A React frontend calls that endpoint and renders loading, success, and error states.
- A Docker Compose service builds one production image and serves the API and built frontend from the same origin.

The backend follows Clean Architecture with Hexagonal Architecture (ports and adapters). The diagram shows runtime calls: the FastAPI router is an incoming adapter, `GetGreeting.execute()` is the incoming port, `GreetingProvider` is the outgoing port, and the environment provider is the outgoing adapter. Source dependencies point inward: the application owns the outgoing port and does not import the environment adapter.

The backend's `presentation/` layer currently exposes an HTTP API; other applications may use different delivery mechanisms. The frontend keeps application setup, page composition, and the shared API client separated by Feature-Sliced Design import rules.

The example deliberately has no domain model, persistence, background service, or external runtime. Add those only when the adopted project's behaviour requires them.
