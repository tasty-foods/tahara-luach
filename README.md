# לוח טהרה — Tahara Luach generator

Printable taharas hamishpacha tracking calendar. Two A4 landscape pages:

1. **The grid** — one row per month, 30 columns (day 1 on the right). A diagonal
   rises from left to right in each dated cell. Write in the shaded area above it
   for the **night onah**, or below it for the **day onah**.
2. **Instructions** — bilingual, Hebrew (right) and English (left).

The calendar opens with **Elul of the previous year**, so she can start before Rosh
Hashana; that row also carries the worked example (דוגמה).

## Why the layout matters

Every row is aligned by day-of-month. When the same date exists in the next month,
its cell is **directly below** the re'iyah. The unused day-30 cell in a 29-day month
is crossed out. Because a month is 29 or 30 days, the matching date's
cell is also the **30th day** of the count in a 29-day month, or the **31st** in a
30-day month. The other is the next or previous dated cell, continuing across
a row boundary when needed.

## Install & run

```bash
pip install -r requirements.txt

python3 build.py            # current default year
python3 build.py 5787       # any Hebrew year — leap years handled automatically
python3 tile.py  5787       # split page 1 across 4 A4 sheets (assembles to A2)
python3 verify.py           # check the column-alignment invariant, 5780-5800
```

PDFs are written to `./out/`. Fonts are vendored in `fonts/`, so the build is
identical on Linux, macOS and Windows with no system fonts installed.

## Website

```bash
pip install -r requirements.txt -r requirements-web.txt
uvicorn app:app --reload        # http://127.0.0.1:8000
```

A public one-page site: what the luach is, why the column alignment makes the
vesos findable, the markings, what is deliberately left to a Rav, and a year
picker that opens the selected year's grid, instructions, PDFs and sharing link together. Hebrew first, English
alongside; no photographs.

| route | |
|---|---|
| `GET /` | the site + year picker (defaults to next year once Elul arrives) |
| `GET /en/` | the same page in English |
| `GET /{year}/`, `/{year}/en/` | another offered year's own page, as in the static export |
| `GET /luach/{year}.pdf` | the 2-page calendar |
| `GET /luach/{year}/poster.pdf` | the 4×A4 poster |

Generated PDFs are cached in `./cache/` and served from disk on later hits
(~0.6 s cold, ~2 ms cached). Years outside 5700–5900 return 404.

The page lives in `templates/index.html` and is read per request, so edits show
up without a restart.

### Haskamos

`HASKAMOS` in `page.py` is an empty list, and the site shows an honest
"to be added" placeholder. Add a Rav only once he has actually seen the luach
and a real signed letter exists — a photo of the physical page, not a
regenerated image of one — then the section renders itself:

```python
HASKAMOS = [
    {'name': '...', 'role': '...', 'words': '...'},   # words optional
]
```

See the comment above `HASKAMOS` for what happened the one time this held an
entry: the source image traced back to what looked like an AI-generated file
rather than a scan, so it was reverted.

## Static export

```bash
python3 export_static.py              # the years the picker offers
python3 export_static.py 5786 5795    # an explicit range
```

Pre-generates every year's PDFs and writes a self-contained copy of the site to
`./dist/` — plain files, no server:

```
dist/index.html                       the page, links pointing at local files
dist/luach/Luach_Tahara_5787.pdf      + _poster.pdf, one pair per year
dist/fonts/                           Frank Ruhl Libre and Alegreya web fonts
dist/static/                          title-page artwork, video guide and captions
dist/diagrams/*.svg                   the two diagrams as standalone images
```

Both the live service and this export render the **same** `templates/index.html`
through `page.py`, so they cannot drift.

### Publishing

`.github/workflows/deploy.yml` builds `dist/` and publishes it to GitHub Pages
on every push to `main`, plus once a month. The monthly run matters: the offered
years come from today's Hebrew date, so the site rolls over to the new year
after Rosh Hashana on its own.

To turn it on: push the repo to GitHub, then **Settings → Pages → Source →
GitHub Actions**. The workflow runs `verify.py` before it builds, so a broken
invariant fails the deploy instead of shipping.

For a one-off with no repo, drag `dist/` onto <https://app.netlify.com/drop>.

**Google Sites** runs no server code and cannot generate a PDF on demand, so it
cannot host the luach itself — link to the published site from a Sites page
instead. If the page really must live inside Sites, its editor will not take
this page's CSS, so the layout has to be rebuilt with Sites' own blocks: upload
`dist/luach/*.pdf` to Drive shared *anyone with the link*, point each year's
button at its file, and insert `dist/diagrams/*.svg` as the two explainer
images.

## Search

The site is built to be indexable, not to chase tricks.

* **Two languages.** `/` is Hebrew, `/en/` is English, cross-linked with
  `hreflang` he / en / x-default. The English page exists because most of this
  audience searches in English or transliteration — an all-Hebrew page gives
  Google almost nothing to match.
