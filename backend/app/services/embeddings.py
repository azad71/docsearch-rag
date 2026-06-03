from langchain_ollama import OllamaEmbeddings
from app.config.settings import settings

_embedding_model: OllamaEmbeddings | None = None


def get_embedding_model() -> OllamaEmbeddings:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = OllamaEmbeddings(
            model=settings.OLLAMA_EMBED_MODEL,
            base_url=settings.OLLAMA_BASE_URL
        )

    return _embedding_model
