"""Application configuration via environment variables (12-factor)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Camelot - DJ Transition Intelligence Engine"
    api_v1_prefix: str = "/api/v1"

    # Local-first data directory. When empty, defaults to ~/.camelot. All library
    # metadata lives here; audio files are never copied or uploaded.
    data_dir: str = ""

    # SQLAlchemy URL. When empty, defaults to a SQLite db inside ``data_dir`` so
    # the app is local-first with zero infra. Docker overrides this to Postgres.
    database_url: str = ""

    # Comma-separated list of allowed CORS origins for the frontend.
    cors_origins: str = (
        "http://localhost:3000,"
        "tauri://localhost,"
        "http://tauri.localhost"
    )

    # Hide tracks whose audio file is confirmed missing on this machine. Right for
    # the desktop app; turn off (CHECK_FILE_AVAILABILITY=false) when the backend
    # runs on a different machine from the music, e.g. the Docker/web demo.
    check_file_availability: bool = True

    # Shared online version. Every visitor gets a private workspace (a random id
    # their browser keeps), and anything that would read this server's own disk
    # is switched off. See docs/online.md.
    hosted: bool = False
    workspace_retention_days: int = 30  # hosted libraries are deleted after this
    max_upload_mb: int = 60
    max_libraries_per_workspace: int = 6

    # Default recommendation tuning (overridable per-request).
    weight_bpm: float = 0.30
    weight_harmonic: float = 0.35
    weight_energy: float = 0.20
    weight_genre: float = 0.15

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_data_dir(self) -> Path:
        return Path(self.data_dir).expanduser() if self.data_dir else Path.home() / ".camelot"

    @property
    def effective_database_url(self) -> str:
        if self.database_url:
            # Hosts such as Railway hand out postgres:// or postgresql:// URLs;
            # name the driver we install (psycopg 3) explicitly.
            for prefix in ("postgres://", "postgresql://"):
                if self.database_url.startswith(prefix):
                    return "postgresql+psycopg://" + self.database_url[len(prefix):]
            return self.database_url
        return f"sqlite+pysqlite:///{self.resolved_data_dir / 'camelot.db'}"

    def ensure_data_dir(self) -> None:
        """Create the local data directory if we're using the SQLite default."""
        if not self.database_url:
            self.resolved_data_dir.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
