from __future__ import annotations

import asyncio
from dataclasses import dataclass

from app.config import Settings
from app.db import Database
from app.services.arxiv_client import ArxivClient


@dataclass
class SyncResult:
    inserted: int
    updated: int
    message: str


class ResearchSyncService:
    def __init__(self, db: Database, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.client = ArxivClient(delay_seconds=settings.arxiv_delay_seconds)
        self._lock = asyncio.Lock()

    async def sync_now(self) -> SyncResult:
        if self._lock.locked():
            return SyncResult(0, 0, "Sync already running")

        async with self._lock:
            run_id = self.db.create_sync_run()
            inserted = 0
            updated = 0
            try:
                for topic in self.settings.topic_list:
                    papers = await asyncio.to_thread(
                        self.client.fetch_latest, topic, self.settings.max_results_per_topic
                    )
                    for paper in papers:
                        outcome = self.db.upsert_paper(paper)
                        if outcome == "inserted":
                            inserted += 1
                        else:
                            updated += 1
                message = f"Synced {inserted + updated} papers across {len(self.settings.topic_list)} topics"
                self.db.finish_sync_run(run_id, "success", message, inserted, updated)
                return SyncResult(inserted, updated, message)
            except Exception as exc:
                message = f"{type(exc).__name__}: {exc}"
                self.db.finish_sync_run(run_id, "error", message, inserted, updated)
                raise

    async def run_forever(self) -> None:
        await self._safe_sync()
        while True:
            await asyncio.sleep(self.settings.sync_interval_minutes * 60)
            await self._safe_sync()

    async def _safe_sync(self) -> None:
        try:
            await self.sync_now()
        except Exception:
            # The sync run is already recorded in SQLite. Keep the app alive.
            return
