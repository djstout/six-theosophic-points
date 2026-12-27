"""Lay out the settled text: headings, numbered paragraphs and each page's notes.

Every line of proofreading/reconciled.md (with the corrections of scripts/proofreading.py, via scripts/text.py) has the
box of the printed line it came from (proofreading/geometry.tsv, written by scripts/reconcile.py). Page by page:

  headings    from HEADS in scripts/contents.py, transcribed from the scan; they stand in for the lines above the text
  notes       the lines at the foot of the page from the one NOTES names, checked on the scan
  paragraphs  begin where a line is set in from the left edge (fitted per page: the scan is skewed)
  marks       the page number and the printer's gathering marks at the foot of a page (B, C…) are dropped

The book numbers its paragraphs afresh in each chapter. The numbers must run in order, or the script stops: that catches
a paragraph missed or run into another.

Lines are joined into paragraphs; a word broken at a line end is joined, keeping the hyphen only if the book never
prints the word unbroken. A paragraph that runs on from the page before starts with "+ ".

Output: proofreading/text.md (one block to a line, `<!-- Page N -->` between pages, N the scan leaf):

  # Six Mystical Points        one of the four works (its divisional title is set in scripts/build_epub.py)
  ## The First Point           a point, text, preface or chapter
  ### Chapter I                a chapter within a point
  {caps} text                  the matter of a point, in small capitals
  {argument} text              the matter of a chapter, in italic
  #### text                    a centred heading in italic within a chapter
  {imprint} text               the printer's name, under the last page's text
  text…                        a paragraph ("+ text…" continues the paragraph before)
  [^n]: text                   a note, its mark [^n] in the text
"""
import csv
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import text  # noqa: E402
from contents import HEADS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GEOMETRY = ROOT / "proofreading" / "geometry.tsv"
OUT = ROOT / "proofreading" / "text.md"
EIGHT = str.maketrans("3", "8")
FIGURES = []             # the paragraph numbers put right in this way: (leaf, as voted, as due)
INDENT = 50              # pixels on the scan: a paragraph is set in by about 120

# The five notes, transcribed from the scan: {scan leaf: (number, a pattern for how its first printed line begins, a
# pattern for the words of the text about its mark, those words with the mark, the note)}. The mark of the first stands
# in a heading (HEADS). The book marks each with a superior 1; this edition numbers them through.
NOTES = {
    135: (1, r"\W*1?\W*i\.? ?e", None, None, "*i.e.* What things are sins, and what makes them sins."),
    139: (2, r"\W*1?\W*Mr\. H", r"but with\W*1?\W* ?its own love", "but with[^2] its own love",
          "Mr. H. H. Joachim writes: ‘Böhme’s point here is very deep: the individual’s will when united with God does "
          "not lose its individuality. It takes all into itself with a love *peculiar to itself*—but since it is *love*, "
          "and not *desire*, it (the love) can be the will’s very own, peculiar to it, and yet not separate it from other "
          "individuals or from God.’"),
    163: (3, r"\W*1?\W*The explanatory", r"\[of this time\S*(?: \S)?$", "[of this time].[^3]",
          "The explanatory additions within brackets [ ] are from Claassen’s book of extracts."),
    179: (4, r"\W*1?\W*Dr\. Stirling", r"of its primal being\W*1?\W*$", "of its primal being.[^4]",
          "Dr. Stirling’s rendering of *Urstand*."),
    203: (5, r"\W*1?\W*Ichts the", r"something \(Ichts\),\W*1?\W* ?as", "something (Ichts),[^5] as",
          "*Ichts* the opposite of *Nichts* (nothing) is “I,” self-consciousness.—Hegel, *Hist. of Phil.*, vol. iii. "
          "p. 286."),
}
# centred lines within the text: {scan leaf: (how the first of them begins, how many printed lines, the block)}
WITHIN = {
    22: ("The Second Text", 1, "#### The Second Text."),
    25: ("Of the first Principle in itself", 2, "#### Of the first Principle in itself; what it is (singly) in itself."),
    220: ("Printed by", 2, "{imprint} Printed by T. and A. Constable, Printers to His Majesty at the Edinburgh University "
                           "Press"),
}


def geometry():
    g = {}
    with GEOMETRY.open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            g[int(r["pdf"]), int(r["line"])] = (int(r["x0"]), int(r["y0"]), int(r["x1"]), int(r["y1"]), float(r["size"]))
    return g


