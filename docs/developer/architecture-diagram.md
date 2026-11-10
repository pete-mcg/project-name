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

The backend's `presentation/` layer currently exposes an HTTP API; other applications may use different delivery mechanisms. The backend keeps application policy independent from FastAPI and its environment adapter. The frontend keeps application setup, page composition, and the shared API client separated by Feature-Sliced Design import rules.

The example deliberately has no domain model, persistence, background service, or external runtime. Add those only when the adopted project's behaviour requires them.
