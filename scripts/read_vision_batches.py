#!/usr/bin/env python3
"""Resume missing or empty Vision readings using one macOS process per group of leaves."""

import argparse
import subprocess
import tempfile
import zipfile
from pathlib import Path

from read_scan import HELPER_SRC, IMAGES, OUT, hocr_pages
from reconcile import PAGES
from read_witnesses import WIT, leaves

BATCH_SIZE = 12


def read_batch(binary, images, names, batch, scratch):
    paths = []
    for leaf in batch:
        path = scratch / f"{leaf:03d}.jp2"
        path.write_bytes(images.read(names[leaf]))
        paths.append(path)
    result = subprocess.run([str(binary), *map(str, paths)], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr or "Vision failed without a diagnostic")
    rows = {}
    leaf = None
    for line in result.stdout.splitlines():
        if line.startswith("== "):
            path = Path(line.removeprefix("== ").removesuffix(" FAILED"))
            leaf = int(path.stem)
            rows[leaf] = None if line.endswith(" FAILED") else []
        elif leaf is not None and rows[leaf] is not None:
            rows[leaf].append(line)
    for leaf, path in zip(batch, paths):
        if rows.get(leaf) is None:
            png = path.with_suffix(".png")
            subprocess.run(["opj_decompress", "-i", str(path), "-o", str(png)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)
            result = subprocess.run([str(binary), str(png)], capture_output=True, text=True, check=True)
            header, *lines = result.stdout.splitlines()
            if header.endswith(" FAILED"):
                raise RuntimeError(f"Vision could not decode leaf {leaf}")
            rows[leaf] = lines
            png.unlink()
        path.unlink()
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("copy", help="main or a witness identifier")
    cli.add_argument("pages", nargs="*")
    args = cli.parse_args()
    main_scan = args.copy == "main"
    output = OUT / ("vision-boxes" if main_scan else f"vision-{args.copy}")
    output.mkdir(parents=True, exist_ok=True)
    if main_scan:
        for folder in ("ia", "vision"):
            (OUT / folder).mkdir(exist_ok=True)
        ia = hocr_pages()
    archive = IMAGES if main_scan else WIT / f"{args.copy}_jp2.zip"
    with zipfile.ZipFile(archive) as images, tempfile.TemporaryDirectory() as temporary:
        names = sorted(name for name in images.namelist() if name.endswith(".jp2"))
        selected = leaves(args.pages, len(names) - 1) if args.pages or not main_scan else PAGES
        if any(leaf < 0 or leaf >= len(names) for leaf in selected):
            cli.error("leaf out of range")
        todo = [leaf for leaf in selected if not (output / f"{leaf:03d}.tsv").exists()
                or (output / f"{leaf:03d}.tsv").stat().st_size <= 1]
        if not todo:
            return
        scratch = Path(temporary)
        binary = scratch / "vision_ocr"
        subprocess.run(["swiftc", "-O", str(HELPER_SRC), "-o", str(binary)], check=True)
        for start in range(0, len(todo), BATCH_SIZE):
            batch = todo[start:start + BATCH_SIZE]
            for leaf, rows in read_batch(binary, images, names, batch, scratch).items():
                destination = output / f"{leaf:03d}.tsv"
                staging = output / f".{leaf:03d}.tsv"
                staging.write_text("\n".join(rows) + "\n", encoding="utf-8")
                staging.replace(destination)
                if main_scan:
                    (OUT / "ia" / f"{leaf:03d}.txt").write_text(ia[leaf], encoding="utf-8")
                    (OUT / "vision" / f"{leaf:03d}.txt").write_text(
                        "\n".join(line.split("\t", 1)[-1] for line in rows) + "\n", encoding="utf-8")
            print(f"{args.copy}: {start + len(batch)}/{len(todo)} missing readings filled", flush=True)


if __name__ == "__main__":
    main()
