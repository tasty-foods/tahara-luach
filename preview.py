#!/usr/bin/env python3
"""Render preview images of a built luach, for showing the thing on the website.

    python3 preview.py 5787 out/dir

Produces, from the year's PDF:

    page1.png    the grid, whole page
    page2.png    the instructions, whole page
    detail.png   a zoomed crop of the דוגמה row — the full page is far too dense
                 to read at any size a browser will show it, so the detail is
                 what actually demonstrates that a cell is legible.

Used by export_static.py at build time and by app.py on demand.
"""
import io
import os
import sys

import pypdfium2 as pdfium

# Wide enough to stay crisp on a 2x display at the size the page shows it.
FULL_SCALE = 2.4
DETAIL_SCALE = 6.0

# Fraction of page 1 to crop for the detail shot: the sample row, right-hand end,
# where the dugma marks, the parsha and the dates all appear together.
DETAIL_BOX = (0.60, 0.040, 0.995, 0.107)


def render(pdf_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    written = {}

    # Must be closed explicitly: pdfium holds the file open, and on Windows that
    # blocks whoever tries to delete the PDF afterwards — which the static export
    # does to its scratch directory on the very next run.
    doc = pdfium.PdfDocument(pdf_path)
    try:
        for i, name in ((0, 'page1'), (1, 'page2')):
            img = doc[i].render(scale=FULL_SCALE).to_pil().convert('RGB')
            p = os.path.join(out_dir, f'{name}.jpg')
            # JPEG at high quality: a PNG of the grid runs several MB, and at 92
            # the hairlines survive without visible artefacts.
            img.save(p, 'JPEG', quality=92, optimize=True, progressive=True)
            written[name] = p

        big = doc[0].render(scale=DETAIL_SCALE).to_pil().convert('RGB')
    finally:
        doc.close()

    W, H = big.size
    l, t, r, b = DETAIL_BOX
    crop = big.crop((int(W * l), int(H * t), int(W * r), int(H * b)))
    p = os.path.join(out_dir, 'detail.jpg')
    crop.save(p, 'JPEG', quality=94, optimize=True, progressive=True)
    written['detail'] = p

    return written


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    written = render(sys.argv[1], sys.argv[2])
    for name, p in written.items():
        print(f"  {name:8} {os.path.getsize(p)//1024:5d} KB   {p}")


if __name__ == '__main__':
    main()
