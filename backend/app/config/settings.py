from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3.5:9b"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"

    # Qdrant
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "docsearch"

    # Chunking
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 5

    # Storage
    UPLOAD_DIR: str = "./uploads"
    DB_PATH: str = "./data/docsearch.db"
    MAX_UPLOAD_SIZE_BYTES: int = 52428800
    ALLOWED_EXTENSIONS: set[str] = {".pdf", ".txt"}

    # Semantic cache
    CACHE_ENABLED: bool = True
    CACHE_SIMILARITY_THRESHOLD: float = 0.93
    CACHE_SCOPE: str = "documents"
    CACHE_TTL_HOURS: int = 24
    CACHE_COLLECTION: str = "query_cache"

    # Conversation memory
    CHAT_CONTEXT_MESSAGES: int = 10
    CHAT_CONTEXT_MAX_TOKENS: int = 4096
    MAX_CONVERSATIONS: int = 500
    MAX_MESSAGES_PER_CONVERSATION: int = 200
    CHAT_RETENTION_DAYS: int = 90

    # Celery + Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
