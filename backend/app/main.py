"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .api import campaigns as campaigns_api
from .api import tasks as tasks_api
from .api import files as files_api
from .api import accounts as accounts_api


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="OneKey Dianshang",
    description="E-commerce material automation platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(campaigns_api.router)
app.include_router(tasks_api.router)
app.include_router(files_api.router)
app.include_router(accounts_api.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "worker_concurrency": settings.worker_concurrency}
