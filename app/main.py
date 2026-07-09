from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db import Database
from app.services.scheduler import ResearchSyncService


settings = get_settings()
db = Database(settings.db_path)
sync_service = ResearchSyncService(db, settings)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(sync_service.run_forever())
    yield
    task.cancel()


app = FastAPI(
    title="Research Paper Intelligence Hub",
    description="Local research discovery and paper intelligence system with automatic arXiv sync.",
    version="1.0.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse("app/static/index.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/config")
def config() -> dict:
    return {
        "topics": settings.topic_list,
        "max_results_per_topic": settings.max_results_per_topic,
        "sync_interval_minutes": settings.sync_interval_minutes,
        "database_path": str(settings.db_path),
    }


@app.post("/api/sync")
async def sync_now() -> dict:
    result = await sync_service.sync_now()
    return {"inserted": result.inserted, "updated": result.updated, "message": result.message}


@app.get("/api/papers")
def papers(
    q: str = "",
    topic: str = "",
    limit: int = Query(default=50, ge=1, le=100),
) -> list[dict]:
    return db.list_papers(q=q, topic=topic, limit=limit)


@app.get("/api/papers/{paper_id}")
def paper_detail(paper_id: int) -> dict:
    paper = db.get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@app.get("/api/papers/{paper_id}/related")
def related_papers(paper_id: int) -> list[dict]:
    if not db.get_paper(paper_id):
        raise HTTPException(status_code=404, detail="Paper not found")
    return db.related_papers(paper_id)


@app.get("/api/analytics")
def analytics() -> dict:
    return db.analytics()
