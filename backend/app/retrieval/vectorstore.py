from dataclasses import dataclass
from typing import Optional

import chromadb

from app.config import settings
from app.ingestion.chunker import Chunk

COLLECTION_NAME = "docs"

_client: chromadb.ClientAPI | None = None


@dataclass
class CandidateChunk:
    chunk_id: str
    text: str
    doc_title: str
    section_path: str
    source_file: str
    source_url: Optional[str]
    distance: float


def _get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=settings.chroma_db_path)
    return _client


def get_collection():
    client = _get_client()
    return client.get_or_create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})


def upsert_chunks(chunks: list[Chunk], embeddings: list[list[float]]) -> None:
    collection = get_collection()
    collection.upsert(
        ids=[c.chunk_id for c in chunks],
        embeddings=embeddings,
        documents=[c.text for c in chunks],
        metadatas=[
            {
                "doc_title": c.doc_title,
                "section_path": c.section_path,
                "source_file": c.source_file,
                "source_url": c.source_url or "",
                "chunk_index": c.chunk_index,
            }
            for c in chunks
        ],
    )


def query(embedding: list[float], n_results: int = 20) -> list[CandidateChunk]:
    collection = get_collection()
    result = collection.query(query_embeddings=[embedding], n_results=n_results)

    candidates: list[CandidateChunk] = []
    for chunk_id, text, meta, distance in zip(
        result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0]
    ):
        candidates.append(
            CandidateChunk(
                chunk_id=chunk_id,
                text=text,
                doc_title=meta.get("doc_title", ""),
                section_path=meta.get("section_path", ""),
                source_file=meta.get("source_file", ""),
                source_url=meta.get("source_url") or None,
                distance=distance,
            )
        )
    return candidates


def count() -> int:
    return get_collection().count()
