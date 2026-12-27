#!/usr/bin/env python3
"""Generate plain-text votes with Tesseract (`brew install tesseract`; needs Pillow).

    python3 scripts/read_tesseract.py main 23-25
    python3 scripts/read_tesseract.py WITNESS
    python3 scripts/reconcile.py --tesseract

Main readings use PDF page numbers, witness readings use zero-based leaves.
Use --redo to replace existing readings and --lang to select installed models.
"""
import argparse
import io
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

from read_scan import IMAGES, OUT, parse_pages
from read_witnesses import WIT, leaves

# Match read_scan.py when adapting this script to a different scan.
# The first and last leaves are calibration cards, and PDF page p is leaf p.
FIRST_PDF_PAGE = 1
FIRST_PDF_LEAF = 1
TRAILING_LEAVES = 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("copy", help="main or the Internet Archive witness identifier")
    parser.add_argument("pages", nargs="*", help="page or leaf numbers and inclusive ranges")
    parser.add_argument("--redo", action="store_true")
    parser.add_argument("--lang", default="eng")
    parser.add_argument("--max-side", type=int, default=0,
                        help="resize the longer side to this many pixels at most")
    args = parser.parse_intermixed_args()
    if not shutil.which("tesseract"):
        parser.error("tesseract is required (brew install tesseract)")

    primary = args.copy == "main"
    archive = IMAGES if primary else WIT / f"{args.copy}_jp2.zip"
    output = OUT / ("tesseract" if primary else f"tesseract-{args.copy}")
    offset = FIRST_PDF_LEAF - FIRST_PDF_PAGE if primary else 0
    env = dict(os.environ)
    env.setdefault("OMP_THREAD_LIMIT", "1")

    with zipfile.ZipFile(archive) as images:
        jp2 = sorted(name for name in images.namelist() if name.endswith(".jp2"))
        first = FIRST_PDF_PAGE if primary else 0
        last = len(jp2) - 1 - offset - (TRAILING_LEAVES if primary else 0)
        pages = (parse_pages if primary else leaves)(args.pages, last)
        if any(page < first or page > last for page in pages):
            parser.error(f"page or leaf is outside {first}–{last}")
        output.mkdir(parents=True, exist_ok=True)
        for page in pages:
            target = output / f"{page:03d}.txt"
            if target.exists() and not args.redo:
                continue
            with Image.open(io.BytesIO(images.read(jp2[page + offset]))) as source:
                raster = source.convert("L")
            if args.max_side:
                raster.thumbnail((args.max_side, args.max_side), Image.Resampling.LANCZOS)
            png = io.BytesIO()
            raster.save(png, format="PNG", compress_level=1)
            result = subprocess.run(["tesseract", "stdin", "stdout", "-l", args.lang],
                                    input=png.getvalue(), stdout=subprocess.PIPE, env=env, check=True)
            # Publish only a successful reading. Use the output directory for the atomic replace.
            with tempfile.NamedTemporaryFile(dir=output, delete=False) as temporary:
                pending = Path(temporary.name)
                try:
                    temporary.write(result.stdout)
                    temporary.close()
                    pending.replace(target)
                finally:
                    pending.unlink(missing_ok=True)
            print(f"{args.copy}: {page}/{last}", flush=True)


if __name__ == "__main__":
    main()
