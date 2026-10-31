"""Wiki bütünlüğü: kırık [[bağlantı]] yok, her sayfa index.md'de listeli, CLAUDE.md wiki giriş noktasını gösteriyor."""

from __future__ import annotations

from pathlib import Path
import re

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WIKI_DIR = PROJECT_ROOT / "docs" / "wiki"
WIKI_LINK_RE = re.compile(r"\[\[([^\]\n]+)\]\]")


def test_claude_md_points_to_wiki_entrypoints() -> None:
    text = (PROJECT_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "docs/wiki/index.md" in text and "docs/wiki/Rules.md" in text


def test_wiki_links_resolve_and_pages_are_indexed() -> None:
    pages = {p.stem: p for p in WIKI_DIR.glob("*.md")}
    assert "index" in pages
    broken = [
        f"{name}.md -> [[{target}]]"
        for name, path in pages.items()
        for target in WIKI_LINK_RE.findall(path.read_text(encoding="utf-8"))
        if target != "..." and target not in pages  # "[[...]]" Rules.md içinde şablon örneği
    ]
    assert not broken, f"Kırık wiki bağlantıları: {broken}"

    indexed = set(WIKI_LINK_RE.findall(pages["index"].read_text(encoding="utf-8")))
    missing = [name for name in pages if name != "index" and name not in indexed]
    assert not missing, f"index.md içinde listelenmemiş sayfalar: {missing}"
