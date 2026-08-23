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
import io
import os
import re
import shutil
import subprocess
import sys

import page
import preview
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
    if len(sys.argv) > 2:
        years = list(range(int(sys.argv[1]), int(sys.argv[2]) + 1))
    else:
        years = page.offered_years()

    cur = current_year()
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

    # preview images of the year the page defaults to — the site shows the luach
    shots = preview.render(os.path.join(WORK, f'Tahara_Calendar_{cur}.pdf'),
                           os.path.join(DIST, 'preview'))
    print("\n  previews: " + ", ".join(
        f"{n} {os.path.getsize(p)//1024} KB" for n, p in shots.items()))

    # the page itself, with links pointing at the files we just wrote
    html = page.render(fonts="fonts",
                       previews="preview",
                       pdf_url="luach/Luach_Tahara_{y}.pdf",
                       poster_url="luach/Luach_Tahara_{y}_poster.pdf",
                       cur=cur)
    with io.open(os.path.join(DIST, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(html)

    for name in ('FrankRuhlLibre-Regular.ttf', 'FrankRuhlLibre-Bold.ttf'):
        shutil.copyfile(os.path.join(HERE, 'fonts', name),
                        os.path.join(DIST, 'fonts', name))

    diagrams = export_diagrams(html, os.path.join(DIST, 'diagrams'))

    # GitHub Pages runs Jekyll over an uploaded site unless told not to, which
    # would drop any file or folder whose name begins with an underscore.
    io.open(os.path.join(DIST, '.nojekyll'), 'w').close()

    shutil.rmtree(WORK)

    total += os.path.getsize(os.path.join(DIST, 'index.html'))
    print(f"\n  index.html + {len(diagrams)} diagrams ({', '.join(diagrams)})")
    print(f"  fonts/ 2 files")
    print(f"\nWrote {DIST} — {total/1024/1024:.1f} MB total, defaults to {cur}.")
    print("Static: open dist/index.html, or upload the folder to any host.")


if __name__ == '__main__':
    main()
