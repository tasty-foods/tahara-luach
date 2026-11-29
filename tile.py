#!/usr/bin/env python3
"""Split page 1 into a 2x2 poster on four A4 sheets (assembled size = A2),
with an overlap at the seams for taping.
Usage: python3 tile.py [YEAR]
"""
import os, sys
from pypdf import PdfReader, PdfWriter, Transformation, PageObject

YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else 5787
OUT_DIR = os.environ.get('OUT_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))
SRC  = os.path.join(OUT_DIR, f'Tahara_Calendar_{YEAR}.pdf')
OUT  = os.path.join(OUT_DIR, f'Tahara_Calendar_{YEAR}_poster_4xA4.pdf')

A4W, A4H = 842.0, 595.0
reader = PdfReader(SRC)
src = reader.pages[0]
ow, oh = float(src.mediabox.width), float(src.mediabox.height)

ov_y = 11.0
ov_x = ov_y * (ow / oh)
region_w = ow/2.0 + ov_x
region_h = oh/2.0 + ov_y
scale = A4W / region_w

tx_left, tx_right = 0.0, -(ow - region_w) * scale
ty_bot,  ty_top   = 0.0, -(oh - region_h) * scale
tiles = [("top-left", tx_left, ty_top), ("top-right", tx_right, ty_top),
         ("bottom-left", tx_left, ty_bot), ("bottom-right", tx_right, ty_bot)]

w = PdfWriter()
for _name, tx, ty in tiles:
    p = PageObject.create_blank_page(width=A4W, height=A4H)
    p.merge_transformed_page(src, Transformation().scale(scale, scale).translate(tx, ty))
    p.cropbox = p.mediabox
    w.add_page(p)

# Carry the calendar's document properties over (build.py sets them), so the
# poster does not go out as an untitled file either.
info = {k: str(v) for k, v in (reader.metadata or {}).items()
        if k in ('/Title', '/Author', '/Subject', '/Keywords')}
if '/Title' in info:
    info['/Title'] += ' — poster 4×A4'
w.add_metadata(info)
w.write(OUT)
print(f"Wrote {OUT} ({os.path.getsize(OUT)} bytes) — 4xA4, seam overlap "
      f"~{2*ov_x*scale/72*25.4:.0f}mm h / ~{2*ov_y*scale/72*25.4:.0f}mm v")
