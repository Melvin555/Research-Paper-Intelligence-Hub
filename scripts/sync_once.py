from __future__ import annotations

import asyncio
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_settings
from app.db import Database
from app.services.scheduler import ResearchSyncService


async def main() -> None:
    settings = get_settings()
    db = Database(settings.db_path)
    service = ResearchSyncService(db, settings)
    result = await service.sync_now()
    print(result.message)


if __name__ == "__main__":
    asyncio.run(main())
