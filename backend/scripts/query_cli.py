"""Interactive REPL for testing the full RAG pipeline (retrieval -> rerank
-> generation -> streaming -> memory) before any HTTP layer exists.

Usage:
    python scripts/query_cli.py            # full pipeline: answer + citations
    python scripts/query_cli.py --raw      # retrieval only, no generation call
"""

import argparse
import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app.generation.claude_client import stream_answer
from app.generation.condenser import condense_question
from app.generation.prompt import build_system_prompt
from app.memory.store import store
from app.retrieval.embedder import embed_query
from app.retrieval.pipeline import retrieve
from app.retrieval.reranker import rerank
from app.retrieval.vectorstore import count
from app.retrieval.vectorstore import query as vector_query

TOP_K = 20
FINAL_K = 5
CITATION_RE = re.compile(r"\[(\d+)\]")


def print_candidates(label: str, candidates) -> None:
    print(f"\n-- {label} --")
    for i, c in enumerate(candidates, start=1):
        distance = getattr(c, "distance", None)
        distance_str = f"{distance:.4f}" if distance is not None else "  n/a "
        print(f"  {i:2d}. dist={distance_str}  {c.section_path}  ({c.source_file})")


def run_raw(question: str) -> None:
    embedding = embed_query(question)
    candidates = vector_query(embedding, n_results=TOP_K)
    print_candidates(f"top {TOP_K} by vector similarity", candidates)

    ranked = rerank(question, candidates, top_k=FINAL_K)
    print_candidates(f"top {FINAL_K} after rerank", ranked)


def run_full(conversation_id: str, message: str) -> None:
    history = store.recent(conversation_id)

    search_query = condense_question(history, message)
    if search_query != message:
        print(f"  [condensed query] {search_query}")

    retrieval = retrieve(search_query)
    system_prompt = build_system_prompt(retrieval.context)

    print("\n-- answer --")
    full_answer = ""
    for token in stream_answer(system_prompt, history, message):
        print(token, end="", flush=True)
        full_answer += token
    print()

    # Only show sources actually cited in the answer -- retrieval always
    # returns its top-k regardless of relevance, so an uncited source means
    # the model looked at it and decided it didn't actually answer the
    # question (e.g. a same-topic-different-framework question).
    cited_ids = {int(n) for n in CITATION_RE.findall(full_answer)}
    cited_sources = [s for s in retrieval.sources if s.id in cited_ids]
    if cited_sources:
        print("\n-- sources --")
        for s in cited_sources:
            print(f"  [{s.id}] {s.section}  ({s.url})")

    store.append(conversation_id, "user", message)
    store.append(conversation_id, "assistant", full_answer)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", action="store_true", help="Retrieval only, skip generation")
    args = parser.parse_args()

    n = count()
    print(f"Chroma collection has {n} chunks.")
    if n == 0:
        print("Run `python scripts/ingest.py --source ./data/fastapi_docs` first.")
        return

    conversation_id = str(uuid.uuid4())
    print("Type a question (empty line or Ctrl+C to quit).")
    while True:
        try:
            question = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not question:
            break

        if args.raw:
            run_raw(question)
        else:
            run_full(conversation_id, question)


if __name__ == "__main__":
    main()