def left_edge(rows):
    """The left edge of the text as a line x = a + b*y, fitted to the lines that are not set in."""
    pts = [(y, x) for x, y in rows]
    for _ in range(3):
        if len(pts) < 3:
            break
        ys, xs = zip(*pts)
        my, mx = statistics.mean(ys), statistics.mean(xs)
        vy = sum((y - my) ** 2 for y in ys) or 1
        b = sum((y - my) * (x - mx) for y, x in pts) / vy
        a = mx - b * my
        res = [x - (a + b * y) for y, x in pts]
        keep = [(y, x) for (y, x), r in zip(pts, res) if r < 20]
        if len(keep) == len(pts):
            break
        pts = keep
    ys, xs = zip(*pts) if pts else ((0,), (0,))
    my, mx = statistics.mean(ys), statistics.mean(xs)
    vy = sum((y - my) ** 2 for y in ys) or 1
    b = sum((y - my) * (x - mx) for y, x in pts) / vy
    return lambda y: mx + b * (y - my)


def unbroken_words(pages):
    """The words the book prints whole, and the compounds it prints with a hyphen within a line."""
    whole = {w.lower() for x in pages.values() for w in re.findall(r"(?<![-\w’])[A-Za-zÀ-žāēīōū]+(?![-\w’])", x)}
    compounds = {c.lower() for x in pages.values() for c in re.findall(r"[A-Za-zÀ-žāēīōū]+-[A-Za-zÀ-žāēīōū]+", x)}
    return whole, compounds


_DICT = None
SUFFIXES = ("s", "es", "ed", "d", "ing", "ly", "al", "ally", "ness", "ity", "ities", "ism", "ist", "ists", "ion", "ions",
            "ive", "ively", "ies", "ied", "er", "ers", "ment", "ments", "ical", "ically", "ize", "izes", "ized", "ization",
            "able", "ability", "ibility", "ous", "ously")


LOOKUPS = ROOT / "proofreading" / "dictionary.tsv"   # every answer the word list gave, so a build needs no word list
_SEEN = None


def in_dictionary(w):
    """The system's word list, with the common endings. Each answer is kept in proofreading/dictionary.tsv, which
    is all a machine without the word list (the CI) has to go on."""
    global _DICT, _SEEN
    w = w.lower()
    if _SEEN is None:
        _SEEN = {}
        if LOOKUPS.exists():
            for line in LOOKUPS.read_text(encoding="utf-8").splitlines()[1:]:
                k, v = line.split("\t")
                _SEEN[k] = v == "yes"
    if w in _SEEN:
        return _SEEN[w]
    words = Path("/usr/share/dict/words")
    if not words.exists():
        sys.exit(f"{w!r} is not in {LOOKUPS.name}, and there is no word list here: run the scripts on macOS and "
                 "commit what they write")
    if _DICT is None:
        _DICT = {x.strip().lower() for x in open(words, encoding="utf-8")}
    found = False
    for v in {w, w.replace("our", "or"), w.replace("ll", "l")}:      # British spellings
        if v in _DICT or any(v.endswith(x) and (v[:-len(x)] in _DICT or v[:-len(x)] + "e" in _DICT
                                                or v[:-len(x)] + "y" in _DICT) for x in SUFFIXES):
            found = True
            break
    _SEEN[w] = found
    LOOKUPS.write_text("word\tin the word list\n" + "".join(f"{k}\t{'yes' if v else 'no'}\n" for k, v in sorted(_SEEN.items())),
                       encoding="utf-8")
    return found


# Words broken at a line end that the dictionary does not know, checked on the scan: JOIN are one word, KEEP are
# hyphenated. proofreading/hyphens.md lists every hyphen kept at a line end.
JOIN = set()
KEEP = set()
KEPT = []
HYPHENS = ROOT / "proofreading" / "hyphens.md"


def join_lines(a, b, words):
    """Join a printed line to the next; a word broken at the line end loses its hyphen unless the book prints it
    with one within a line, or neither the book nor the dictionary has it whole."""
    if not a:
        return b
    if a.endswith("-") and not a.endswith("--"):
        whole, compounds = words
        m1 = re.search(r"([A-Za-zÀ-žāēīōū]+)-$", a)
        m2 = re.match(r"([A-Za-zÀ-žāēīōū]+)", b)
        if m1 and m2:
            w1, w2 = m1.group(1).lower(), m2.group(1).lower()
            if f"{w1}-{w2}" in JOIN or f"{w1}-{w2}" not in compounds and f"{w1}-{w2}" not in KEEP and \
                    (w1 + w2 in whole or in_dictionary(w1 + w2)):
                return a[:-1] + b
            KEPT.append(f"{m1.group(1)}-{m2.group(1)}")
        return a + b
    if a.endswith("——"):                                 # a name left blank: "Miss W—— / knew"
        return a + " " + b
    if a.endswith(("—", "‘", "“")) or b.startswith("—") and not b.startswith("——"):
        return a + b                                     # a dash at either end of a line: "it seems to me / —to"
    return a + " " + b