* **Structured data** as a schema.org `@graph`: WebSite, WebPage, ImageObject,
  CreativeWork (free PDF) and FAQPage. FAQ entries are parsed back out of the
  rendered `<details>` blocks, so the schema can never disagree with the page.
* **sitemap.xml** with hreflang alternates and every PDF; **robots.txt**.
* **`preview/og.jpg`** — a 1200x630 social card composed from the luach itself.
* **Performance**: WebP at three widths behind `<picture>`, hero preloaded with
  `fetchpriority="high"`, explicit `width`/`height` on every image.

### Custom domain: hluach.org

The site now serves from **hluach.org** (a GoDaddy domain) rather than
`tasty-foods.github.io/tahara-luach/`. Two moving parts, both required:

* **DNS at GoDaddy** — the apex (`@`) has the four GitHub Pages A records
  (`185.199.108/109/110/111.153`), and `www` is a CNAME to
  `tasty-foods.github.io.`
* **`dist/CNAME`** — `export_static.py` writes this on every build (from
  `CUSTOM_DOMAIN`, default `hluach.org`) rather than it being a committed
  file, because `dist/` is wiped and rebuilt on every run; a static CNAME
  file would vanish on the next deploy.

GitHub Pages issues its own TLS certificate for the domain once DNS
propagates — that can take up to 24 hours the first time, though it's
usually much faster. Because `robots.txt` is only ever read at the domain
root, moving to a real custom domain also retired the previous workaround of
serving it from a separate `tasty-foods.github.io` repo — `hluach.org/robots.txt`
*is* the root now.

`SITE_URL` in `page.py` (canonical tags, hreflang, the sitemap, og:image) is
hardcoded to `https://hluach.org` — update it there (or via the `SITE_URL` env
var) if the domain ever changes again.

### What still needs a human

Google Search Console cannot be automated. Verifying the property is what
unlocks submitting the sitemap and *Request indexing*, and nothing else
substitutes for it. The old `tasty-foods.github.io/tahara-luach/` property is
still verified in Search Console but now redirects — add the new one:

1. Add the property `https://hluach.org/` in Search Console, HTML-tag method.
2. Put the token in `GSC_VERIFY` in `page.py` (or the env var) and push — it
   renders on both pages.
3. Submit `sitemap.xml`, then use URL Inspection → Request indexing on both `/`
   and `/en/`.

IndexNow is pushed automatically after every deploy, but that covers Bing,
Yandex, Seznam and Naver only — Google does not participate. The workflow
posts `indexnow.json`, which `export_static.py` writes from the same year list
as the sitemap, so every page is announced and nothing is listed twice by hand.

The PDFs carry their own title, subject and keywords (`build.py` sets them,
`tile.py` copies them to the poster) — that title is what a search result, a
browser tab and a print queue show for the file.

## Deploying the live service

```bash
docker build -t tahara-luach .
docker run -p 8000:8000 -v tahara-cache:/app/cache tahara-luach
```

Everything it needs is vendored, so it runs anywhere that takes a container —
no system fonts, no external services, no database. The volume just keeps the
generated PDFs across restarts; without it they rebuild on demand.

Use this rather than the static export when you want any year on demand instead
of a fixed set.

## Printing

**A4 · Landscape · "Actual size" / 100% (not fit-to-page) · single-sided.**

For a large wall copy, run `tile.py` and print its 4 pages, then lay them out:

```
page 1   page 2
page 3   page 4
```

Each sheet has a number and a small map showing its position. Overlap the
repeated cells at each seam, line up the markings and tape the sheets together.

## Files

| file | purpose |
|---|---|
| `build.py` | generates the 2-page calendar for a given Hebrew year |
| `tile.py` | splits page 1 into a 4×A4 poster (A2) |
| `app.py` | web service — serves the site, generates and caches the PDFs |
| `page.py` | renders the page; shared by the service and the static export |
| `preview.py` | renders the page images and the social card from a built PDF |
| `qr.py` | the QR code pointing at the site, for print |
| `templates/` | Hebrew and English pages share `_print_site.html`. The unlinked Yiddish draft uses `_style.html`. |
| `scripts/build_demo.py` | regenerates the short walkthrough video and its poster with Pillow and FFmpeg |
| `export_static.py` | builds `dist/` — the site as plain files, no server |
| `Dockerfile` | container for deploying the live service |
| `verify.py` | checks the column-alignment invariant the luach is built on |
| `hebyear.py` | Hebrew year in gimatria, shared by `build.py` and `app.py` |
| `fonts/` | Frank Ruhl Libre for Hebrew, Alegreya for the English website, and DejaVu for Latin text in the PDFs. Font licenses are included. |
| `CLAUDE.md` | design + halachic decisions, code gotchas — read this before changing anything |

## Notes

Hebrew text is traditional loshon hakodesh, aimed at the heimishe olam. The halachic
content is intentionally limited to what is safe to print; anything requiring a psak
(scope of perishah, kavua veset, dilug) is left to a מורה הוראה, and the page carries a
contact number for questions.

Distributed free, לזכות הרבים.
