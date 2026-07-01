import hashlib
import re
from dataclasses import dataclass
from typing import Optional

from app.ingestion.loader import RawDocument
from app.ingestion.url_mapper import UrlMapper

HEADER_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")
FENCE_RE = re.compile(r"^\s*```")

TARGET_CHUNK_CHARS = 3200
OVERLAP_CHARS = 500


@dataclass
class HeaderSection:
    level: int
    section_path: str
    heading: Optional[str]
    body: str


@dataclass
class Chunk:
    chunk_id: str
    doc_title: str
    section_path: str
    source_file: str
    source_url: Optional[str]
    chunk_index: int
    text: str


ATTR_LIST_RE = re.compile(r"\s*\{[^}]*\}\s*$")


def strip_attr_list(title: str) -> str:
    """MkDocs' attr_list extension lets headings carry custom anchors, e.g.
    "## Path Parameters { #path-parameters }" -- strip that suffix so it
    doesn't leak into doc titles, breadcrumbs, or citations shown to users."""
    return ATTR_LIST_RE.sub("", title).strip()


def humanize_filename(path) -> str:
    stem = path.stem
    if stem.lower() == "index" and path.parent.name:
        stem = path.parent.name
    words = re.split(r"[-_]+", stem)
    return " ".join(w.capitalize() for w in words if w) or stem


def extract_doc_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        match = re.match(r"^#\s+(.+?)\s*$", line)
        if match:
            return strip_attr_list(match.group(1))
    return fallback


def split_by_headers(text: str, doc_title: str) -> list[HeaderSection]:
    """Split markdown into one section per heading (any level H1-H4).

    Each section's body runs until the next heading of any level. The
    section_path breadcrumb is built from a stack of ancestor headings, so
    e.g. an H3 under "Tutorial" > "Path Parameters" gets
    section_path = "Tutorial > Path Parameters > <its own title>".
    Content before the first heading (if any) becomes its own section keyed
    off doc_title.
    """
    lines = text.splitlines()
    sections: list[HeaderSection] = []
    stack: list[tuple[int, str]] = []

    current_heading: Optional[str] = None
    current_level = 0
    current_lines: list[str] = []
    in_fence = False

    def flush() -> None:
        body = "\n".join(current_lines).strip("\n")
        if not body and current_heading is None:
            return
        section_path = " > ".join(title for _, title in stack) if stack else doc_title
        sections.append(
            HeaderSection(
                level=current_level,
                section_path=section_path,
                heading=current_heading,
                body=body,
            )
        )

    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            current_lines.append(line)
            continue

        header_match = None if in_fence else HEADER_RE.match(line)
        if header_match:
            flush()
            level = len(header_match.group(1))
            title = strip_attr_list(header_match.group(2))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
            current_heading = title
            current_level = level
            current_lines = []
        else:
            current_lines.append(line)

    flush()
    return sections


def _split_into_paragraphs(body: str) -> list[str]:
    """Split on blank lines; a fenced code block is kept as one atomic unit
    so it's never split across chunks."""
    lines = body.splitlines()
    paragraphs: list[str] = []
    buffer: list[str] = []
    in_fence = False

    def flush() -> None:
        if buffer and any(line.strip() for line in buffer):
            paragraphs.append("\n".join(buffer).strip("\n"))
        buffer.clear()

    for line in lines:
        if FENCE_RE.match(line):
            if in_fence:
                buffer.append(line)
                flush()
                in_fence = False
            else:
                flush()
                buffer.append(line)
                in_fence = True
            continue

        if in_fence:
            buffer.append(line)
        elif line.strip() == "":
            flush()
        else:
            buffer.append(line)

    flush()
    return paragraphs


def _is_fence_block(paragraph: str) -> bool:
    lines = paragraph.splitlines()
    return bool(lines) and lines[0].lstrip().startswith("```")


def _expand_oversized_paragraph(paragraph: str, target_chars: int) -> list[str]:
    """Break up a single "paragraph" that has no blank lines in it (e.g. a
    long bullet list with no blank lines between items) into line-sized
    pieces. Fenced code blocks are left untouched -- they're already atomic."""
    if len(paragraph) <= target_chars or _is_fence_block(paragraph):
        return [paragraph]

    lines = paragraph.splitlines()
    pieces: list[str] = []
    current = ""
    for line in lines:
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > target_chars and current:
            pieces.append(current)
            current = line
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def split_long_section(
    body: str,
    target_chars: int = TARGET_CHUNK_CHARS,
    overlap_chars: int = OVERLAP_CHARS,
) -> list[str]:
    if not body.strip():
        return []
    if len(body) <= target_chars:
        return [body]

    paragraphs: list[str] = []
    for para in _split_into_paragraphs(body):
        paragraphs.extend(_expand_oversized_paragraph(para, target_chars))

    pieces: list[str] = []
    current = ""
    for para in paragraphs:
        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) > target_chars and current:
            pieces.append(current)
            tail = current[-overlap_chars:] if overlap_chars else ""
            current = f"{tail}\n\n{para}" if tail else para
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def make_chunk_id(relative_path: str, chunk_index: int) -> str:
    raw = f"{relative_path}::{chunk_index}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def chunk_document(doc: RawDocument, url_mapper: Optional[UrlMapper] = None) -> list[Chunk]:
    relative_path_str = doc.relative_path.as_posix()
    doc_title = extract_doc_title(doc.text, fallback=humanize_filename(doc.relative_path))
    source_url = url_mapper(doc.relative_path) if url_mapper else None

    sections = split_by_headers(doc.text, doc_title)

    chunks: list[Chunk] = []
    chunk_index = 0
    for section in sections:
        for piece in split_long_section(section.body):
            text = f"{section.section_path}\n\n{piece}".strip()
            chunks.append(
                Chunk(
                    chunk_id=make_chunk_id(relative_path_str, chunk_index),
                    doc_title=doc_title,
                    section_path=section.section_path,
                    source_file=relative_path_str,
                    source_url=source_url,
                    chunk_index=chunk_index,
                    text=text,
                )
            )
            chunk_index += 1
    return chunks
