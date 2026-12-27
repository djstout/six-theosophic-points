#!/usr/bin/env python3
"""Build the EPUB of Jacob Böhme's Six Theosophic Points and Other Writings, tr. J. R. Earle (Constable, 1919).

    python3 scripts/build_epub.py       # reads proofreading/text-final.md, writes build/Six Theosophic Points.epub

The four works are the book's parts, each opened by its divisional title (DIVISIONS, set by hand from the scan); a point,
text, preface or chapter is a file, and the chapters within a point are headings in it. The headings are checked
against the printed Contents (scripts/contents.py).
"""
import html
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contents as printed  # noqa: E402
import layout  # noqa: E402
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
ABOUT = ROOT / "proofreading" / "about.html"
COVER = ROOT / "artwork" / "cover.jpg"
CSS = Path(__file__).resolve().parent / "book.css"
TITLE = "Six Theosophic Points"
SUBTITLE = "And Other Writings"
OUT = ROOT / "build" / f"{TITLE}.epub"
BOOK_ID = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "anamnesis-edition/six-theosophic-points/1919"))

# The Anamnesis Edition: its number (raise it for each release) and who prepared it
EDITION, EDITION_YEAR, EDITOR = "1.0", "2026", "Daniel Stout II"
REPO = "https://github.com/djstout/six-theosophic-points"
SCAN = "https://archive.org/details/sixtheosophicpoi00bhme_0"

ROMAN = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii"]
FIRST_LEAF, LAST_LEAF = 5, 220
BLANK = {14, 126, 128, 150, 152, 176}    # the backs of the divisional titles, of the second Preface and of p. 137


def page_label(leaf):
    """The printed page of a scan leaf."""
    return ROMAN[leaf - 4] if leaf <= 12 else str(leaf - 12)


# The four divisional titles, line by line from the scan: (class, words). b: large; m: medium; s: small capitals;
# n: a small line; t: running text; rule: the short rule.
DIVISIONS = {
    13: [("m", "Sex Puncta Theosophica"), ("n", "or"), ("m", "High and Deep Grounding of"), ("b", None), ("n", "by"),
         ("m", "Jacob Böhme"),
         ("s", "An open gate of all the secrets of life wherein the causes of all beings become known"), ("rule", ""),
         ("t", "Written in the year 1620")],
    125: [("m", "Sex Puncta Mystica"), ("n", "or"), ("m", "A Short Explanation of"), ("b", None), ("n", "by"),
          ("m", "Jacob Böhme"), ("rule", ""), ("t", "Written in the year 1620")],
    151: [("m", "Mysterium Pansophicum"), ("n", "or"), ("m", "A Fundamental Statement"), ("n", "concerning the"),
          ("b", "Earthly and Heavenly Mystery"),
          ("s", "How they are in one another, and how in the earthly the heavenly is manifested"),
          ("m", "Drawn Up in Nine Texts"),
          ("s", "Where Babel, the great city on earth, is to be seen with its power and marvels. Why Babel is born, and "
                "from what. Where Antichrist shall stand naked"),
          ("t", "A most wonderful revelation, taken out of the highest arcanum. Herein is wholly revealed what the "
                "*turba* of all beings is."),
          ("t", "Written for the children of God, who by such warning will flee from burning Babel, and shall be born "
                "children of God out of the *turba*."),
          ("t", "All very earnestly and faithfully given from knowledge of the great Mystery, the 8th May, 1620"),
          ("n", "by"), ("m", "Jacob Böhme")],
    175: [("m", "Theoscopia"), ("n", "or"), ("m", "The Highly Precious Gate of the"), ("b", "Divine Intuition"),
          ("s", "Showing what *Mysterium magnum* is, and how all is from, through and in God; how God is so near all "
                "things, and fills all"), ("rule", ""),
          ("t", "Written in the year 1622"), ("n", "by"), ("m", "Jacob Böhme")],
}

PB_OPEN, PB_CLOSE = "\x03", "\x04"


