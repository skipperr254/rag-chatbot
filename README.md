# FastAPI Docs Assistant

A RAG (Retrieval-Augmented Generation) chatbot that answers questions about FastAPI using only the official documentation, with inline citations linking back to the real pages. Built from scratch (no LangChain/LlamaIndex) as a learning exercise in how RAG pipelines actually work under the hood, and as a portfolio piece.

![Screenshot placeholder](./docs/screenshot.png)

## Why this project

To have a chatbot trained trained on the FastAPI docs. May greatly increase the speed of working with the docs trying to find something specific which may not be the easiest browsing the web docs. 

## Architecture

```
Ingestion (one-time, offline)
  fetch_fastapi_docs.py -> markdown files (docs_src macros resolved into real code)
    -> loader.py -> chunker.py (header-aware split + overlap) -> Chunk[]
    -> embedder.py (Voyage) -> vectorstore.py (Chroma, persisted to disk)

Query (per chat turn)
  user message -> [condenser.py: rewrite follow-ups as standalone questions]
    -> embedder.py (embed query) -> vectorstore.py (top-20 similarity search)
    -> reranker.py (Voyage rerank -> top-5) -> pipeline.py (assemble numbered context)
    -> prompt.py (system prompt: answer only from context, cite sources, refuse gracefully)
    -> claude_client.py (Claude, streamed)
    -> routers/chat.py streams NDJSON: {token}* -> {sources} -> {done|error}
    -> frontend parses NDJSON over fetch, renders markdown + citations live
```

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python, FastAPI |
| Generation | Claude API (`anthropic` SDK), streaming |
| Embeddings + reranking | Voyage AI (`voyageai` SDK) — Anthropic's recommended embedding partner |
| Vector store | Chroma (`chromadb.PersistentClient`, local on-disk) |
| Frontend | React + Vite + TypeScript + Tailwind v4 + shadcn/ui |
| Demo content | Official FastAPI docs (MIT licensed) |

No LangChain/LlamaIndex — chunking, retrieval, and orchestration are hand-written so the mechanics are transparent and the code stays easy to reason about.

## Setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; use .venv/bin/activate on macOS/Linux
pip install -r requirements-dev.txt

cp .env.example .env
# fill in ANTHROPIC_API_KEY and VOYAGE_API_KEY in .env

python scripts/fetch_fastapi_docs.py         # fetch + resolve the demo doc corpus
python scripts/ingest.py --source ./data/fastapi_docs   # chunk, embed, store in Chroma

uvicorn app.main:app --reload --port 8000
```

Sanity checks along the way:

```bash
pytest                                        # unit tests + retrieval smoke test
python scripts/query_cli.py                   # full pipeline REPL (retrieval + generation)
python scripts/query_cli.py --raw             # retrieval only, inspect ranking
python scripts/eval_smoke_test.py             # retrieval eval against hand-written Q&A pairs
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env   # VITE_API_BASE_URL, defaults to http://localhost:8000
npm run dev
```

Open the printed local URL (default `http://localhost:5173`) with the backend running.

## Design decisions

- **Chunking**: markdown-header-aware splitting (each heading becomes a section with a breadcrumb like `Tutorial > Path Parameters > Predefined values`), with oversized sections further split on paragraph/line boundaries (never inside a fenced code block) at ~800 tokens with ~120–150 token overlap. This keeps retrieved chunks semantically coherent instead of arbitrary fixed-size windows.
- **Two-stage retrieval**: a cheap embedding-similarity pass pulls a wide candidate pool (top-20), then a Voyage cross-encoder reranks down to the final top-5 used as context. This meaningfully improves precision over naive top-k vector search alone.
- **Doc macro resolution**: FastAPI's docs reference example code via a custom build-time macro (`{* path hl[..] *}` / `{!path!}`) that pulls from a separate `docs_src/` folder. Since this project doesn't run FastAPI's real doc build, `fetch_fastapi_docs.py` resolves these macros itself (including line-range slicing and file-title labels) so chunks contain actual code instead of an unresolved macro string.
- **Citations, revealed only if actually used**: the system prompt requires numbered inline citations (`[1]`, `[2]`) matching a `sources` list. Retrieval always returns its top-k regardless of relevance, so a source can be lexically close to the query without answering it — e.g. asking a FastAPI-docs question but about Django still scored high on rerank (0.76) because it shares the same vocabulary ("dependency injection", "background tasks"), so a relevance-score threshold can't reliably catch it. What's reliable is whether the model actually cited the source: the `sources` event is sent *after* the full answer streams, filtered down to only the citation numbers that appear in the text. This also means sources land below the answer instead of appearing before it, matching normal chat UX.
- **NDJSON over SSE**: the frontend needs to `POST` a JSON body (message + conversation id), but browser `EventSource` only supports `GET`. Streaming newline-delimited JSON over a normal `fetch` avoids that limitation without needing websockets.
- **Conversation memory**: in-memory only (per-process, lost on restart) — a deliberate scope cut for a single-process demo. Follow-up questions are rewritten into standalone queries (via a cheap Haiku call) before retrieval, so pronoun-dependent follow-ups like "what about query parameters?" still retrieve the right docs, while the original phrasing is still what's sent to the main generation call.
- **Explicit API timeouts**: both the Voyage and Anthropic clients are given explicit timeouts/retries rather than relying on SDK defaults — a stalled external API call should fail fast with a clear error, not hang a chat turn indefinitely.

## Evaluation

`scripts/eval_smoke_test.py` runs ~14 hand-written questions through the retrieval pipeline only (no generation) and asserts the expected doc page shows up in the reranked results — a cheap, fast check of retrieval quality that also runs under `pytest` (`tests/test_retrieval_smoke.py`). It's scoped to retrieval correctness, not generated-answer quality; see Future improvements for an LLM-judge style eval.

## Future improvements

- Hybrid BM25 + vector search
- Persistent, database-backed chat history (currently in-memory/ephemeral)
- Multi-doc-source connectors (PDFs, other doc sites) — the ingestion pipeline is already generic over any folder of markdown plus an injectable URL mapper, so this mostly means writing new loaders/mappers
- LLM-judge / RAGAS-style evaluation of answer quality, not just retrieval
- Prompt caching on the (static) system prompt instructions
- Relevance-score threshold to short-circuit obviously out-of-scope questions before calling Claude at all
- Conversation summarization instead of hard-truncating history
- Auth / multi-tenancy, rate limiting
- Docker packaging for one-command local deployment

## License

MIT. The bundled demo corpus (FastAPI docs) is fetched at setup time from the [fastapi/fastapi](https://github.com/fastapi/fastapi) repository (MIT licensed) and is not committed to this repo.
