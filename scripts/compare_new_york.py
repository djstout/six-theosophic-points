#!/usr/bin/env python3
"""Compare the settled text with the New York edition (Knopf, 1920), another setting of the same translation.

    python3 scripts/compare_new_york.py        # writes proofreading/new-york.md

Its lines break elsewhere, so its two copies cannot vote with the London ones; but a misreading that every London
reading shares would show against it. Its own text is taken by vote, word by word, from six readings (the Archive's OCR,
Apple Vision and Tesseract, of two copies: proofreading/readings/new-york-1920/ and original/new-york-1920/). Each
place where most of them agree against the text is listed: settled on the London scan, it is an error of ours
(scripts/proofreading.py) or a difference between the editions (left as London prints it).
"""
import difflib
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402
import reconcile  # noqa: E402
import text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
READINGS = ROOT / "proofreading" / "readings" / "new-york-1920"
COPIES = ROOT / "original" / "new-york-1920"
WORD = re.compile(r"[A-Za-zÀ-ÿ0-9]+(?:[-’'][A-Za-zÀ-ÿ0-9]+)*|[.,;:?!()\[\]]")


def words(lines):
    """The words and stops of some printed lines, the words broken at a line end joined."""
    t = "\n".join(l.strip() for l in lines if l.strip())
    t = re.sub(r"[-¬]\n(?=[a-z])", "", t).translate(str.maketrans({"’": "'", "‘": "'", "`": "'"}))
    return WORD.findall(t)


def furniture(lines):
    lines = list(lines)
    if lines and reconcile.head_like(lines[0], 0):
        lines.pop(0)
    while lines and re.fullmatch(r"\W*(\d{1,3}|[A-Z])?\W*", lines[-1].strip()):
        lines.pop()
    return lines


def readings():
    out = []
    for name in ("sixtheosophicpoi00bhme", "sixtheosophicpoi00bh"):
        out.append((name, [[l[0] for l in ls] for _, ls in sorted(reconcile.hocr_pages(COPIES / f"{name} hOCR.html").items())]))
        out.append((name + "/vision", [[l.split("\t", 1)[-1] for l in f.read_text(encoding="utf-8").splitlines()]
                                       for f in sorted((READINGS / f"vision-{name}").glob("*.tsv"))]))
        out.append((name + "/tesseract", [f.read_text(encoding="utf-8").splitlines()
                                          for f in sorted((READINGS / f"tesseract-{name}").glob("*.txt"))]))
    return [(n, [w for page in pages for w in words(furniture(page))]) for n, pages in out]


def main():
    pages = text.load()
    base, where = [], []
    carry = ""
    for p in sorted(pages):
        body = layout.body_text(p, pages[p])
        body = carry + body
        carry = ""
        m = re.search(r"(\S+)-$", body)                       # a word broken over the page
        if m:
            carry, body = m.group(1), body[:m.start()]
        ws = words(body.split("\n"))
        base += ws
        where += [p] * len(ws)
    key = [w.lower() for w in base]
    votes = {}
    rs = readings()
    for name, ws in rs:
        low = [w.lower() for w in ws]
        # aligned in steps, page by page of ours, for speed: a window of the reading follows the text
        sm = difflib.SequenceMatcher(None, key, low, autojunk=False) if len(key) < 3000 else None
        ops = sm.get_opcodes() if sm else stepped(key, low)
        for op, a1, a2, b1, b2 in ops:
            if op != "equal" and a2 - a1 <= 6 and b2 - b1 <= 6:
                votes.setdefault((a1, a2), Counter())[" ".join(ws[b1:b2])] += 1
    rows = []
    for (a1, a2), c in sorted(votes.items()):
        reading, n = c.most_common(1)[0]
        if n >= 4:
            rows.append(f"| {where[min(a1, len(where) - 1)]} | {' '.join(base[max(0, a1 - 5):a1])} "
                        f"**[{' '.join(base[a1:a2])}]** {' '.join(base[a2:a2 + 4])} | {reading} | {n} |")
    (ROOT / "proofreading" / "new-york.md").write_text(
        "# Where the New York edition (Knopf, 1920) reads otherwise\n\nBy scripts/compare_new_york.py.\n\n"
        "| leaf | the text | New York | readings of 6 |\n|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(len(rows), "differences of", len(base), "words and stops")


def stepped(a, b, size=1500):
    """SequenceMatcher's opcodes, found in windows of the two lists that follow one another."""
    ops, i, j = [], 0, 0
    while i < len(a):
        wa, wb = a[i:i + size], b[j:j + size + 700]
        last = i + size >= len(a)
        got = difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_opcodes()
        if not last:                       # keep up to the last long run of agreement in the window's first part
            runs = [k for k, (op, a1, a2, _, _) in enumerate(got) if op == "equal" and a2 - a1 >= 6 and a2 <= size - 100]
            got = got[:(runs[-1] if runs else len(got) - 1) + 1]
        ops += [(op, a1 + i, a2 + i, b1 + j, b2 + j) for op, a1, a2, b1, b2 in got]
        i, j = i + got[-1][2], j + got[-1][4]
        if last:
            break
    return ops


if __name__ == "__main__":
    main()
