from pathlib import Path

from app.ingestion.chunker import (
    chunk_document,
    extract_doc_title,
    split_by_headers,
    split_long_section,
)
from app.ingestion.loader import RawDocument

SAMPLE_MD = """# Path Parameters

You can declare path parameters with the same syntax used by Python format strings.

## Path parameters with types

You can declare the type of a path parameter using standard Python type annotations.

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/items/{item_id}")
async def read_item(item_id: int):
    return {"item_id": item_id}
```

### Data conversion

FastAPI will convert the request path parameter to the declared type.

## Order matters

When creating path operations, you can find situations where you have a fixed path.
"""


def test_extract_doc_title_from_h1():
    assert extract_doc_title(SAMPLE_MD, fallback="fallback") == "Path Parameters"


def test_extract_doc_title_falls_back_when_no_h1():
    assert extract_doc_title("just text, no heading", fallback="First Steps") == "First Steps"


def test_split_by_headers_builds_breadcrumbs():
    sections = split_by_headers(SAMPLE_MD, doc_title="Path Parameters")
    section_paths = [s.section_path for s in sections]

    assert "Path Parameters" in section_paths
    assert "Path Parameters > Path parameters with types" in section_paths
    assert "Path Parameters > Path parameters with types > Data conversion" in section_paths
    assert "Path Parameters > Order matters" in section_paths


def test_split_by_headers_pops_stack_on_sibling_heading():
    # "Order matters" is a sibling of "Path parameters with types" (both H2),
    # so it must NOT inherit "Data conversion" (H3) as an ancestor.
    sections = split_by_headers(SAMPLE_MD, doc_title="Path Parameters")
    order_matters = next(s for s in sections if s.heading == "Order matters")
    assert order_matters.section_path == "Path Parameters > Order matters"


def test_split_by_headers_keeps_code_fence_with_its_section():
    sections = split_by_headers(SAMPLE_MD, doc_title="Path Parameters")
    types_section = next(s for s in sections if s.heading == "Path parameters with types")
    assert "```python" in types_section.body
    assert "return {\"item_id\": item_id}" in types_section.body


def test_split_long_section_returns_single_piece_when_short():
    body = "Short body text."
    assert split_long_section(body, target_chars=100) == [body]


def test_split_long_section_never_splits_inside_code_fence():
    fence = "```python\n" + "\n".join(f"x{i} = {i}" for i in range(200)) + "\n```"
    body = "Intro paragraph.\n\n" + fence + "\n\nOutro paragraph."

    pieces = split_long_section(body, target_chars=50, overlap_chars=10)

    fence_piece = next(p for p in pieces if "```python" in p)
    assert fence_piece.count("```") == 2  # opening + closing fence both present, uncut


def test_split_long_section_applies_overlap_between_pieces():
    paragraphs = [f"Paragraph {i} " + ("word " * 30) for i in range(10)]
    body = "\n\n".join(paragraphs)

    pieces = split_long_section(body, target_chars=200, overlap_chars=50)

    assert len(pieces) > 1
    # the tail of piece N should reappear at the start of piece N+1
    tail_of_first = pieces[0][-50:]
    assert tail_of_first in pieces[1]


def test_chunk_document_attaches_metadata_and_url():
    doc = RawDocument(relative_path=Path("tutorial/path-params.md"), text=SAMPLE_MD)

    def mapper(relative_path: Path):
        return f"https://example.com/{relative_path.with_suffix('').as_posix()}/"

    chunks = chunk_document(doc, url_mapper=mapper)

    assert len(chunks) >= 4
    assert all(c.doc_title == "Path Parameters" for c in chunks)
    assert all(c.source_file == "tutorial/path-params.md" for c in chunks)
    assert all(c.source_url == "https://example.com/tutorial/path-params/" for c in chunks)
    # chunk_index should be strictly increasing within a document
    assert [c.chunk_index for c in chunks] == sorted(c.chunk_index for c in chunks)


def test_chunk_document_ids_are_stable_across_runs():
    doc = RawDocument(relative_path=Path("tutorial/path-params.md"), text=SAMPLE_MD)
    ids_first_run = [c.chunk_id for c in chunk_document(doc)]
    ids_second_run = [c.chunk_id for c in chunk_document(doc)]
    assert ids_first_run == ids_second_run
    assert len(set(ids_first_run)) == len(ids_first_run)  # all unique


def test_chunk_document_handles_file_with_no_headings():
    doc = RawDocument(relative_path=Path("plain.md"), text="Just a plain paragraph, no headings at all.")
    chunks = chunk_document(doc)
    assert len(chunks) == 1
    assert chunks[0].doc_title == "Plain"
    assert chunks[0].section_path == "Plain"
