#!/usr/bin/env python3
"""Build a fully static copy of the site into ./dist/ — no server needed.

    python3 export_static.py                 # the years the picker offers
    python3 export_static.py 5786 5795       # an explicit range

Every year's PDFs are generated up front and written next to the page, so the
result is plain files that work on any static host — Google Sites, GitHub Pages,
Netlify, a plain web server, or even a USB stick opened with a browser.

    dist/
      index.html
      fonts/
      luach/Luach_Tahara_5787.pdf
      luach/Luach_Tahara_5787_poster.pdf
      diagrams/*.svg          the two diagrams, for pasting into a page builder

Google Sites cannot run Python, so it can never generate a PDF on demand.  This
is what makes the luach hostable there: upload the PDFs, link to them.
"""
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys

import page
import preview
import qr
from hebyear import heb_year, current_year

# the progress lines carry Hebrew year names, which a cp1252 console cannot encode
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.environ.get('DIST_DIR', os.path.join(HERE, 'dist'))
WORK = os.path.join(DIST, '_build')          # raw build output, removed at the end


def run(script, year):
    r = subprocess.run([sys.executable, os.path.join(HERE, script), str(year)],
                       cwd=HERE, env={**os.environ, 'OUT_DIR': WORK},
                       capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        sys.exit(f"{script} failed for {year}:\n{r.stderr.strip()}")


def build_year(year, out_dir):
    """Generate both PDFs for one year and copy them in under public names."""
    run('build.py', year)
    run('tile.py', year)
    pairs = [
        (f'Tahara_Calendar_{year}.pdf',                f'Luach_Tahara_{year}.pdf'),
        (f'Tahara_Calendar_{year}_poster_4xA4.pdf',    f'Luach_Tahara_{year}_poster.pdf'),
    ]
    sizes = []
    for src, dst in pairs:
        shutil.copyfile(os.path.join(WORK, src), os.path.join(out_dir, dst))
        sizes.append(os.path.getsize(os.path.join(out_dir, dst)))
    return sizes


def export_diagrams(html, out_dir):
    """Pull the inline <svg> diagrams out as standalone files.

    A page builder like Google Sites will not take our HTML, but it will happily
    insert an image — so ship the diagrams in a form that can be uploaded.
    """
    # Only figures carrying data-export — the favicon in <head> is also an <svg>,
    # and the attribute names the file so adding a diagram cannot mis-name it.
    figures = re.findall(r'<figure\b[^>]*\bdata-export="([^"]+)"[^>]*>(.*?)</figure>',
                         html, re.S)
    pairs = [(m.group(0), f'{name}.svg') for name, body in figures
             for m in [re.search(r'<svg\b.*?</svg>', body, re.S)] if m]
    written = []
    for svg, name in pairs:
        # standalone files need the namespace and their own size
        if 'xmlns=' not in svg:
            svg = svg.replace('<svg', '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        svg = svg.replace('<svg', '<svg width="900" style="direction:ltr"', 1)
        with io.open(os.path.join(out_dir, name), 'w', encoding='utf-8') as f:
            f.write(svg)
        written.append(name)
    return written


def main():
    # Stamped once here rather than read inside page.sitemap(), which stays
    # deterministic so two builds of the same content compare equal.
    lastmod = datetime.date.today().isoformat()

    cur = current_year()
    if len(sys.argv) > 2:
        years = list(range(int(sys.argv[1]), int(sys.argv[2]) + 1))
    else:
        years = page.offered_years(cur)

    if not years:
        sys.exit("The end year must be at least the start year.")
    if cur not in years:
        sys.exit(f"The year the picker defaults to ({cur}) is not in {years[0]}-{years[-1]}.")

    # Empty the contents rather than removing DIST itself: on Windows, anything
    # holding it as a working directory (a shell, a server) blocks the rmdir.
    if os.path.isdir(DIST):
        for name in os.listdir(DIST):
            p = os.path.join(DIST, name)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    for d in ('luach', 'fonts', 'diagrams', 'preview', '_build'):
        os.makedirs(os.path.join(DIST, d), exist_ok=True)

    print(f"Building {len(years)} years into {DIST}\n")
    total = 0
    for y in years:
        cal, pos = build_year(y, os.path.join(DIST, 'luach'))
        total += cal + pos
        print(f"  {y}  {heb_year(y):>6}   calendar {cal//1024:>4} KB   poster {pos//1024:>5} KB")

    # A full preview set (page1/page2/detail/og) per offered year, not just the
    # current one — a /5786/ page has to show 5786's actual screenshot, not the
    # current year's, or the "here's the luach" pitch on that page would be
    # visibly wrong (the year is printed right in the header of the image).
    print()
    for y in years:
        shots = preview.render(os.path.join(WORK, f'Tahara_Calendar_{y}.pdf'),
                               os.path.join(DIST, 'preview', str(y)), heb_year(y), year=y)
        size = sum(os.path.getsize(p) for ps in shots.values() for p in ps)
        print(f"  preview/{y}   {size // 1024} KB")

    # The code always points at the site root, and the root always resolves to
    # whichever year is current — so one code, printed once, never goes stale.
    qr_path = qr.render(page.SITE_URL + '/', os.path.join(DIST, 'qr.png'))
    print(f"  qr.png        {os.path.getsize(qr_path)} bytes")

    # Every offered year gets its own pages, not just the current one. The
    # current year keeps the clean root paths ('/', '/en/'); every other year
    # gets its own (page._path_for gives '/5786/', '/5786/en/', ...) — a real,
    # distinct landing page per year, each with its own canonical and its own
    # year-specific screenshot, for whoever searches for that exact year.
    #
    # The English page is not decoration either: most of this audience
    # searches in English or transliteration ("taharas hamishpacha calendar"),
    # and an all-Hebrew page gives Google almost nothing to match on.
    print()
    html = None
    for y in years:
        for lang, meta in page.LANGS.items():
            rel = page._path_for(y, lang, cur).strip('/')   # '' | 'en' | '5786' | '5786/en'
            out_dir = os.path.join(DIST, rel) if rel else DIST
            os.makedirs(out_dir, exist_ok=True)
            depth = ('../' * len(rel.split('/'))) if rel else ''

            rendered = page.render(fonts=f"{depth}fonts",
                                   previews=f"{depth}preview/{y}",
                                   pdf_url=depth + "luach/Luach_Tahara_{y}.pdf",
                                   poster_url=depth + "luach/Luach_Tahara_{y}_poster.pdf",
                                   lang=lang, cur=y, root=depth, default_year=cur, years=years)
            with io.open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(rendered)
            print(f"  /{rel}/  {len(rendered)//1024:3d} KB  ({lang}, {y})")
            if y == cur and lang == 'he':
                html = rendered
            if y == cur:
                # Printed or shared links can identify a year even while its
                # canonical page occupies the homepage for this edition.
                alias_dir = os.path.join(DIST, str(y), rel)
                os.makedirs(alias_dir, exist_ok=True)
                target = os.path.relpath(os.path.join(out_dir, 'index.html'), alias_dir).replace(os.sep, '/')
                title = 'לוח טהרה' if lang == 'he' else 'Tahara Calendar'
                with io.open(os.path.join(alias_dir, 'index.html'), 'w', encoding='utf-8') as f:
                    f.write(f'<!doctype html><html lang="{lang}"><meta charset="utf-8">'
                            f'<title>{title} {y}</title><link rel="canonical" href="{page.SITE_URL}{meta["path"]}">'
                            f'<meta http-equiv="refresh" content="0;url={target}">'
                            f'<a href="{target}">{title} {y}</a></html>')

    # Yiddish: drafted, but deliberately NOT wired into LANGS/sitemap/robots/nav
    # (see page.ALL_TEMPLATES) — unreviewed text, reachable only by a direct
    # link, for a native speaker to check before it goes anywhere real.
    yi_dir = os.path.join(DIST, 'yi-draft')
    os.makedirs(yi_dir, exist_ok=True)
    yi_rendered = page.render(fonts="../fonts",
                              previews=f"../preview/{cur}",
                              pdf_url="../luach/Luach_Tahara_{y}.pdf",
                              poster_url="../luach/Luach_Tahara_{y}_poster.pdf",
                              lang='yi', cur=cur, root='../', default_year=cur, years=years)
    with io.open(os.path.join(yi_dir, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(yi_rendered)
    print(f"\n  /yi-draft/  {len(yi_rendered)//1024} KB  "
          f"(DRAFT — not linked, not indexed, needs a native reviewer)")

    with io.open(os.path.join(DIST, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write(page.sitemap(lastmod, cur, years))
    with io.open(os.path.join(DIST, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(page.robots())
    with io.open(os.path.join(DIST, 'llms.txt'), 'w', encoding='utf-8') as f:
        f.write(page.llms_txt(cur, years))

    # IndexNow proves ownership by serving the key back at <key>.txt.
    with io.open(os.path.join(DIST, f'{page.INDEXNOW_KEY}.txt'), 'w') as f:
        f.write(page.INDEXNOW_KEY)
    # ...and the deploy workflow posts this file as-is once the site is live, so
    # the list of pages it announces is this build's own, not a copy in YAML.
    with io.open(os.path.join(DIST, 'indexnow.json'), 'w', encoding='utf-8') as f:
        json.dump(page.indexnow_payload(cur, years), f, indent=1)

    # WOFF2 is what browsers actually fetch; the TTFs are the @font-face fallback.
    web_fonts = [f'FrankRuhlLibre-{w}.{ext}' for w in ('Regular', 'Bold')
                 for ext in ('woff2', 'ttf')]
    web_fonts.extend(['Alegreya-Latin.woff2', 'OFL-Alegreya.txt', 'OFL.txt'])
    for name in web_fonts:
        shutil.copyfile(os.path.join(HERE, 'fonts', name),
                        os.path.join(DIST, 'fonts', name))

    shutil.copytree(os.path.join(HERE, 'static'), os.path.join(DIST, 'static'))
    diagrams = export_diagrams(html, os.path.join(DIST, 'diagrams'))

    # GitHub Pages runs Jekyll over an uploaded site unless told not to, which
    # would drop any file or folder whose name begins with an underscore.
    io.open(os.path.join(DIST, '.nojekyll'), 'w').close()

    # Custom domain for GitHub Pages. dist/ is wiped and rebuilt on every run
    # (see above), so this has to be written here rather than committed as a
    # static file, or the domain mapping would vanish on the next deploy.
    custom_domain = os.environ.get('CUSTOM_DOMAIN', 'hluach.org')
    if custom_domain:
        io.open(os.path.join(DIST, 'CNAME'), 'w').write(custom_domain + '\n')

    shutil.rmtree(WORK)

    total += os.path.getsize(os.path.join(DIST, 'index.html'))
    print(f"\n  index.html + {len(diagrams)} diagrams ({', '.join(diagrams)})")
    print(f"  fonts/ {len(web_fonts)} files")
    print(f"\nWrote {DIST} — {total/1024/1024:.1f} MB total, defaults to {cur}.")
    print("Static: open dist/index.html, or upload the folder to any host.")


if __name__ == '__main__':
    main()
