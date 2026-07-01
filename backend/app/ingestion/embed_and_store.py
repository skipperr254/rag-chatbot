import time

from app.ingestion.chunker import Chunk
from app.retrieval.embedder import embed_documents
from app.retrieval.vectorstore import upsert_chunks

MAX_ATTEMPTS = 4


def _embed_with_retry(texts: list[str]) -> list[list[float]]:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return embed_documents(texts)
        except Exception as exc:  # transient network/rate-limit hiccups
            if attempt == MAX_ATTEMPTS:
                raise
            wait = 2**attempt
            print(f"  embed batch failed ({exc.__class__.__name__}), retrying in {wait}s...")
            time.sleep(wait)


def embed_and_store(chunks: list[Chunk], batch_size: int = 64) -> None:
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        embeddings = _embed_with_retry([c.text for c in batch])
        upsert_chunks(batch, embeddings)
        print(f"  embedded + stored {min(i + batch_size, len(chunks))}/{len(chunks)} chunks")
