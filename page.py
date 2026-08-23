"""Rendering the public page.

Shared by app.py (the live service) and export_static.py (the static export),
so the two can never show different content.  Deliberately free of any web
framework import — the static export must work with only the core requirements.
"""
import io
import os
from html import escape

from hebyear import heb_year, current_year

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, 'templates', 'index.html')

QUESTIONS_TEL = "+32 491 28 03 50"

# How many years the picker offers, relative to current_year().
YEAR_SPAN = (-1, 3)

# ---------------------------------------------------------------------------
# Haskamos.  EMPTY ON PURPOSE.
#
# A haskama is a real endorsement by a named Rav.  On a taharas hamishpacha
# luach that women actually rely on, an invented one would misrepresent him, so
# nothing goes in this list until a Rav has genuinely seen the luach and agreed
# to be named.  While it is empty the page says so plainly, which is honest;
# fill it in and the section renders itself.  'words' is optional.
#
#   HASKAMOS = [
#       {'name': 'הרב פלוני בן פלוני שליט״א',
#        'role': 'רב דקהל ..., אנטווערפן',
#        'words': 'ראיתי את הלוח ומצאתיו ...'},
#   ]
HASKAMOS = []


def haskamos_html():
    if not HASKAMOS:
        return ('<div class="hask">'
                '<p class="ph">מקום להסכמות רבנים — יתווסף אי״ה.</p>'
                '<p class="ph-en">Haskamos to be added.</p>'
                '</div>')

    out = ['<div class="hask-list">']
    for h in HASKAMOS:
        out.append('<div class="hask-item">')
        out.append(f'<b>{escape(h["name"])}</b>')
        if h.get('role'):
            out.append(f'<span class="role">{escape(h["role"])}</span>')
        if h.get('words'):
            out.append(f'<div class="words">{escape(h["words"])}</div>')
        out.append('</div>')
    out.append('</div>')
    return "".join(out)


def offered_years(cur=None):
    cur = cur or current_year()
    return list(range(cur + YEAR_SPAN[0], cur + YEAR_SPAN[1] + 1))


def render(*, fonts, previews, pdf_url, poster_url, cur=None):
    """Fill the template.

    fonts       url prefix for the font files, no trailing slash
    previews    url prefix for the preview images, no trailing slash
    pdf_url     url pattern for the calendar, with a {y} placeholder
    poster_url  same, for the poster
    """
    cur = cur or current_year()
    opts = "\n".join(
        f'<option value="{y}"{" selected" if y == cur else ""}>'
        f'{heb_year(y)} &nbsp;·&nbsp; {y}</option>'
        for y in offered_years(cur))

    # Read per call, so template edits show up without restarting the server.
    with io.open(TEMPLATE, encoding='utf-8') as f:
        page = f.read()

    return (page
            .replace("{{OPTIONS}}", opts)
            .replace("{{YEAR}}", str(cur))
            .replace("{{HEBYEAR}}", heb_year(cur))
            .replace("{{HASKAMOS}}", haskamos_html())
            .replace("{{FONTS}}", fonts)
            .replace("{{PREVIEWS}}", previews)
            .replace("{{PDF_HREF}}", pdf_url.replace("{y}", str(cur)))
            .replace("{{POSTER_HREF}}", poster_url.replace("{y}", str(cur)))
            .replace("{{PDF_URL}}", pdf_url)
            .replace("{{POSTER_URL}}", poster_url)
            .replace("{{TEL_HREF}}", QUESTIONS_TEL.replace(" ", ""))
            .replace("{{TEL}}", QUESTIONS_TEL))
