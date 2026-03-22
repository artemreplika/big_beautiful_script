"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import OUTPUT_DIR, PROJECT_ROOT
from backend.database import init_db, recover_stale_jobs


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown events."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    await init_db()
    await recover_stale_jobs()
    yield


app = FastAPI(title="Big Beautiful Script", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
from backend.routers import avatars, jobs, files, sse  # noqa: E402

app.include_router(avatars.router, prefix="/api")
app.include_router(jobs.router, prefix="/api")
app.include_router(files.router, prefix="/api")
app.include_router(sse.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}


# Serve frontend build in production
_dist = PROJECT_ROOT / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="frontend")
