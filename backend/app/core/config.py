from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
INSECURE_JWT_SECRET = "change-me-in-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Harbor Desk API"
    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    cors_origins: list[str] = ["*"]

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5436/customer_support"

    jwt_secret: str = INSECURE_JWT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60 * 12, gt=0)
    allow_registration: bool = True

    llm_provider: Literal["openai", "demo"] = "demo"
    embedding_provider: Literal["openai", "demo"] = "demo"
    openai_api_key: str | None = None
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    # passages.embedding is vector(384). Changing this needs a migration.
    embedding_dimensions: int = Field(default=384, ge=8, le=2000)
    llm_timeout_seconds: float = Field(default=45.0, gt=0)

    chunk_size: int = Field(default=700, gt=0)
    chunk_overlap: int = Field(default=80, ge=0)
    retrieval_top_k: int = Field(default=4, ge=1, le=8)
    min_similarity: float = Field(default=0.2, ge=0.0, le=1.0)
    help_rate_limit: int = Field(default=30, ge=1, le=300)

    @field_validator("database_url")
    @classmethod
    def _use_psycopg3_driver(cls, value: str) -> str:
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value

    @model_validator(mode="after")
    def _validate(self) -> Settings:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
        if self.environment == "production" and self.jwt_secret == INSECURE_JWT_SECRET:
            raise ValueError("JWT_SECRET must be set in production")
        if self.embedding_dimensions != 384:
            raise ValueError("EMBEDDING_DIMENSIONS must stay 384 unless you add a migration")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
