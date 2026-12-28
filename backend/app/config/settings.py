from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    LLM_BASE_URL: str = "http://localhost:11434/v1"
    LLM_MODEL: str = "qwen3.5:4b"
    LLM_API_KEY: str = "ollama"
    EMBED_MODEL: str = "nomic-embed-text"

    # Ollama's native API (no /v1), used by embeddings and the health check
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "docsearch"

    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 5
    LLM_TEMPERATURE: float = 0.2
    # "none" turns off thinking, which otherwise uses up output tokens
    LLM_REASONING_EFFORT: Literal["none", "low", "medium", "high"] = "none"

    # Storage (relative paths are resolved against backend/, not the cwd)
    UPLOAD_DIR: str = "./uploads"
    DB_PATH: str = "./data/docsearch.db"
    MAX_UPLOAD_SIZE_BYTES: int = 52428800
    ALLOWED_EXTENSIONS: set[str] = {".pdf", ".txt"}

    CACHE_ENABLED: bool = True
    CACHE_SIMILARITY_THRESHOLD: float = 0.93
    CACHE_SCOPE: Literal["document", "global"] = "document"
    CACHE_TTL_HOURS: int = 24
    CACHE_COLLECTION: str = "query_cache"

    CHAT_CONTEXT_MESSAGES: int = 10
    CHAT_CONTEXT_MAX_TOKENS: int = 4096
    MAX_CONVERSATIONS: int = 500
    MAX_MESSAGES_PER_CONVERSATION: int = 200
    CHAT_RETENTION_DAYS: int = 90

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    @field_validator("UPLOAD_DIR", "DB_PATH")
    @classmethod
    def _resolve_against_backend(cls, value: str) -> str:
        path = Path(value)
        return str(path if path.is_absolute() else (BACKEND_DIR / path).resolve())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