def pb(label):
    return (f'<span class="pb" id="p{label}" epub:type="pagebreak" role="doc-pagebreak" '
            f'aria-label="Page {label}" title="Page {label}"></span>')


def typeset(s, refs=None):
    """Escape, then italics (*...*), page markers and note references ([^n])."""
    if s.count("*") % 2:
        sys.exit(f"unbalanced italics: {s[:120]!r}")
    s = html.escape(s, quote=False)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
    s = re.sub(r"^(WE|THE)\b", lambda m: f'<span class="sc">{m[1].capitalize()}</span>', s)   # a preface's first word
    s = re.sub(PB_OPEN + r"([^" + PB_CLOSE + r"]+)" + PB_CLOSE, lambda m: pb(m.group(1)), s)
    return re.sub(r"\[\^(\d+)\]", (lambda m: refs(int(m.group(1)))) if refs else "", s)


class Section:
    """One file of the book: a divisional title ("work") or a point, text, preface or chapter ("part")."""
    def __init__(self, kind, leaf, title, file, work):
        self.kind, self.leaf, self.title, self.file, self.work = kind, leaf, title, file, work
        self.marks, self.blocks, self.id = "", [], None


NOTES, HEADINGS, USED = {}, [], []       # {n: (text, leaf)}; [(level, title, leaf, file, id)]; notes referred to


def load_pages():
    t = TEXT.read_text(encoding="utf-8")
    return {int(n): [x for x in b.split("\n") if x.strip()]
            for n, b in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S)}


def sections_from_text(pages, words):
    secs, pending, work, n = [], [], 0, 0

    def mark():
        s = "".join(f"{PB_OPEN}{l}{PB_CLOSE}" for l in pending)
        pending.clear()
        return s

    def heading(level, title, leaf):
        HEADINGS.append((level, title, leaf, secs[-1].file, f"h{len(HEADINGS) + 1}"))
        return HEADINGS[-1][4]

    for leaf in sorted(set(pages) | BLANK):
        if leaf in BLANK:                              # a blank back: its marker stands with the page before
            secs[-1].blocks.append(["blank", f"{PB_OPEN}{page_label(leaf)}{PB_CLOSE}"])
            continue
        pending.append(page_label(leaf))
        for line in pages[leaf]:
            m = re.match(r"(?:####|\{imprint\}) (.+)", line)
            if m:
                secs[-1].blocks.append(["h3" if line[0] == "#" else "imprint", mark() + m.group(1)])
                continue
            m = re.match(r"(#{1,3}) (.+)", line)
            if m and len(m.group(1)) < 3:
                level = len(m.group(1))
                if level == 1:
                    work, n = work + 1, 0
                    file = f"book{work}.xhtml"
                else:
                    n += 1
                    file = f"b{work}-{n:02d}.xhtml"
                secs.append(Section("work" if level == 1 else "part", leaf, m.group(2), file, work))
                secs[-1].marks = mark()
                secs[-1].id = heading(level, m.group(2), leaf)
                continue
            sec = secs[-1]
            if m:
                sec.blocks.append(["h2", mark() + m.group(2), heading(3, m.group(2), leaf)])
                continue
            m = re.match(r"\[\^(\d+)\]: (.+)", line)
            if m:
                NOTES[int(m.group(1))] = (m.group(2), leaf)
                continue
            m = re.match(r"\{(caps|argument)\} (.+)", line)
            if m:
                sec.blocks.append([m.group(1), mark() + m.group(2)])
                continue
            if line.startswith("+ "):
                prev, rest = sec.blocks[-1], line[2:]
                if prev[0] != "p":
                    sys.exit(f"leaf {leaf}: nothing to carry on: {line[:60]!r}")
                joined = layout.join_lines(prev[1], rest, words)
                cut = len(joined) - len(rest)
                if prev[1].endswith("-"):
                    cut += re.match(r"\S*", rest).end()          # after the word the page broke
                prev[1] = joined[:cut] + mark() + joined[cut:]
                continue
            if line.startswith(("{", "#")):
                sys.exit(f"leaf {leaf}: markup not understood: {line[:60]!r}")
            sec.blocks.append(["p", mark() + line])
    return secs


