"""Rebuild the optional website demonstration with Pillow, pyluach and ffmpeg.

Run from any directory with `python scripts/build_demo.py`. The published site
serves the finished MP4 and poster without running this script.
"""
from functools import lru_cache
from pathlib import Path
import subprocess

from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont
from pyluach.dates import HebrewDate


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'static'
WIDTH, HEIGHT = 960, 576
FPS, SECONDS = 16, 20
# Draw at twice the delivery resolution for smooth diagonal lines and lettering.
S = 2
PAPER, INK, MUTED = '#f7f4e9', '#263f34', '#4c5d50'
NIGHT, DAY, RULE, GOLD = '#d5ddcf', '#fffdf4', '#788473', '#927135'
LARGE = (112, 132, 470, 303)
ROWS = ((5786, 6, 'Elul', 'אלול', 96), (5787, 7, 'Tishrei', 'תשרי', 284))
DAYS = {7: 'ז', 8: 'ח', 9: 'ט'}


def ease(value):
    value = max(0, min(1, value))
    return value * value * (3 - 2 * value)


@lru_cache(None)
def font(size, hebrew, bold):
    family = 'FrankRuhlLibre' if hebrew else 'DejaVuSans'
    if hebrew:
        family += '-Bold' if bold else '-Regular'
    elif bold:
        family += '-Bold'
    return ImageFont.truetype(str(ROOT / 'fonts' / (family + '.ttf')), size * S,
                              layout_engine=ImageFont.Layout.BASIC)


def xy(*values):
    return tuple(round(v * S) for v in values)


def label(draw, x, y, text, size, *, he=False, bold=False, color=INK, anchor='lm'):
    draw.text(xy(x, y), get_display(text) if he else text,
              font=font(round(size), he, bold), anchor=anchor, fill=color)


def cell_bounds(day, row):
    return (80 + (9 - day) * 178, ROWS[row][4], 170, 135)


def cell(image, bounds, date, *, focus=False, mark='', reveal=1):
    x, y, w, h = bounds
    draw = ImageDraw.Draw(image)
    draw.rectangle(xy(x, y, x+w, y+h), fill=DAY)
    # Screen coordinates increase downwards. These are the same 32% / 68%
    # endpoints as the printed PDF, which uses a bottom-left origin.
    draw.polygon([xy(x,y), xy(x+w,y), xy(x+w,y+.32*h), xy(x,y+.68*h)], fill=NIGHT)
    draw.line([xy(x,y+.68*h), xy(x+w,y+.32*h)], fill=RULE, width=2*S)
    draw.rectangle(xy(x, y, x+w, y+h), outline=INK if focus else RULE,
                   width=(3 if focus else 1)*S)
    civil = date.to_pydate()
    weekday = ('MON','TUE','WED','THU','FRI','SAT','SUN')[civil.weekday()]
    label(draw, x+w*.07, y+h*.13, weekday, w*.09, color=MUTED)
    label(draw, x+w*.94, y+h*.13, civil.strftime('%d/%m'), w*.087, color=MUTED, anchor='rm')
    label(draw, x+w*.08, y+h*.86, DAYS[date.day], w*.21, he=True, color=MUTED)
    if mark and reveal > 0:
        # Reveal the mark right-to-left as it is written.
        layer = Image.new('RGBA', image.size)
        label(ImageDraw.Draw(layer), x+w*.36, y+h*.34, mark, w*.32,
              he=True, bold=True, anchor='mm')
        region = layer.getbbox()
        if region:
            l,t,r,b = region
            region = (round(r - (r-l)*reveal), t, r, b)
            if region[0] < r:
                patch = layer.crop(region)
                image.paste(patch, region[:2], patch)


def closeup_labels(image):
    draw = ImageDraw.Draw(image)
    x,y,w,h = LARGE
    label(draw, x, 92, 'Elul 5786', 25)
    label(draw, x+w, 92, 'אלול תשפ״ו', 31, he=True, anchor='rm')
    for fraction, en, he in ((.22,'Night','לילה'),(.76,'Day','יום')):
        cy = y+h*fraction
        draw.line([xy(x+w+7,cy), xy(x+w+58,cy)], fill=GOLD, width=2*S)
        label(draw, x+w+70, cy-12, he, 34, he=True, bold=True)
        label(draw, x+w+70, cy+18, en, 20, color=MUTED)


def grid_context(image):
    draw = ImageDraw.Draw(image)
    for row,(year,month,en,he,y) in enumerate(ROWS):
        for day in (9,8,7):
            if not (row == 0 and day == 8):
                cell(image, cell_bounds(day, row), HebrewDate(year, month, day))
        label(draw, 650, y+48, he, 45, he=True, bold=True)
        label(draw, 650, y+90, f'{en} {year}', 23, color=MUTED)


def render(time):
    image = Image.new('RGB', (WIDTH*S,HEIGHT*S), PAPER)
    zoom = ease((time-7)/1.4)
    source = tuple(a+(b-a)*zoom for a,b in zip(LARGE, cell_bounds(8,0)))
    if zoom < 1:
        labels = image.copy()
        closeup_labels(labels)
        image = Image.blend(image, labels, 1-zoom)
    if time >= 8:
        background = image.copy()
        grid_context(background)
        image = Image.blend(image, background, ease((time-8)/.9))
    cell(image, source, HebrewDate(5786,6,8), focus=True, mark='ר׳', reveal=ease((time-4)/1))
    progress = ease((time-10)/2)
    if progress:
        draw = ImageDraw.Draw(image)
        x,y,w,h = cell_bounds(8,0)
        center = x+w/2
        top, bottom = y+h+6, ROWS[1][4]-9
        tip = top+(bottom-top)*progress
        draw.line([xy(center,top), xy(center,tip)], fill=GOLD, width=4*S)
        if progress>.2:
            draw.line([xy(center-9,tip-10), xy(center,tip), xy(center+9,tip-10)],
                      fill=GOLD, width=4*S)
    if time>=12:
        end = image.copy()
        cell(end, cell_bounds(8,1), HebrewDate(5787,7,8),
             focus=True, mark='ח׳', reveal=ease((time-13.1)/1))
        image = Image.blend(image, end, ease((time-12)/.7))
    return image.resize((WIDTH,HEIGHT), Image.Resampling.LANCZOS)


def main():
    assert HebrewDate(5787,7,8) - HebrewDate(5786,6,8) == 29
    STATIC.mkdir(exist_ok=True)
    render(18).save(STATIC / 'luach-demo.webp', quality=90, method=6)
    cmd = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo',
           '-pix_fmt','rgb24','-s',f'{WIDTH}x{HEIGHT}','-r',str(FPS),'-i','pipe:0',
           '-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','21','-preset','slow',
           '-movflags','+faststart',str(STATIC / 'luach-demo.mp4')]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for frame in range(FPS*SECONDS):
            encoder.stdin.write(render(frame/FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('ffmpeg failed to encode the demonstration')


if __name__ == '__main__':
    main()
