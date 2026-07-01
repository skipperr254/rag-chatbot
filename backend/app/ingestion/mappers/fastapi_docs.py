import re
from pathlib import Path
from typing import Optional

BASE_URL = "https://fastapi.tiangolo.com/"

EXT_LANG = {
    ".py": "python",
    ".js": "javascript",
    ".html": "html",
    ".css": "css",
    ".json": "json",
    ".sh": "bash",
    ".toml": "toml",
    ".yaml": "yaml",
    ".yml": "yaml",
}

# {* ../../docs_src/body/tutorial001_py310.py hl[16] *}
# {* ../../docs_src/dependencies/tutorial013_an_py310.py ln[30:38] hl[31:33] *}
# {* ../../docs_src/bigger_applications/.../users.py hl[1,3] title["app/routers/users.py"] *}
STAR_MACRO_RE = re.compile(r'\{\*\s*(\S+?)((?:\s+(?:ln|hl|title)\[[^\]]*\])*)\s*\*\}')
# {!../../docs_src/templates/static/styles.css!} and {!> ...!}
BANG_MACRO_RE = re.compile(r"\{!\s*>?\s*(\S+?)\s*!\}")


def _parse_directive(directives: str, name: str) -> Optional[str]:
    match = re.search(rf"{name}\[([^\]]*)\]", directives)
    return match.group(1) if match else None


def _select_lines(content: str, spec: str) -> str:
    """spec is a comma-separated list of 1-indexed line numbers/ranges, e.g.
    "1:9,29:35" or "16" -- mirrors the docs' ln[] directive for showing only
    part of a larger source file. Non-adjacent groups get a "..." marker,
    approximating how the real doc build renders the gap."""
    lines = content.splitlines()
    selected: list[str] = []
    prev_end: Optional[int] = None
    for part in spec.split(","):
        part = part.strip()
        start, end = (int(x) for x in part.split(":")) if ":" in part else (int(part), int(part))
        if prev_end is not None and start > prev_end + 1:
            selected.append("...")
        selected.extend(lines[start - 1 : end])
        prev_end = end
    return "\n".join(selected)


def _render_include(docs_en_dir: Path, relative_path: str, directives: str = "") -> str:
    target = (docs_en_dir / relative_path).resolve()
    if not target.is_file():
        return ""  # stale/renamed reference in the docs -- drop it rather than fail ingestion
    content = target.read_text(encoding="utf-8").rstrip("\n")

    line_spec = _parse_directive(directives, "ln")
    if line_spec:
        content = _select_lines(content, line_spec)

    lang = EXT_LANG.get(target.suffix, "")
    fence = f"```{lang}\n{content}\n```"

    title = _parse_directive(directives, "title")
    if title:
        fence = f"{title.strip('\"')}:\n{fence}"
    return fence


def resolve_fastapi_include_macros(markdown_text: str, docs_en_dir: Path) -> str:
    """FastAPI's docs use two custom macro syntaxes (`{* path ln[..] hl[..] *}`
    and `{!path!}` / `{!> path!}`) to inline example source files from
    docs_src/ at doc-build time, via a custom markdown extension we don't run
    as part of this ingestion. Both are resolved relative to docs/en/ (the
    mkdocs config's own directory) -- NOT the individual markdown file's
    directory -- confirmed empirically: files two levels deeper still use the
    same "../../docs_src/..." prefix. `hl[..]` only controls visual
    highlighting in the rendered site and is ignored here; `ln[..]` selects
    which lines of the file to actually show. Without this step, chunks
    would contain a meaningless macro string instead of the actual example
    code, or (for ln-sliced references) the whole oversized file."""

    def replace_star(match: "re.Match[str]") -> str:
        return _render_include(docs_en_dir, match.group(1), match.group(2))

    def replace_bang(match: "re.Match[str]") -> str:
        return _render_include(docs_en_dir, match.group(1))

    text = STAR_MACRO_RE.sub(replace_star, markdown_text)
    text = BANG_MACRO_RE.sub(replace_bang, text)
    return text


def fastapi_docs_url_mapper(relative_path: Path) -> Optional[str]:
    """Map a path under the (already-stripped) docs/en/docs/ tree to its live URL.

    e.g. tutorial/first-steps.md -> https://fastapi.tiangolo.com/tutorial/first-steps/
         tutorial/index.md       -> https://fastapi.tiangolo.com/tutorial/
    Assumes the ingestion root already points at docs/en/docs/ (see
    scripts/fetch_fastapi_docs.py), so no further prefix stripping is needed here.
    """
    if relative_path.suffix != ".md":
        return None
    parts = relative_path.with_suffix("").as_posix().split("/")
    if parts[-1] == "index":
        parts = parts[:-1]
    slug = "/".join(p for p in parts if p)
    return f"{BASE_URL}{slug}/" if slug else BASE_URL
