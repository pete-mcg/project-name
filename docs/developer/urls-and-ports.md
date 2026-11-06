---
title: App URLs and Ports
---

# Application URLs and Ports

The packaged application and source development servers use different ports:

| Context              | Address                 | Purpose                                    |
| -------------------- | ----------------------- | ------------------------------------------ |
| Packaged application | `http://localhost:8080` | Browser URL after running `task app:start` |
| Frontend development | `http://localhost:5173` | Vite development server                    |
| Backend development  | `http://127.0.0.1:8000` | FastAPI API used by the Vite proxy         |
| Backend container    | `0.0.0.0:8000`          | Uvicorn listening address inside Docker    |

- Use `localhost` for browser-facing URLs.
- Bind host services and automated tests to `127.0.0.1` so they remain local to the computer and use IPv4 consistently.
- `0.0.0.0` is only a listening address inside the container; do not use it as a browser URL.
