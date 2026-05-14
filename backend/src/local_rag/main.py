from fastapi import FastAPI

from local_rag.api.health import router as health_router

app = FastAPI(title="local-rag")
app.include_router(health_router)
