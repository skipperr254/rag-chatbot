from dataclasses import dataclass
from typing import Optional

from app.retrieval.embedder import embed_query
from app.retrieval.reranker import rerank
from app.retrieval.vectorstore import CandidateChunk
from app.retrieval.vectorstore import query as vector_query

DEFAULT_TOP_K = 20
DEFAULT_FINAL_K = 5


@dataclass
class SourceRef:
    id: int
    title: str
    section: str
    url: Optional[str]
    snippet: str


@dataclass
class RetrievalResult:
    context: str
    sources: list[SourceRef]


def _snippet(text: str, length: int = 220) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= length else flat[:length].rstrip() + "..."


def assemble_context(ranked: list[CandidateChunk]) -> RetrievalResult:
    """Build the numbered context block fed to Claude, plus the parallel
    sources list the frontend renders under the answer. Chunk text already
    starts with its own section_path breadcrumb (see chunker.py), so the
    per-block label only adds the citation number and the resolvable URL."""
    sources: list[SourceRef] = []
    blocks: list[str] = []
    for i, chunk in enumerate(ranked, start=1):
        sources.append(
            SourceRef(
                id=i,
                title=chunk.doc_title,
                section=chunk.section_path,
                url=chunk.source_url,
                snippet=_snippet(chunk.text),
            )
        )
        blocks.append(f"[{i}] (source: {chunk.source_url or chunk.source_file})\n{chunk.text}")
    return RetrievalResult(context="\n\n".join(blocks), sources=sources)


def retrieve(query: str, top_k: int = DEFAULT_TOP_K, final_k: int = DEFAULT_FINAL_K) -> RetrievalResult:
    embedding = embed_query(query)
    candidates = vector_query(embedding, n_results=top_k)
    ranked = rerank(query, candidates, top_k=final_k)
    return assemble_context(ranked)
