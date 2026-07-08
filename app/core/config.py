import os
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _resolve_env_files() -> tuple[str, ...]:
    """Load environment-specific config: .env.{APP_ENV} then .env."""
    app_env = os.getenv("APP_ENV", "development")
    files: list[str] = []
    env_specific = Path(f".env.{app_env}")
    if env_specific.exists():
        files.append(str(env_specific))
    if Path(".env").exists():
        files.append(".env")
    return tuple(files) if files else (".env",)


class Settings(BaseSettings):
    APP_ENV: str = "development"
    APP_NAME: str
    APP_VERSION: str
    DEBUG: bool

    HOST: str
    PORT: int

    DATABASE_URL: str

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Accept postgres:// and postgresql:// URLs from PaaS providers (Render, Heroku, etc.)."""
        if not isinstance(value, str):
            return value
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://") and "+psycopg" not in value:
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    LOG_DIR: str = "logs"
    LOG_LEVEL: str = "INFO"
    LOG_MAX_BYTES: int = 10_485_760
    LOG_BACKUP_COUNT: int = 5

    CORS_ORIGINS: list[str] = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["*"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]

    TRUSTED_HOSTS: list[str] = ["*"]

    MAX_REQUEST_BODY_SIZE: int = 25_165_824

    RATE_LIMIT_ENABLED: bool = False
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    IDEMPOTENCY_TTL_SECONDS: int = 86_400

    # Database connection pool
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 40
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800
    DB_POOL_PRE_PING: bool = True
    DB_ECHO: bool = False

    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # Query performance
    QUERY_CHUNK_SIZE: int = 500
    SLOW_QUERY_THRESHOLD_MS: float = 250.0

    # Caching
    CACHE_ENABLED: bool = True
    CACHE_BACKEND: str = "memory"
    REDIS_URL: str = "redis://redis:6379/0"
    DASHBOARD_CACHE_TTL_SECONDS: int = 300
    CHART_OF_ACCOUNTS_CACHE_TTL_SECONDS: int = 600

    # Background jobs
    BACKGROUND_JOBS_ENABLED: bool = True

    # Metrics
    METRICS_ENABLED: bool = True

    # Deployment
    WEB_CONCURRENCY: int | None = None
    SKIP_DB_WAIT: bool = False
    SKIP_MIGRATIONS: bool = False

    # Inbound API authentication (required in production)
    API_KEY: str | None = None
    COMPANY_ID: str | None = None
    AUTO_SEED_COA: bool = True

    model_config = SettingsConfigDict(
        env_file=_resolve_env_files(),
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


settings = Settings()
