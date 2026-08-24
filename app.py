#!/usr/bin/env python3
"""Web front end for the luach: pick a year, get the PDF.

    pip install -r requirements.txt -r requirements-web.txt
    uvicorn app:app --reload          # http://127.0.0.1:8000

build.py and tile.py are run as subprocesses rather than imported.  They are
scripts whose module-level constants derive from a module-level YEAR, so
importing them would mean either a global rebuild or a refactor of the layout
code; a subprocess keeps the PDF output byte-for-byte identical to the CLI and
isolates each year's build.  It costs one interpreter start per *uncached*
year, which the cache makes a non-issue.
"""
import datetime
import os
import re
import subprocess
import sys
import threading

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

import page
import preview
import qr
from hebyear import heb_year

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('CACHE_DIR', os.path.join(HERE, 'cache'))
os.makedirs(CACHE, exist_ok=True)

# Generous but bounded: pyluach is reliable well past either end, and this stops
# a crawler from filling the disk with PDFs nobody asked for.
MIN_YEAR, MAX_YEAR = 5700, 5900

_lock = threading.Lock()

app = FastAPI(title="Tahara Luach")
app.mount("/fonts", StaticFiles(directory=os.path.join(HERE, "fonts")), name="fonts")


def _check_year(year):
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise HTTPException(404, f"Year must be between {MIN_YEAR} and {MAX_YEAR}.")


def _run(script, year):
    r = subprocess.run([sys.executable, os.path.join(HERE, script), str(year)],
                       cwd=HERE, env={**os.environ, 'OUT_DIR': CACHE},
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise HTTPException(500, f"{script} failed for {year}: {r.stderr.strip()[-400:]}")


def calendar_pdf(year):
    """Path to the 2-page calendar, building it once and caching it."""
    path = os.path.join(CACHE, f'Tahara_Calendar_{year}.pdf')
    if not os.path.exists(path):
        with _lock:
            if not os.path.exists(path):        # another request may have built it
                _run('build.py', year)
    return path


def poster_pdf(year):
    """Path to the 4xA4 poster; needs the calendar to exist first."""
    path = os.path.join(CACHE, f'Tahara_Calendar_{year}_poster_4xA4.pdf')
    if not os.path.exists(path):
        calendar_pdf(year)
        with _lock:
            if not os.path.exists(path):
                _run('tile.py', year)
    return path


@app.get("/luach/{year}.pdf")
def get_calendar(year: int):
    _check_year(year)
    return FileResponse(calendar_pdf(year), media_type="application/pdf",
                        filename=f"Luach_Tahara_{heb_year(year)}_{year}.pdf")


@app.get("/luach/{year}/poster.pdf")
def get_poster(year: int):
    _check_year(year)
    return FileResponse(poster_pdf(year), media_type="application/pdf",
                        filename=f"Luach_Tahara_{heb_year(year)}_{year}_poster.pdf")


# page1.jpg, page1-1200.webp, detail-900.webp, og.jpg, ... — the whole set is
# rendered in one pass, so any miss builds all of them and then serves.
_PREVIEW_RE = re.compile(r'^(page1|page2|detail|og)(-\d{3,4})?\.(jpg|webp)$')


@app.get("/preview/{year}/{name}")
def get_preview(year: int, name: str):
    """Preview images of one year's luach, rendered once and cached.

    Namespaced by year to match the static export's dist/preview/{year}/
    layout — page.render()'s og:image and structured data assume that exact
    shape regardless of which build produced the page.
    """
    _check_year(year)
    if not _PREVIEW_RE.match(name):
        raise HTTPException(404, "No such preview.")

    out_dir = os.path.join(CACHE, 'preview', str(year))
    path = os.path.join(out_dir, name)
    if not os.path.exists(path):
        with _lock:
            if not os.path.exists(path):
                preview.render(calendar_pdf(year), out_dir, heb_year(year))
    if not os.path.exists(path):
        raise HTTPException(404, "No such preview.")

    kind = "image/webp" if name.endswith('.webp') else "image/jpeg"
    return FileResponse(path, media_type=kind,
                        headers={"Cache-Control": "public, max-age=86400"})


@app.get("/qr.png")
def get_qr():
    """The QR code, rendered once and cached. Always points at the site root."""
    path = os.path.join(CACHE, 'qr.png')
    if not os.path.exists(path):
        with _lock:
            if not os.path.exists(path):
                qr.render(page.SITE_URL + '/', path)
    return FileResponse(path, media_type="image/png",
                        headers={"Cache-Control": "public, max-age=86400"})


def _render(lang):
    cur = page.current_year()
    return page.render(fonts="/fonts",
                       previews=f"/preview/{cur}",
                       pdf_url="/luach/{y}.pdf",
                       poster_url="/luach/{y}/poster.pdf",
                       lang=lang, root="/")


@app.get("/", response_class=HTMLResponse)
def index():
    return _render('he')


@app.get("/en/", response_class=HTMLResponse)
@app.get("/en", response_class=HTMLResponse)
def index_en():
    return _render('en')


@app.get("/sitemap.xml")
def sitemap():
    stamp = datetime.date.today().isoformat()
    return Response(page.sitemap(stamp), media_type="application/xml")


@app.get("/robots.txt")
def robots():
    return Response(page.robots(), media_type="text/plain")


@app.get("/llms.txt")
def llms_txt():
    return Response(page.llms_txt(), media_type="text/plain")
