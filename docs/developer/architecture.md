# Architecture

local-rag has three runtime surfaces:

- A FastAPI backend that owns API routes, use cases, persistence, retrieval, and local model adapters.
- A React frontend that owns browser workflows for chat, settings, indexing, history, and error states.
- A Docker Compose stack that wires the frontend, backend, local data paths, and Ollama runtime.

The backend keeps the domain and application layers independent from FastAPI and infrastructure implementations. The frontend keeps route composition, widgets, features, entities, and shared utilities separated by Feature-Sliced Design import rules.

```mermaid
flowchart LR
  Browser[Browser UI] --> Frontend[Vite frontend]
  Frontend --> Backend[FastAPI backend]
  Backend --> SQLite[(SQLite)]
  Backend --> Chroma[(Chroma vector store)]
  Backend --> Ollama[Ollama]
  Backend --> Files[Mounted document folders]
```
