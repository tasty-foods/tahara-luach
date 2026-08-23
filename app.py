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
import os
import subprocess
import sys
import threading

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pyluach import dates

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


def current_year():
    """The year to offer by default.

    The luach opens with Elul of the previous year, so once Elul arrives the
    year people actually want is the next one.
    """
    today = dates.HebrewDate.today()
    return today.year + 1 if today.month == 6 else today.year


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


@app.get("/", response_class=HTMLResponse)
def index():
    cur = current_year()
    years = range(cur - 1, cur + 4)
    opts = "\n".join(
        f'<option value="{y}"{" selected" if y == cur else ""}>'
        f'{heb_year(y)} &nbsp;·&nbsp; {y}</option>'
        for y in years)
    return PAGE.replace("{{OPTIONS}}", opts).replace("{{YEAR}}", str(cur))


PAGE = """<!doctype html>
<html lang="he" dir="rtl">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>לוח טהרה</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='5' fill='%235A6B7C'/><rect x='6' y='7' width='20' height='9' rx='2' fill='%23EDEFF2'/><rect x='6' y='16' width='20' height='9' rx='2' fill='%23fff'/></svg>">
<style>
  @font-face { font-family:'FrankRuhl'; src:url('/fonts/FrankRuhlLibre-Regular.ttf');
               font-weight:400; font-display:swap; }
  @font-face { font-family:'FrankRuhl'; src:url('/fonts/FrankRuhlLibre-Bold.ttf');
               font-weight:700; font-display:swap; }
  :root { --ink:#2F3942; --navy:#1A237E; --slate:#5A6B7C; --line:#C2C7CD;
          --paper:#FBFAF7; --tan:#F2E8D6; --sample:#FFF9DA; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--paper); color:var(--ink);
         font-family:'FrankRuhl', 'Frank Ruhl Libre', Georgia, serif;
         display:flex; flex-direction:column; min-height:100vh; }
  header { background:var(--slate); color:#fff; padding:14px 22px;
           display:flex; justify-content:space-between; align-items:baseline; }
  header b { font-size:22px; font-weight:700; }
  header span { font-family:system-ui, sans-serif; font-size:12px;
                letter-spacing:.14em; opacity:.85; }
  main { flex:1; max-width:660px; margin:0 auto; padding:34px 22px 50px; width:100%; }
  h1 { font-size:30px; margin:0 0 6px; color:var(--navy); font-weight:700; }
  .lede { margin:0 0 26px; line-height:1.75; font-size:16px; }
  .en { direction:ltr; text-align:left; font-family:system-ui, sans-serif;
        font-size:13px; color:#5c666f; line-height:1.6; }
  .card { background:#fff; border:1px solid var(--line); border-radius:8px;
          padding:20px 22px; margin-bottom:22px; }
  label { display:block; font-size:14px; margin-bottom:8px; color:var(--slate); }
  select { font-family:inherit; font-size:20px; padding:9px 12px; width:100%;
           border:1px solid var(--line); border-radius:6px; background:#fff;
           color:var(--ink); }
  .btns { display:flex; gap:11px; margin-top:16px; flex-wrap:wrap; }
  a.btn { flex:1 1 200px; text-align:center; text-decoration:none; padding:13px 16px;
          border-radius:6px; font-size:16px; border:1px solid var(--navy);
          background:var(--navy); color:#fff; }
  a.btn.alt { background:#fff; color:var(--navy); }
  a.btn:hover { opacity:.88; }
  .note { background:var(--sample); border:1px solid #E0C97F; border-radius:8px;
          padding:15px 18px; font-size:14.5px; line-height:1.7; margin-bottom:22px; }
  .note b { color:#A04000; }
  footer { border-top:1px solid var(--line); padding:16px 22px; font-size:12.5px;
           color:#6b747c; text-align:center; }
</style>

<header>
  <b>לוח טהרה</b>
  <span>TAHARA CALENDAR</span>
</header>

<main>
  <h1>בחר שנה</h1>
  <p class="lede">
    לוח טהרה להדפסה — שני עמודים: עמוד הלוח לרישום ביד, ועמוד הוראות בלשון הקודש ובאנגלית.
    הלוח מתחיל מחודש אלול של השנה הקודמת, כדי שאפשר להתחיל בו עוד קודם ראש השנה.
  </p>

  <div class="card">
    <label for="y">שנה</label>
    <select id="y" onchange="upd()">
      {{OPTIONS}}
    </select>
    <div class="btns">
      <a class="btn"     id="pdf"    href="/luach/{{YEAR}}.pdf">הורד את הלוח &nbsp;(A4)</a>
      <a class="btn alt" id="poster" href="/luach/{{YEAR}}/poster.pdf">כרזה גדולה &nbsp;(<bdi>4×A4</bdi>)</a>
    </div>
    <p class="en" style="margin:14px 0 0">
      Two-page A4 calendar, or the same grid enlarged across four A4 sheets to tape
      together into an A2 wall poster.
    </p>
  </div>

  <div class="note">
    <b>להדפסה:</b> A4 &nbsp;·&nbsp; לרוחב &nbsp;·&nbsp; בגודל מלא (100%, לא "התאם לעמוד")
    &nbsp;·&nbsp; צד אחד.
    <div class="en" style="margin-top:8px">
      <b>Print:</b> A4 · Landscape · Actual size (100%, <i>not</i> fit-to-page) · single-sided.
    </div>
  </div>

  <p class="lede" style="font-size:14.5px">
    בכל ספק או דבר שאינו ברור — נכון לשאול אצל רב מורה הוראה.
  </p>
</main>

<footer>
  מופץ לזכות הרבים &nbsp;·&nbsp; לעילוי נשמת הרה״צ ר׳ דוד בן הרה״ג ר׳ שמעון זצ״ל
</footer>

<script>
  function upd() {
    var y = document.getElementById('y').value;
    document.getElementById('pdf').href    = '/luach/' + y + '.pdf';
    document.getElementById('poster').href = '/luach/' + y + '/poster.pdf';
  }
  upd();
</script>
</html>
"""
