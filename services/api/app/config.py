"""Configuration shared by the API and the separate judging worker."""

import json
import os
from dataclasses import dataclass, field


@dataclass
class Settings:
    queue_mode: str = field(default_factory=lambda: os.getenv("QUEUE_MODE", "local"))
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./codearena.db"))
    redis_url: str = field(default_factory=lambda: os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    environment: str = field(default_factory=lambda: os.getenv("ENVIRONMENT", "development"))
    web_origin: str = field(default_factory=lambda: os.getenv("WEB_ORIGIN", "http://localhost:3000").rstrip("/"))
    judge0_url: str = field(default_factory=lambda: os.getenv("JUDGE0_URL", "").rstrip("/"))
    judge0_token: str = field(default_factory=lambda: os.getenv("JUDGE0_AUTH_TOKEN", ""))
    judge0_rapidapi_key: str = field(default_factory=lambda: os.getenv("JUDGE0_RAPIDAPI_KEY", ""))
    judge0_rapidapi_host: str = field(default_factory=lambda: os.getenv("JUDGE0_RAPIDAPI_HOST", ""))
    language_ids: dict = field(
        default_factory=lambda: json.loads((os.getenv("JUDGE0_LANGUAGE_IDS") or '{"python":71,"cpp":54,"java":62}'))
    )
    secure_cookies: bool = field(default_factory=lambda: os.getenv("COOKIE_SECURE", "false").lower() == "true")
    session_hours: int = 24
    catalog_cache_seconds: int = field(default_factory=lambda: int(os.getenv("CATALOG_CACHE_SECONDS", "30")))
    db_pool_size: int = field(default_factory=lambda: int(os.getenv("DB_POOL_SIZE", "5")))
    db_max_overflow: int = field(default_factory=lambda: int(os.getenv("DB_MAX_OVERFLOW", "5")))
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    ai_model: str = field(default_factory=lambda: os.getenv("AI_MODEL", ""))
    ai_user_daily_limit: int = field(default_factory=lambda: int(os.getenv("AI_USER_DAILY_LIMIT", "20")))
    ai_global_daily_limit: int = field(default_factory=lambda: int(os.getenv("AI_GLOBAL_DAILY_LIMIT", "200")))
    testing: bool = False

    def validate(self):
        if not 0 <= self.catalog_cache_seconds <= 300:
            raise RuntimeError("CATALOG_CACHE_SECONDS must be between 0 and 300")
        if not 1 <= self.db_pool_size <= 50 or not 0 <= self.db_max_overflow <= 50:
            raise RuntimeError("Database pool limits must be between 1–50 and 0–50")
        if self.environment == "production":
            if self.queue_mode != "celery":
                raise RuntimeError("Production requires QUEUE_MODE=celery")
            if not self.secure_cookies or not self.web_origin.startswith("https://"):
                raise RuntimeError("Production requires COOKIE_SECURE=true and an HTTPS WEB_ORIGIN")
            if not self.database_url.startswith("postgresql"):
                raise RuntimeError("Production requires PostgreSQL")
            from sqlalchemy.engine import make_url

            password = make_url(self.database_url).password or ""
            if len(password) < 24 or password == "local-development-change-me":
                raise RuntimeError("Production requires a unique database password of at least 24 characters")


settings = Settings()
