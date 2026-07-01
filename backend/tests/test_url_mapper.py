from pathlib import Path

from app.ingestion.mappers.fastapi_docs import (
    fastapi_docs_url_mapper,
    resolve_fastapi_include_macros,
)


def test_maps_plain_file_to_trailing_slash_url():
    url = fastapi_docs_url_mapper(Path("tutorial/first-steps.md"))
    assert url == "https://fastapi.tiangolo.com/tutorial/first-steps/"


def test_maps_nested_index_to_directory_root():
    url = fastapi_docs_url_mapper(Path("tutorial/index.md"))
    assert url == "https://fastapi.tiangolo.com/tutorial/"


def test_maps_top_level_index_to_base_url():
    url = fastapi_docs_url_mapper(Path("index.md"))
    assert url == "https://fastapi.tiangolo.com/"


def test_ignores_non_markdown_files():
    assert fastapi_docs_url_mapper(Path("tutorial/diagram.png")) is None


def test_maps_deeply_nested_file():
    url = fastapi_docs_url_mapper(Path("advanced/security/http-basic-auth.md"))
    assert url == "https://fastapi.tiangolo.com/advanced/security/http-basic-auth/"


def test_resolve_star_macro_inlines_file_as_code_block(tmp_path):
    docs_en_dir = tmp_path / "docs" / "en"
    (docs_en_dir / "docs" / "tutorial").mkdir(parents=True)
    docs_src = tmp_path / "docs_src" / "body"
    docs_src.mkdir(parents=True)
    (docs_src / "tutorial001.py").write_text("class Item:\n    name: str\n", encoding="utf-8")

    markdown = "Some intro.\n\n{* ../../docs_src/body/tutorial001.py hl[2] *}\n\nMore text."
    resolved = resolve_fastapi_include_macros(markdown, docs_en_dir)

    assert "```python\nclass Item:\n    name: str\n```" in resolved
    assert "{*" not in resolved


def test_resolve_bang_macro_infers_language_from_extension(tmp_path):
    docs_en_dir = tmp_path / "docs" / "en"
    docs_en_dir.mkdir(parents=True)
    docs_src = tmp_path / "docs_src" / "templates" / "static"
    docs_src.mkdir(parents=True)
    (docs_src / "styles.css").write_text("body { color: red; }\n", encoding="utf-8")

    markdown = "{!../../docs_src/templates/static/styles.css!}"
    resolved = resolve_fastapi_include_macros(markdown, docs_en_dir)

    assert resolved.strip() == "```css\nbody { color: red; }\n```"


def test_resolve_star_macro_with_ln_slices_selected_lines(tmp_path):
    docs_en_dir = tmp_path / "docs" / "en"
    docs_en_dir.mkdir(parents=True)
    docs_src = tmp_path / "docs_src" / "dependencies"
    docs_src.mkdir(parents=True)
    file_lines = "\n".join(f"line{i}" for i in range(1, 11))
    (docs_src / "tutorial013.py").write_text(file_lines + "\n", encoding="utf-8")

    markdown = "{* ../../docs_src/dependencies/tutorial013.py ln[1:2,8:9] hl[8] *}"
    resolved = resolve_fastapi_include_macros(markdown, docs_en_dir)

    assert resolved.strip() == "```python\nline1\nline2\n...\nline8\nline9\n```"


def test_resolve_macro_with_missing_file_drops_silently(tmp_path):
    docs_en_dir = tmp_path / "docs" / "en"
    docs_en_dir.mkdir(parents=True)

    markdown = "before {* ../../docs_src/missing/file.py *} after"
    resolved = resolve_fastapi_include_macros(markdown, docs_en_dir)

    assert resolved == "before  after"
