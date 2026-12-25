"""Guards for the documentation."""

from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_docs_stay_readable() -> None:
    """A bad script once blew a page up to 90 MB, which GitHub cannot show."""
    pages = [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]
    assert pages
    huge = [str(p.relative_to(ROOT)) for p in pages if p.stat().st_size > 500_000]
    assert not huge