def body_lines(p, lines):
    """(the index of the first line of the text, the index after the last): between them no heading, page number or
    gathering mark."""
    first = 0
    if p in HEADS:
        start = HEADS[p][0]
        if start is None:
            return 0, 0
        first = next((j for j, l in enumerate(lines) if l.lower().startswith(start.lower())), None)
        if first is None:
            sys.exit(f"leaf {p}: no line begins {start!r}")
    last = len(lines)
    while last > first and re.fullmatch(r"\W*(\d{1,3}|[A-Z]\s?2?)?\W*", lines[last - 1]):
        last -= 1
    return first, last


def body_text(p, page):
    """A page's text without its headings, notes and foot: what scripts/find_italics.py looks for italics in."""
    lines = page.splitlines()
    first, last = body_lines(p, lines)
    if p in NOTES:
        last = next(j for j in range(first, last) if re.match(NOTES[p][1], lines[j]))
    return "\n".join(lines[first:last])


def main():
    pages, g = text.load(), geometry()
    words = unbroken_words(pages)
    out, cur, due = [], None, 0

    def flush():
        nonlocal cur
        if cur:
            out.append(cur)
        cur = None

    for p in sorted(pages):
        lines = [l for l in pages[p].splitlines()]
        first, last = body_lines(p, lines)
        out.append(f"\n<!-- Page {p} -->\n")
        if p in HEADS:
            out.extend(HEADS[p][1])
            due = 1
        note_from, note = last, None
        if p in NOTES:
            n, start, about, marked, words_of = NOTES[p]
            note_from = next((j for j in range(first, last) if re.match(start, lines[j])), None)
            if note_from is None:
                sys.exit(f"leaf {p}: no note begins {start!r}")
            note = f"[^{n}]: {words_of}"
        page_from = len(out)
        within = WITHIN.get(p)
        at = next((j for j in range(first, note_from) if within and lines[j].startswith(within[0])), None)
        if within and at is None:
            sys.exit(f"leaf {p}: no line begins {within[0]!r}")
        boxes = {j: g[p, j] for j in range(first, note_from) if (p, j) in g}
        widest = max((x[2] - x[0] for x in boxes.values()), default=0)
        edge = left_edge([(x[0], x[1]) for x in boxes.values() if x[2] - x[0] >= 0.9 * widest])
        for j in range(first, note_from):
            l = lines[j].strip()
            if at is not None and at <= j < at + within[1]:
                if j == at:
                    flush()
                    out.append(within[2])
                continue
            if not l:
                continue
            x = boxes.get(j)
            m = re.match(r"(\d+)[.,] ", l)
            if m and int(m.group(1)) != due and m.group(1).translate(EIGHT) == str(due).translate(EIGHT):
                l = f"{due}. {l[m.end():]}"            # every reading now and then takes the book's 3 for an 8
                FIGURES.append((p, m.group(1), due))
                m = re.match(r"(\d+)\. ", l)
            numbered = bool(m) and int(m.group(1)) == due
            set_in = x is not None and x[0] - edge(x[1]) > INDENT
            if set_in and re.match(r"[a-z]", l):
                print(f"leaf {p}: set in but lower case, carried on: {l[:50]}")
                set_in = False
            if numbered and not set_in:
                print(f"leaf {p}: number {due} not set in: {l[:50]}")
            if set_in and not numbered:
                print(f"leaf {p}: set in, number {due} due: {l[:50]}")
            if set_in or numbered or j == first and p in HEADS:
                flush()
                cur = l
                if numbered:
                    due += 1
            elif cur is None:
                cur = "+ " + l
            else:
                cur = join_lines(cur, l, words)
        flush()
        if note:
            if about:
                hits = [k for k in range(page_from, len(out)) if re.search(about, out[k])]
                if len(hits) != 1:
                    sys.exit(f"leaf {p}: the note's mark: {about!r} found in {len(hits)} paragraphs")
                out[hits[0]] = re.sub(about, lambda m: marked, out[hits[0]], count=1)
            out.append(note)
    OUT.write_text("\n".join(out).lstrip() + "\n", encoding="utf-8")
    HYPHENS.write_text("# Hyphens kept at a line end\n\nBy scripts/layout.py: check each on the scan; a word to join goes in "
                       "JOIN.\n\n" + "".join(f"- {w}\n" for w in sorted(set(KEPT))), encoding="utf-8")
    print("numbers read 8 for 3:", FIGURES)
    print(OUT.relative_to(ROOT), sum(1 for o in out if o and not o.startswith("\n")), "blocks")


if __name__ == "__main__":
    main()
