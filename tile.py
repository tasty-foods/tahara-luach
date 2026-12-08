#!/usr/bin/env python3
"""Split page 1 into a 2x2 poster on four A4 sheets (assembled size = A2),
with an overlap at the seams for taping.
Usage: python3 tile.py [YEAR]
"""
import io
import os, sys
from bidi.algorithm import get_display
from pypdf import PdfReader, PdfWriter, Transformation, PageObject
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else 5787
OUT_DIR = os.environ.get('OUT_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))
SRC  = os.path.join(OUT_DIR, f'Tahara_Calendar_{YEAR}.pdf')
OUT  = os.path.join(OUT_DIR, f'Tahara_Calendar_{YEAR}_poster_4xA4.pdf')

reader = PdfReader(SRC)
src = reader.pages[0]
ow, oh = float(src.mediabox.width), float(src.mediabox.height)

ov_y = 11.0
ov_x = ov_y * (ow / oh)
region_w = ow/2.0 + ov_x
region_h = oh/2.0 + ov_y
scale = ow / region_w

tx_left, tx_right = 0.0, -(ow - region_w) * scale
ty_bot,  ty_top   = 0.0, -(oh - region_h) * scale
tiles = [(tx_left, ty_top), (tx_right, ty_top), (tx_left, ty_bot), (tx_right, ty_bot)]

# Put a map of the sheet positions in the outside print margin, away from
# the writing grid and the strips that overlap when the poster is assembled.
font_dir = os.environ.get('FONT_DIR', os.path.join(os.path.dirname(__file__), 'fonts'))
pdfmetrics.registerFont(TTFont('PosterHeb', os.path.join(font_dir, 'FrankRuhlLibre-Regular.ttf')))
label_buffer = io.BytesIO()
labels = canvas.Canvas(label_buffer, pagesize=(ow, oh))
for index in range(len(tiles)):
    y = oh - 22 if index < 2 else 15
    x = ow / 2 - 23
    labels.setFillGray(0.22)
    labels.setStrokeGray(0.32)
    labels.setLineWidth(0.5)
    for position in range(4):
        labels.rect(x + (position % 2) * 6.5, y + (1 - position // 2) * 4.5,
                    5, 3.2, stroke=1, fill=int(position == index))
    labels.setFont('Helvetica-Bold', 7.5)
    labels.drawString(x + 17, y + 1, f'{index + 1} / 4')
    labels.setFont('Helvetica', 7.5)
    labels.drawRightString(x - 10, y + 1, 'Overlap matching cells.')
    labels.setFont('PosterHeb', 8.5)
    labels.drawString(x + 46, y + 1, get_display('יש להניח את המשבצות החוזרות זו על גבי זו.'))
    labels.showPage()
labels.save()
label_pages = PdfReader(label_buffer).pages

w = PdfWriter()
w.pdf_header = '%PDF-1.7'
for index, (tx, ty) in enumerate(tiles):
    p = PageObject.create_blank_page(width=ow, height=oh)
    p.merge_transformed_page(src, Transformation().scale(scale, scale).translate(tx, ty))
    p.merge_page(label_pages[index])
    p.cropbox = p.mediabox
    w.add_page(p).compress_content_streams()

# Carry the calendar's document properties over (build.py sets them), so the
# poster does not go out as an untitled file either.
info = {k: str(v) for k, v in (reader.metadata or {}).items()
        if k in ('/Title', '/Author', '/Subject', '/Keywords')}
if '/Title' in info:
    info['/Title'] += ' — poster 4×A4'
w.add_metadata(info)
w.create_viewer_preferences()
w.viewer_preferences.print_scaling = '/None'
w.viewer_preferences.duplex = '/Simplex'
w.write(OUT)
print(f"Wrote {OUT} ({os.path.getsize(OUT)} bytes) — 4xA4, seam overlap "
      f"~{2*ov_x*scale/72*25.4:.0f}mm h / ~{2*ov_y*scale/72*25.4:.0f}mm v")
