from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="RIH_", extra="ignore")

    topics: str = Field(
        default="retrieval augmented generation,agentic AI,LLM evaluation,multimodal learning"
    )
    max_results_per_topic: int = Field(default=25, ge=1, le=100)
    sync_interval_minutes: int = Field(default=360, ge=15)
    database_path: str = "data/research_hub.db"
    arxiv_delay_seconds: int = Field(default=3, ge=0, le=30)

    @property
    def topic_list(self) -> list[str]:
        return [topic.strip() for topic in self.topics.split(",") if topic.strip()]

    @property
    def db_path(self) -> Path:
        return Path(self.database_path)


@lru_cache
def get_settings() -> Settings:
    return Settings()
