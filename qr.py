#!/usr/bin/env python3
"""Generate the QR code that points at the live site, for print.

    python3 qr.py https://hluach.org/ out/qr.png

One code, always pointing at the site root rather than any specific year —
the root always redirects to whatever the current year's page is, so a flyer
printed once stays correct without ever being reprinted.

Used by export_static.py at build time and by app.py on demand.
"""
import os
import sys

import qrcode

# Matches the site's own palette (ink / bone) rather than plain black and
# white, so a code on a printed flyer still reads as the same brand.
INK = "#0F1319"
BONE = "#F5F1E8"

SIZE = 900  # px square, near enough; a QR pattern is flat colour, so a few KB


def render(url, out_path, size=SIZE):
    os.makedirs(os.path.dirname(out_path) or '.', exist_ok=True)
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=3)
    qr.add_data(url)
    qr.make(fit=True)
    # Draw every module as a whole number of pixels instead of drawing small and
    # resizing: a resize blurs each edge into dozens of in-between shades, which
    # is softer in print and made the file twenty times the size it should be.
    # The result is the nearest whole-module size at or under `size`.
    qr.box_size = max(1, size // (qr.modules_count + 2 * qr.border))
    img = qr.make_image(fill_color=INK, back_color=BONE).convert('RGB')
    img = img.quantize(colors=2)          # two flat colours -> a 1-bit palette
    img.save(out_path, 'PNG', optimize=True)
    return out_path


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    p = render(sys.argv[1], sys.argv[2])
    print(f"  {p}  {os.path.getsize(p)} bytes  -> {sys.argv[1]}")


if __name__ == '__main__':
    main()
