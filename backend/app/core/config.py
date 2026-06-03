"""Application configuration via environment variables (12-factor)."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "DJ Transition Intelligence Engine"
    api_v1_prefix: str = "/api/v1"

    # SQLAlchemy URL. Defaults to local sqlite so the app/tests run with zero infra.
    # In Docker this is overridden to a postgresql+psycopg URL.
    database_url: str = "sqlite+pysqlite:///./dev.db"

    # Comma-separated list of allowed CORS origins for the frontend.
    cors_origins: str = "http://localhost:3000"

    # Default recommendation tuning (overridable per-request).
    weight_bpm: float = 0.30
    weight_harmonic: float = 0.35
    weight_energy: float = 0.20
    weight_genre: float = 0.15

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
