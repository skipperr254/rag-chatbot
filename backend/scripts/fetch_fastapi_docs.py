"""One-time fetch of the official FastAPI docs (English, markdown only) as
the demo knowledge base for this RAG chatbot.

Sparse-clones docs/en/docs/ (the markdown) and docs_src/ (the Python/JS/etc
example files the docs embed via a custom macro) from github.com/fastapi/fastapi
(MIT licensed), resolves those macros into real fenced code blocks, and
flattens the result into backend/data/fastapi_docs/, so that e.g.
data/fastapi_docs/tutorial/first-steps.md is the ingestion root's relative
path -- matching what app/ingestion/mappers/fastapi_docs.py expects.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ingestion.mappers.fastapi_docs import resolve_fastapi_include_macros

REPO_URL = "https://github.com/fastapi/fastapi.git"
SPARSE_PATHS = ["docs/en/docs", "docs_src"]

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEST_DIR = BACKEND_DIR / "data" / "fastapi_docs"


def run(cmd: list[str], cwd: Path) -> None:
    print(f"$ {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=True)


def main() -> None:
    if DEST_DIR.exists():
        print(f"Removing existing {DEST_DIR} ...")
        shutil.rmtree(DEST_DIR)
    DEST_DIR.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="fastapi-docs-clone-") as tmp:
        tmp_path = Path(tmp)
        run(
            ["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", REPO_URL, "."],
            cwd=tmp_path,
        )
        run(["git", "sparse-checkout", "set", *SPARSE_PATHS], cwd=tmp_path)

        docs_en_dir = tmp_path / "docs" / "en"
        docs_root = docs_en_dir / "docs"
        if not docs_root.is_dir():
            print(f"error: expected {docs_root} to exist after sparse-checkout", file=sys.stderr)
            sys.exit(1)

        for md_file in docs_root.rglob("*.md"):
            relative = md_file.relative_to(docs_root)
            dest_file = DEST_DIR / relative
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            text = md_file.read_text(encoding="utf-8")
            resolved = resolve_fastapi_include_macros(text, docs_en_dir)
            dest_file.write_text(resolved, encoding="utf-8")

    md_count = len(list(DEST_DIR.rglob("*.md")))
    print(f"Fetched and resolved {md_count} markdown files into {DEST_DIR}")


if __name__ == "__main__":
    main()
