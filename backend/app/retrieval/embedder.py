import voyageai

from app.config import settings

_client: voyageai.Client | None = None


def _get_client() -> voyageai.Client:
    global _client
    if _client is None:
        # explicit timeout/retries -- the SDK defaults to no timeout, which
        # can hang a chat turn indefinitely if Voyage's API stalls
        _client = voyageai.Client(api_key=settings.voyage_api_key, timeout=20.0, max_retries=2)
    return _client


def embed_documents(texts: list[str], batch_size: int = 64) -> list[list[float]]:
    """Embed chunk texts at ingestion time. Voyage's asymmetric embeddings
    want input_type="document" here vs "query" for the user's question."""
    client = _get_client()
    embeddings: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        result = client.embed(batch, model=settings.embed_model, input_type="document")
        embeddings.extend(result.embeddings)
    return embeddings


def embed_query(text: str) -> list[float]:
    client = _get_client()
    result = client.embed([text], model=settings.embed_model, input_type="query")
    return result.embeddings[0]
