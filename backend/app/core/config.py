from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central, typed application configuration.

    Every value here is read from the environment (or a local .env file).
    Nothing here should ever be a hardcoded secret — local defaults exist
    only for the `local` environment so a fresh clone can run immediately.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "local"  # local | staging | production

    database_url: str = "postgresql+psycopg://sentinel:changeme_local_only@localhost:5432/sentinel"

    session_cookie_name: str = "sentinel_session"
    session_ttl_days: int = 7

    # Origins allowed to call the API directly with credentials.
    # In production the Next.js rewrite proxy makes this same-origin and this
    # list is mostly a safety net for local development against the API port.
    cors_allowed_origins: list[str] = ["http://localhost:3000"]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    """Settings are read once and cached — env vars don't change mid-process."""
    return Settings()
