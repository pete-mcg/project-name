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
