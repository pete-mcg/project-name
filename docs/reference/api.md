# API contract

The OpenAPI contract is generated from `local_rag.main:create_app().openapi()` during `task docs:generate`.

Generated JSON:

[Download `openapi.json`](openapi.json)

The generated file is intentionally ignored by Git. Rebuild it locally or in CI with:

```bash
task docs:generate
```