def page_doc(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{body}
</body>
</html>
"""


def header(title, marks="", hid=None):
    idattr = f' id="{hid}"' if hid else ""
    return (f'<div class="chapter-header"><h1 class="chapter-title"{idattr}>{marks}{title}</h1>'
            '<p class="chapter-fleuron" aria-hidden="true">❦</p></div>')


class SectionNotes:
    """The notes a file refers to, numbered through the book and set at the file's end with their pages."""
    def __init__(self):
        self.used = []

    def ref(self, n):
        if n not in NOTES or n in USED:
            sys.exit(f"reference {n}: no such note, or referred to twice")
        self.used.append(n)
        USED.append(n)
        return (f'<a class="fn-ref" id="fnref-{n}" href="#fn-{n}" epub:type="noteref" role="doc-noteref">'
                f'<sup>{n}</sup></a>')

    def html(self):
        if not self.used:
            return ""
        rows = [f'<aside class="footnote" epub:type="footnote" role="doc-footnote" id="fn-{n}"><p>'
                f'<a class="fn-back" href="#fnref-{n}" title="Back to the text">{n}</a> {typeset(NOTES[n][0])} '
                f'<span class="fn-page">(p. {page_label(NOTES[n][1])})</span></p></aside>' for n in self.used]
        return ('<section class="footnotes" epub:type="footnotes" role="doc-endnotes">'
                '<h2 class="footnotes-heading">Notes</h2>' + "\n".join(rows) + "</section>")


def section_doc(sec):
    notes, out, after = SectionNotes(), [], "heading"
    if sec.kind == "work":
        out.append(f'<div class="division" id="{sec.id}">')
        marks = typeset(sec.marks)
        for cls, words in DIVISIONS[sec.leaf]:
            if cls == "rule":
                out.append('<hr class="ornament-rule"/>')
            elif cls == "b":
                out.append(f'<h1 class="part-title">{typeset(words or sec.title)}</h1>')
            else:
                out.append(f'<p class="div-{cls}">{marks}{typeset(words)}</p>')
                marks = ""
        for _, mark in sec.blocks:
            out[-1] = out[-1].replace("</p>", typeset(mark) + "</p>")
        return page_doc(sec.title, "\n".join(out) + "</div>")
    out.append(header(typeset(sec.title), typeset(sec.marks), sec.id))
    for b in sec.blocks:
        kind, words = b[0], b[1]
        if kind == "h2":
            out.append(f'<h2 class="point-chapter" id="{b[2]}">{typeset(words)}</h2>')
        elif kind == "h3":
            out.append(f'<h3 class="subheading">{typeset(words)}</h3>')
        elif kind in ("caps", "argument", "imprint"):
            out.append(f'<p class="{kind}">{typeset(words, notes.ref)}</p>')
        elif kind == "blank":
            out[-1] = re.sub(r"</p>$", lambda m: typeset(words) + "</p>", out[-1])
            continue
        else:
            out.append(f'<p{" class=" + chr(34) + "first" + chr(34) if after != "p" else ""}>'
                       f'{typeset(words, notes.ref)}</p>')
        after = kind
    return page_doc(sec.title, "\n".join(out) + notes.html())


def title_page():
    return page_doc(TITLE, f"""<div class="title-page" epub:type="titlepage">
  <p class="edition-tag">{pb("i")}{pb("ii")}{pb("iii")}1919 · Anamnesis Edition</p>
  <h1 class="book-title">{TITLE}</h1>
  <p class="book-subtitle">{SUBTITLE}</p>
  <hr class="ornament-rule"/>
  <p class="book-by">By</p>
  <p class="book-author">Jacob Böhme</p>
  <p class="book-by">Newly translated into English by</p>
  <p class="book-author">John Rolleston Earle, <span class="sc">M.A.</span></p>
  <p class="colophon-small">London · Constable and Company Ltd · 1919</p>
  <p class="imprint">{pb("iv")}Printed in Great Britain</p>
  <p class="colophon-small">Anamnesis Edition {EDITION} · Prepared by {EDITOR}</p>
</div>""")


def contents_page():
    """The printed Contents, each entry linked to its heading."""
    rows, open_list = [], False
    marks = {"The Sixth Point.": "vi", "On the Divine Intuition": "vii"}
    for (level, title, words, page), (_, _, _, file, hid) in zip(printed.CONTENTS, HEADINGS):
        label = marks.pop(title, None)
        m = pb(label) if label else ""
        if level == 1:
            if open_list:
                rows.append("</ul>")
            rows.append(f'<h2 class="toc-group">{m}<a href="{file}">{title}</a></h2><ul class="toc-list">')
            open_list = True
            continue
        words = f" {typeset(words)}" if words else ""
        rows.append(f'<li class="toc-l{level}">{m}<a href="{file}#{hid}"><span class="sc">{title}</span>{words}</a> '
                    f'<span class="toc-pg">{page}</span></li>')
    rows.append("</ul>")
    return page_doc("Contents", header("Contents", pb("v")) + "\n".join(rows))


def check_contents():
    """Every heading of the text against the printed Contents: the same level, words and page."""
    want = [(l, t.rstrip("."), str(p)) for l, t, _, p in printed.CONTENTS]
    got = [(l, t, page_label(leaf)) for l, t, leaf, _, _ in HEADINGS]
    if want != got:
        sys.exit("the text is not the Contents:\n  " + "\n  ".join(f"{a} / {b}" for a, b in zip(want, got) if a != b))


def nav_doc(secs, page_targets):
    toc = ['<li><a href="title.xhtml">Title Page</a></li>', '<li><a href="contents.xhtml">Contents</a></li>']
    for w in (x for x in secs if x.kind == "work"):
        parts = []
        for x in (x for x in secs if x.kind == "part" and x.work == w.work):
            subs = "".join(f'<li><a href="{f}#{h}">{t}</a></li>' for l, t, _, f, h in HEADINGS if l == 3 and f == x.file)
            parts.append(f'<li><a href="{x.file}">{x.title}</a>' + (f"<ol>{subs}</ol>" if subs else "") + "</li>")
        toc.append(f'<li><a href="{w.file}">{w.title}</a><ol>' + "\n".join(parts) + "</ol></li>")
    toc.append('<li><a href="about.xhtml">About This Edition</a></li>')
    plist = "\n".join(f'<li><a href="{f}#p{l}">{l}</a></li>' for l, f in page_targets)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head><meta charset="UTF-8"/><title>Contents</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>
{chr(10).join(toc)}
</ol></nav>
<nav epub:type="page-list" id="page-list" hidden="hidden"><h1>Pages</h1><ol>
{plist}
</ol></nav>
<nav epub:type="landmarks" id="landmarks" hidden="hidden"><h1>Landmarks</h1><ol>
<li><a epub:type="titlepage" href="title.xhtml">Title Page</a></li>
<li><a epub:type="toc" href="contents.xhtml">Contents</a></li>
<li><a epub:type="bodymatter" href="book1.xhtml">Six Theosophic Points</a></li>
</ol></nav>
</body>
</html>
"""


def edition_credit():
    return (f'<h2 class="section-heading">This Edition</h2>'
            f'<p class="first">Anamnesis Edition {EDITION}, {EDITION_YEAR}. Prepared by {EDITOR}.</p>'
            f'<p>The edition’s source, proofreading lists and scripts are at <a href="{REPO}">{REPO.removeprefix("https://")}</a>. '
            f'The <a href="{SCAN}">primary scan</a> is held by the Internet Archive.</p>')


def about_page():
    body = ABOUT.read_text(encoding="utf-8") if ABOUT.exists() else ""
    return page_doc("About This Edition", header("About This Edition") + body + edition_credit())


def opf(files, images):
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
             '<item id="css" href="style.css" media-type="text/css"/>']
    for f in files:
        items.append(f'<item id="x-{Path(f).stem}" href="{f}" media-type="application/xhtml+xml"/>')
    for img in images:
        props = ' properties="cover-image"' if img == "cover.jpg" else ""
        items.append(f'<item id="img-{Path(img).stem}" href="images/{img}" media-type="image/jpeg"{props}/>')
    spine = "\n".join(f'<itemref idref="x-{Path(f).stem}"/>' for f in files)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>
<dc:title>{TITLE}: {SUBTITLE}</dc:title>
<dc:creator id="author">Jacob Böhme</dc:creator>
<dc:contributor id="translator">John Rolleston Earle</dc:contributor>
<meta refines="#translator" property="role" scheme="marc:relators">trl</meta>
<dc:contributor id="editor">{EDITOR}</dc:contributor>
<meta refines="#editor" property="role" scheme="marc:relators">edt</meta>
<dc:language>en</dc:language>
<dc:date>1919</dc:date>
<dc:publisher>Anamnesis Edition</dc:publisher>
<dc:description>Four short works by Jacob Böhme (1575–1624), in John Rolleston Earle’s translation of 1919: Six Theosophic Points, Six Mystical Points, On the Earthly and Heavenly Mystery, and On the Divine Intuition.</dc:description>
<dc:source>{SCAN}</dc:source>
<meta property="dcterms:modified">{modified}</meta>
<meta property="schema:accessMode">textual</meta>
<meta property="schema:accessMode">visual</meta>
<meta property="schema:accessModeSufficient">textual</meta>
<meta property="schema:accessibilityFeature">structuralNavigation</meta>
<meta property="schema:accessibilityFeature">printPageNumbers</meta>
<meta property="schema:accessibilityFeature">alternativeText</meta>
<meta property="schema:accessibilityFeature">tableOfContents</meta>
<meta property="schema:accessibilityHazard">none</meta>
<meta property="schema:accessibilitySummary">Headings, linked notes and the printed page numbers.</meta>
<meta property="pageBreakSource">Six Theosophic Points and Other Writings, Constable and Company Ltd, London, 1919</meta>
</metadata>
<manifest>
{chr(10).join(items)}
</manifest>
<spine>
{spine}
</spine>
</package>
"""


def main():
    words = layout.unbroken_words(page_text.load())
    secs = sections_from_text(load_pages(), words)
    check_contents()
    docs = {}
    if COVER.exists():
        with Image.open(COVER) as im:
            cw, ch = im.size
        docs["cover.xhtml"] = page_doc("Cover", f'<div class="cover"><img src="images/cover.jpg" alt="Cover" '
                                       f'width="{cw}" height="{ch}"/></div>')
    docs["title.xhtml"] = title_page()
    docs["contents.xhtml"] = contents_page()
    for section in secs:
        docs[section.file] = section_doc(section)
    if USED != sorted(NOTES):
        sys.exit(f"notes {sorted(NOTES)}, referred to {USED}")
    docs["about.xhtml"] = about_page()

    page_targets = [(l, f) for f, x in docs.items() for l in re.findall(r'<span class="pb" id="p([^"]+)"', x)]
    expected = [page_label(p) for p in range(FIRST_LEAF, LAST_LEAF + 1) if p != 12]      # p. viii, blank, is not marked
    if [l for l, _ in page_targets] != expected:
        sys.exit(f"page markers wrong: {sorted(set(expected) ^ {l for l, _ in page_targets})}")

    images = ["cover.jpg"] if COVER.exists() else []
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".tmp.epub")
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
""", compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/package.opf", opf(list(docs), images), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav_doc(secs, page_targets), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS.read_text(encoding="utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        for f, d in docs.items():
            z.writestr(f"OEBPS/{f}", d, compress_type=zipfile.ZIP_DEFLATED)
        if images:
            z.write(COVER, "OEBPS/images/cover.jpg", compress_type=zipfile.ZIP_STORED)
    tmp.replace(OUT)
    print(f"Built {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.2f} MB): {len(secs)} sections, "
          f"{len(USED)} notes, {len(page_targets)} page markers" + ("" if images else "; NO COVER YET"))


if __name__ == "__main__":
    main()
