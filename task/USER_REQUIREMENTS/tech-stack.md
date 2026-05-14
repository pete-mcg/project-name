# Tech Stack

The following tech stack and architecture must be adhered to.

This will be a clean repository, adhering to coding best practices.

## Development Approach
Test-Driven Development

## Backend
Architecture: Clean Architecture (core layers `api/`, `application/`, `domain/`, `infrastructure/`)
Framework: Python + FastAPI + Uvicorn
RAG Orchestration: LangGraph
Local LLM Runtime: Ollama
Chat model: phi3:mini
Embeddings: all-minilm:22m
Vector Store: ChromaDB
App Database: SQLite
Package Manager: uv
Formatter: Ruff
Linter: Ruff
Schema Validation: Pydantic

## Frontend
Architecture: Feature-Sliced Design (FSD)
Framework: React 19
Language: TypeScript 5 (strict mode)
Styling: Tailwind CSS 4 + shadcn/ui + lucide-react
Build Tool: Vite 7
Tests: Vitest (unit/integration) + Playwright (E2E)
Package Manager: npm
Formatter: Oxfmt
Linter: Oxlint
Schema Validation: Zod

## Containerisation
Docker