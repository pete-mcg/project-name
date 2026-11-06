---
title: Quick start
---

# Quick Start

## Option 1: Run as a Packaged Application

### 1. Configure the environment file

Copy the example environment file:

```shell
cp .env.example .env
```

The only setting controls the message returned by the backend:

```env
PROJECT_NAME_GREETING="Hello, world!"
```

### 2. Start the application

With Docker Desktop running, build and start the application:

```shell
task app:start
```

Open `http://localhost:8080`.

### Other Commands

```shell
# Rebuild the image and restart the application
task app:rebuild

# Stop the application
task app:stop
```

## Option 2: Run Locally for Development

For frontend hot reload, run the backend and frontend in separate terminals.

### 1. Configure the environment file

Copy the example environment file:

```shell
cp .env.example .env
```

The only setting controls the message returned by the backend:

```env
PROJECT_NAME_GREETING="Hello, world!"
```

### 2. Start the backend and frontend

In the backend terminal, start Uvicorn:

```shell
cd backend && uv run uvicorn project_name.main:app --reload --host 127.0.0.1 --port 8000
```

In the frontend terminal, start Vite:

```shell
cd frontend && npm run dev
```

Open `http://localhost:5173`. Vite forwards `/api` requests to `http://127.0.0.1:8000`, so browser requests remain same-origin during development.
