from dataclasses import dataclass
from pathlib import Path


@dataclass
class RawDocument:
    relative_path: Path
    text: str


def load_markdown_documents(root_dir: Path) -> list[RawDocument]:
    """Recursively load every .md file under root_dir into a RawDocument.

    Generic over any folder of markdown files -- no knowledge of any
    particular documentation set lives here.
    """
    root_dir = Path(root_dir)
    documents: list[RawDocument] = []
    for path in sorted(root_dir.rglob("*.md")):
        relative_path = path.relative_to(root_dir)
        text = path.read_text(encoding="utf-8")
        documents.append(RawDocument(relative_path=relative_path, text=text))
    return documents
