#!/usr/bin/env python3
"""Render preview images of a built luach, for showing the thing on the website.

    python3 preview.py 5787 out/dir

Produces, from the year's PDF:

    page1.jpg / page2.jpg     whole pages, JPEG fallback
    page1-<w>.webp  ...       the same at several widths, WebP
    detail.jpg / -<w>.webp    a zoomed crop of the דוגמה row — a whole page is
                              far too dense to read at any size a browser shows
                              it, and the detail is what proves a cell legible
    og.jpg                    1200x630 social card, for link previews

WebP plus srcset matters here beyond page weight: the hero is the LCP element,
and LCP is both a ranking signal and a drag on crawl budget when it is slow.

Used by export_static.py at build time and by app.py on demand.
"""
import io
import os
import sys

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont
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

OG_SIZE = (1200, 630)
INK = (37, 59, 51)
PAPER = (242, 239, 228)
BRASS = (136, 112, 59)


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


def _og_card(page1, out_dir, hebyear):
    """Compose the year-specific social card with its printed title and grid.

    Link previews are worth real traffic, and traffic is how a brand-new page
    gets discovered and linked to in the first place.
    """
    card = Image.new('RGB', OG_SIZE, PAPER)
    d = ImageDraw.Draw(card)

    # the luach itself, bled off the bottom so it reads as a real object
    shot_w = 940
    shot = page1.resize((shot_w, round(page1.height * shot_w / page1.width)),
                        Image.LANCZOS)
    card.paste(shot, ((OG_SIZE[0] - shot_w) // 2, 300))

    reg = os.path.join(HERE, 'fonts', 'FrankRuhlLibre-Regular.ttf')
    bold = os.path.join(HERE, 'fonts', 'FrankRuhlLibre-Bold.ttf')
    try:
        # centred() supplies visual-order Hebrew. Keep Pillow from applying
        # bidi a second time on hosts where its RAQM engine is available.
        f_title = ImageFont.truetype(bold, 104, layout_engine=ImageFont.Layout.BASIC)
        f_sub = ImageFont.truetype(reg, 34, layout_engine=ImageFont.Layout.BASIC)
        f_yr = ImageFont.truetype(reg, 25, layout_engine=ImageFont.Layout.BASIC)
    except Exception:
        f_title = f_sub = f_yr = ImageFont.load_default()

    def centred(text, font, y, fill):
        # Hebrew must go through the bidi algorithm before it is drawn, exactly
        # as in build.py — PIL will not reorder it.
        t = get_display(text)
        w = d.textlength(t, font=font)
        d.text(((OG_SIZE[0] - w) / 2, y), t, font=font, fill=fill)

    centred(f'שנת {hebyear}', f_yr, 46, INK)
    centred('לוח טהרה', f_title, 84, INK)
    centred('שנה שלמה על גליון אחד', f_sub, 216, INK)

    with Image.open(os.path.join(HERE, 'static', 'pomegranate.webp')) as art:
        art = art.convert('RGBA')
        art.thumbnail((190, 150), Image.LANCZOS)
        card.paste(art, (105, 88), art)
    d.rectangle([8, 8, OG_SIZE[0] - 9, OG_SIZE[1] - 9], outline=BRASS, width=2)

    p = os.path.join(out_dir, 'og.jpg')
    card.save(p, 'JPEG', quality=90, optimize=True, progressive=True)
    return p


def render(pdf_path, out_dir, hebyear=''):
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

    W, H = big.size
    l, t, r, b = DETAIL_BOX
    crop = big.crop((int(W * l), int(H * t), int(W * r), int(H * b)))
    written['detail'] = _save_set(crop, out_dir, 'detail')

    written['og'] = [_og_card(pages['page1'], out_dir, hebyear)]
    return written


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    hy = sys.argv[3] if len(sys.argv) > 3 else ''
    for name, paths in render(sys.argv[1], sys.argv[2], hy).items():
        total = sum(os.path.getsize(p) for p in paths)
        print(f"  {name:8} {len(paths)} files  {total // 1024:5d} KB")


if __name__ == '__main__':
    main()
