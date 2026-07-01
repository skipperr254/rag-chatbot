"""Ingest a folder of markdown docs into the Chroma vector store.

Usage:
    python scripts/ingest.py --source ./data/fastapi_docs --dry-run
    python scripts/ingest.py --source ./data/fastapi_docs --url-mapper fastapi

--dry-run runs the loader + chunker only (no embedding/Chroma calls) and
prints stats, so chunking quality can be sanity-checked against real content
before spending any Voyage AI credits.
"""

import argparse
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app.ingestion.chunker import Chunk, chunk_document
from app.ingestion.loader import load_markdown_documents
from app.ingestion.url_mapper import UrlMapper, no_op_mapper

URL_MAPPERS: dict[str, UrlMapper] = {
    "none": no_op_mapper,
}
try:
    from app.ingestion.mappers.fastapi_docs import fastapi_docs_url_mapper

    URL_MAPPERS["fastapi"] = fastapi_docs_url_mapper
except ImportError:
    pass


def build_chunks(source: Path, url_mapper: UrlMapper) -> list[Chunk]:
    docs = load_markdown_documents(source)
    chunks: list[Chunk] = []
    for doc in docs:
        chunks.extend(chunk_document(doc, url_mapper=url_mapper))
    return chunks, docs


def print_stats(chunks: list[Chunk], docs) -> None:
    sizes = [len(c.text) for c in chunks]
    with_url = sum(1 for c in chunks if c.source_url)

    print(f"Documents loaded:   {len(docs)}")
    print(f"Chunks produced:    {len(chunks)}")
    print(f"Chunks with a URL:  {with_url}/{len(chunks)}")
    if sizes:
        print(f"Chunk size (chars): min={min(sizes)} max={max(sizes)} "
              f"mean={statistics.mean(sizes):.0f} median={statistics.median(sizes):.0f}")
    outliers = sorted(chunks, key=lambda c: len(c.text), reverse=True)[:5]
    print("\nLargest chunks:")
    for c in outliers:
        print(f"  {len(c.text):5d} chars  {c.source_file}  [{c.section_path}]")

    print("\nSample chunk:")
    sample = chunks[len(chunks) // 2]
    print(f"  doc_title:    {sample.doc_title}")
    print(f"  section_path: {sample.section_path}")
    print(f"  source_file:  {sample.source_file}")
    print(f"  source_url:   {sample.source_url}")
    print(f"  text preview: {sample.text[:200]!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="Folder of markdown files to ingest")
    parser.add_argument(
        "--url-mapper",
        choices=sorted(URL_MAPPERS.keys()),
        default="fastapi" if "fastapi" in URL_MAPPERS else "none",
        help="Which path->URL mapping to use for citations",
    )
    parser.add_argument("--dry-run", action="store_true", help="Chunk only, skip embedding/Chroma")
    args = parser.parse_args()

    source = Path(args.source)
    url_mapper = URL_MAPPERS[args.url_mapper]
    chunks, docs = build_chunks(source, url_mapper)

    if args.dry_run:
        print_stats(chunks, docs)
        return

    from app.ingestion.embed_and_store import embed_and_store

    embed_and_store(chunks)
    print(f"Embedded and stored {len(chunks)} chunks from {len(docs)} documents.")


if __name__ == "__main__":
    main()
