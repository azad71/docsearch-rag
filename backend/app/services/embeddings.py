from langchain_ollama import OllamaEmbeddings

from app.config.settings import settings

_embedding_model: OllamaEmbeddings | None = None


def get_embedding_model() -> OllamaEmbeddings:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = OllamaEmbeddings(
            model=settings.OLLAMA_EMBED_MODEL, base_url=settings.OLLAMA_BASE_URL
        )

    return _embedding_model


# One Ollama request per batch: a single request with every chunk of a large
# book (~1,200 chunks) made the Ollama runner drop the connection.
EMBED_BATCH_SIZE = 64


def embed_texts(
    texts: list[str], batch_size: int = EMBED_BATCH_SIZE
) -> list[list[float]]:
    model = get_embedding_model()
    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        vectors.extend(model.embed_documents(texts[start : start + batch_size]))
    return vectors
