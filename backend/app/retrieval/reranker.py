import voyageai

from app.config import settings
from app.retrieval.vectorstore import CandidateChunk

_client: voyageai.Client | None = None


def _get_client() -> voyageai.Client:
    global _client
    if _client is None:
        _client = voyageai.Client(api_key=settings.voyage_api_key, timeout=20.0, max_retries=2)
    return _client


def rerank(query: str, candidates: list[CandidateChunk], top_k: int = 5) -> list[CandidateChunk]:
    """Cross-encoder rerank of the vector-search candidates. Meaningfully
    improves precision over raw embedding-similarity ordering alone."""
    if not candidates:
        return []

    client = _get_client()
    result = client.rerank(
        query=query,
        documents=[c.text for c in candidates],
        model=settings.rerank_model,
        top_k=top_k,
    )
    return [candidates[r.index] for r in result.results]
