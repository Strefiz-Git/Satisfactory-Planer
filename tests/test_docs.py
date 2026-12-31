"""BUGS.md existe em PT, EN e ES e as três versões têm de se manter a par."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMES = ("BUGS.md", "BUGS.en.md", "BUGS.es.md")


def _shape(name):
    """Secções e pontos, mais o código citado (ficheiros, campos), por ordem."""
    text = (ROOT / "docs" / name).read_text(encoding="utf-8")
    return ([line.split()[0] for line in text.splitlines() if line.startswith(("# ", "- "))],
            sorted(re.findall(r"`[^`]+`", text)))


def test_bugs_translations_match():
    portuguese = _shape(NAMES[0])
    for name in NAMES[1:]:
        assert _shape(name) == portuguese, name


def test_build_copies_every_language():
    source = (ROOT / "app" / "build.py").read_text(encoding="utf-8")
    assert all(f'"{name}"' in source for name in NAMES)
