"""The reconciled text, page by page, with the corrections in scripts/proofreading.py applied.

    import text; pages = text.load()      # {scan leaf: text, one printed line to a line}
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from proofreading import PROOFREADING  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RECONCILED = ROOT / "proofreading" / "reconciled.md"

# The readings set a space after an apostrophe (God’ s) and within a hyphened word or a reference (i. 1 - 3): the book
# sets none.
CONTRACTION = re.compile(r"(?<=[A-Za-z.])’ (?=(?:s|t|ll|re|ve|d|m)\b)")
VERSES = re.compile(r"(?<=\d)\s?[-–]\s?(?=\d)")


def load():
    pages = {int(n): x for n, x in re.findall(r"<!-- Page (\d+) -->\n\n(.*?)\n\n---\n",
                                              RECONCILED.read_text(encoding="utf-8"), re.S)}
    pages = {p: VERSES.sub("–", CONTRACTION.sub("’", x)) for p, x in pages.items()}
    for p, old, new in PROOFREADING:
        n = pages.get(p, "").count(old)
        if n != 1:
            sys.exit(f"proofreading.py: page {p}: {old!r} found {n} times")
        pages[p] = pages[p].replace(old, new)
    return pages
