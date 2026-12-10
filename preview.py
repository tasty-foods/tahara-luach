#!/usr/bin/env python3
"""Render preview images of a built luach, for showing the thing on the website.

    python3 preview.py out/Tahara_Calendar_5787.pdf out/preview 'תשפ״ז' 5787

Produces, from the year's PDF:

    page1.jpg / page2.jpg     whole pages, JPEG fallback
    page1-<w>.webp  ...       the same at several widths, WebP
    detail.jpg / -<w>.webp    a zoomed crop of the דוגמה row — a whole page is
                              far too dense to read at any size a browser shows
                              it, and the detail is what proves a cell legible
    desk-<w>.webp             the actual printed year on the illustrated desk
    og.jpg                    1200x630 social card, for link previews

WebP plus srcset matters here beyond page weight: the hero is the LCP element,
and LCP is both a ranking signal and a drag on crawl budget when it is slow.

Used by export_static.py at build time and by app.py on demand.
"""
import os
import sys

import pypdfium2 as pdfium
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps
from bidi.algorithm import get_display

HERE = os.path.dirname(os.path.abspath(__file__))

FULL_SCALE = 2.4
DETAIL_SCALE = 6.0

# Fraction of page 1 to crop for the detail shot: the sample row, right-hand end,
# where the dugma marks, the parsha and the dates all appear together.
# Start on the edge of day ten so the mobile close-up has no partial date.
DETAIL_BOX = (0.6195, 0.055, 0.983, 0.1245)

# Widths served through srcset. The largest is roughly what a 2x desktop needs.
WIDTHS = {'page1': (760, 1200, 1800), 'page2': (760, 1200), 'detail': (900, 1600)}

# Inverse perspective of the paper in the 1536 x 1024 desk illustration.
# Maps its four corners (160,162), (1310,61), (1378,805), (228,918)
# to the unit square so the same art can hold the genuine PDF for any year.
DESK_MAPPING = (
    0.000847687159, -0.000076246993, -0.123277933,
    0.000115168413,  0.001311323509, -0.230861354,
   -0.000013441817,  0.000002458343,
)

OG_SIZE = (1200, 630)
PLUM = '#642e47'
PAPER = '#f5ebf0'


def _save_set(img, out_dir, name):
    """Write the JPEG fallback plus the WebP widths for one image."""
    written = []
    jpg = os.path.join(out_dir, f'{name}.jpg')
    img.save(jpg, 'JPEG', quality=88, optimize=True, progressive=True)
    written.append(jpg)

    for w in WIDTHS.get(name, ()):
        if w > img.width:
            continue
        h = round(img.height * w / img.width)
        p = os.path.join(out_dir, f'{name}-{w}.webp')
        img.resize((w, h), Image.LANCZOS).save(p, 'WEBP', quality=82, method=6)
        written.append(p)
    return written


def _illustrated_desk(page1):
    with Image.open(os.path.join(HERE, 'art', 'luach-desk.webp')) as original:
        desk = original.convert('RGB')

    w, h = page1.size
    scales = (w, w, w, h, h, h, 1, 1)
    mapping = tuple(value * scale for value, scale in zip(DESK_MAPPING, scales))
    ink = page1.transform(desk.size, Image.Transform.PERSPECTIVE, mapping,
                          resample=Image.Resampling.BICUBIC, fillcolor='white')
    # Paper white reveals the painted paper, including its grain and shadows.
    return ImageChops.multiply(desk, ink)


def _desk_previews(scene, out_dir):
    paths = []
    for width in (720, 1200):
        path = os.path.join(out_dir, f'desk-{width}.webp')
        scene.resize((width, width * 2 // 3), Image.Resampling.LANCZOS).save(
            path, 'WEBP', quality=85, method=6)
        paths.append(path)
    return paths


def _og_card(scene, out_dir, hebyear, year):
    """Give a shared link its selected print edition and a bilingual title."""
    card = Image.new('RGB', OG_SIZE, PAPER)
    art_width = 750
    card.paste(ImageOps.fit(scene, (art_width, card.height), Image.Resampling.LANCZOS))
    draw = ImageDraw.Draw(card)
    center = (art_width + card.width) // 2
    # The same local faces print the calendar. Supply visual-order Hebrew once
    # for identical lettering on hosts with and without RAQM.
    regular = os.path.join(HERE, 'fonts', 'FrankRuhlLibre-Regular.ttf')
    bold = os.path.join(HERE, 'fonts', 'FrankRuhlLibre-Bold.ttf')
    title = ImageFont.truetype(bold, 90, layout_engine=ImageFont.Layout.BASIC)
    subtitle = ImageFont.truetype(regular, 48, layout_engine=ImageFont.Layout.BASIC)
    edition_font = ImageFont.truetype(regular, 35, layout_engine=ImageFont.Layout.BASIC)
    edition = '  ·  '.join(str(label) for label in (year, get_display(hebyear)) if label)

    draw.text((center, 249), get_display('לוח טהרה'), font=title, fill=PLUM, anchor='mm')
    draw.text((center, 332), 'Tahara Luach', font=subtitle, fill=PLUM, anchor='mm')
    draw.text((center, 431), edition, font=edition_font, fill='#655960', anchor='mm')

    p = os.path.join(out_dir, 'og.jpg')
    card.save(p, 'JPEG', quality=90, optimize=True, progressive=True)
    return p


def render(pdf_path, out_dir, hebyear='', *, year=None):
    os.makedirs(out_dir, exist_ok=True)
    written = {}

    # Must be closed explicitly: pdfium holds the file open, and on Windows that
    # blocks whoever tries to delete the PDF afterwards — which the static export
    # does to its scratch directory on the very next run.
    doc = pdfium.PdfDocument(pdf_path)
    try:
        pages = {}
        for i, name in ((0, 'page1'), (1, 'page2')):
            pages[name] = doc[i].render(scale=FULL_SCALE).to_pil().convert('RGB')
        big = doc[0].render(scale=DETAIL_SCALE).to_pil().convert('RGB')
    finally:
        doc.close()

    for name, img in pages.items():
        written[name] = _save_set(img, out_dir, name)

    scene = _illustrated_desk(pages['page1'])
    written['desk'] = _desk_previews(scene, out_dir)

    W, H = big.size
    l, t, r, b = DETAIL_BOX
    crop = big.crop((int(W * l), int(H * t), int(W * r), int(H * b)))
    written['detail'] = _save_set(crop, out_dir, 'detail')

    written['og'] = [_og_card(scene, out_dir, hebyear, year)]
    return written


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    hy = sys.argv[3] if len(sys.argv) > 3 else ''
    year = int(sys.argv[4]) if len(sys.argv) > 4 else None
    for name, paths in render(sys.argv[1], sys.argv[2], hy, year=year).items():
        total = sum(os.path.getsize(p) for p in paths)
        print(f"  {name:8} {len(paths)} files  {total // 1024:5d} KB")


if __name__ == '__main__':
    main()
