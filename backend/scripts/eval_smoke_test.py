"""Retrieval-only smoke test: for each hand-written question, assert that at
least one of the reranked top results comes from the expected doc page.

This checks retrieval correctness, not generated-answer quality (see
README "Future improvements" for an LLM-judge style eval as a stretch goal).

Usage:
    python scripts/eval_smoke_test.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import yaml

from app.retrieval.embedder import embed_query
from app.retrieval.pipeline import DEFAULT_FINAL_K, DEFAULT_TOP_K
from app.retrieval.reranker import rerank
from app.retrieval.vectorstore import CandidateChunk
from app.retrieval.vectorstore import query as vector_query

QA_PATH = Path(__file__).resolve().parent.parent / "eval" / "qa_pairs.yaml"


def load_qa_pairs() -> list[dict]:
    with open(QA_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_case(
    question: str, top_k: int = DEFAULT_TOP_K, final_k: int = DEFAULT_FINAL_K
) -> list[CandidateChunk]:
    embedding = embed_query(question)
    candidates = vector_query(embedding, n_results=top_k)
    return rerank(question, candidates, top_k=final_k)


def main() -> None:
    qa_pairs = load_qa_pairs()
    passed = 0

    for case in qa_pairs:
        question = case["question"]
        expected = case["expected_source_contains"]
        ranked = run_case(question)
        hit = any(expected in c.source_file for c in ranked)

        status = "PASS" if hit else "FAIL"
        print(f"[{status}] {question}")
        if hit:
            passed += 1
        else:
            print(f"    expected source containing: {expected!r}")
            for c in ranked:
                print(f"    got: {c.source_file}")

    total = len(qa_pairs)
    print(f"\n{passed}/{total} passed")
    if passed < total:
        sys.exit(1)


if __name__ == "__main__":
    main()
