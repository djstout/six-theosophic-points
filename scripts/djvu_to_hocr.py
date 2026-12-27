#!/usr/bin/env python3
"""Make an hOCR file and a page-numbers file for a witness that has only the Archive's DjVu XML (an older ABBYY item).

    python3 scripts/djvu_to_hocr.py NAME OFFSET      # original/witnesses/NAME djvu.xml; leaf = printed page + OFFSET

Writes "NAME hOCR.html" and "NAME page numbers.json" beside it, in the form scripts/reconcile.py reads.
"""
import html
import json
import re
import sys
from pathlib import Path

WIT = Path(__file__).resolve().parent.parent / "original" / "witnesses"


def main():
    name, offset = sys.argv[1], int(sys.argv[2])
    pages = (WIT / f"{name} djvu.xml").read_text(encoding="utf-8").split("<OBJECT ")[1:]
    out = ['<html><head><meta name="ocr-system" content="ABBYY FineReader"/></head><body>']
    for leaf, page in enumerate(pages):
        w, h = (int(re.search(rf'\b{k}="(\d+)"', page).group(1)) for k in ("width", "height"))
        out.append(f'<div class="ocr_page" id="page_{leaf:06d}" title="bbox 0 0 {w} {h}">')
        for line in re.findall(r"<LINE>(.*?)</LINE>", page, re.S):
            words = [([int(x) for x in c.split(",")[:4]], html.unescape(t).strip())
                     for c, t in re.findall(r'<WORD[^>]*coords="([^"]+)"[^>]*>([^<]*)<', line)]
            words = [(c, t) for c, t in words if t]
            if not words:
                continue
            x0, x1 = min(c[0] for c, _ in words), max(c[2] for c, _ in words)
            y0, y1 = min(c[3] for c, _ in words), max(c[1] for c, _ in words)      # coords: left, bottom, right, top
            spans = " ".join(f'<span class="ocrx_word" title="bbox {c[0]} {c[3]} {c[2]} {c[1]}">{html.escape(t)}</span>'
                             for c, t in words)
            out.append(f'<span class="ocr_line" title="bbox {x0} {y0} {x1} {y1}; x_size {y1 - y0}">{spans}</span>')
        out.append("</div>")
    (WIT / f"{name} hOCR.html").write_text("\n".join(out) + "</body></html>", encoding="utf-8")
    nums = [{"leafNum": p + offset, "pageNumber": str(p)} for p in range(1, 209) if p + offset < len(pages)]
    (WIT / f"{name} page numbers.json").write_text(json.dumps({"pages": nums}), encoding="utf-8")
    print(name, len(pages), "leaves")


if __name__ == "__main__":
    main()
