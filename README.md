# לוח טהרה — Tahara Luach generator

Printable taharas hamishpacha tracking calendar. Two A4 landscape pages:

1. **The grid** — one row per month, 30 columns (day 1 on the right). Each day is split
   into two halves: the shaded upper half is the **night onah**, the white lower half is
   the **day onah**. She writes her marks by hand in the half where it happened.
2. **Instructions** — bilingual, Hebrew (right) and English (left).

The calendar opens with **Elul of the previous year**, so she can start before Rosh
Hashana; that row also carries the worked example (דוגמה).

## Why the layout matters

Every row is aligned by day-of-month, so the cell **directly below** a re'iyah is always
the same Hebrew date — the **וסת החודש**. And because a month is 29 or 30 days, that same
cell is also the **30th day (עונה בינונית)** in a 29-day month, or the **31st (אור זרוע)**
in a 30-day month. That makes the vesos findable at a glance instead of by counting.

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

## Web service

```bash
pip install -r requirements.txt -r requirements-web.txt
uvicorn app:app --reload        # http://127.0.0.1:8000
```

A year picker that generates and caches the PDFs on demand.

| route | |
|---|---|
| `GET /` | year picker (defaults to next year once Elul arrives) |
| `GET /luach/{year}.pdf` | the 2-page calendar |
| `GET /luach/{year}/poster.pdf` | the 4×A4 poster |

Generated PDFs are cached in `./cache/` and served from disk on later hits
(~0.6 s cold, ~2 ms cached). Years outside 5700–5900 return 404.

## Printing

**A4 · Landscape · "Actual size" / 100% (not fit-to-page) · single-sided.**

For a large wall copy, run `tile.py` and print its 4 pages, then lay them out:

```
page 1   page 2
page 3   page 4
```

Each sheet repeats ~1.5–2 cm of its neighbour at the seam. Overlap so the duplicated
content lines up, then tape.

## Files

| file | purpose |
|---|---|
| `build.py` | generates the 2-page calendar for a given Hebrew year |
| `tile.py` | splits page 1 into a 4×A4 poster (A2) |
| `app.py` | web front end — year picker, generates and caches on demand |
| `verify.py` | checks the column-alignment invariant the luach is built on |
| `hebyear.py` | Hebrew year in gimatria, shared by `build.py` and `app.py` |
| `fonts/` | vendored Frank Ruhl Libre (Hebrew, OFL) + DejaVu (Latin/mono) |
| `CLAUDE.md` | design + halachic decisions, code gotchas — read this before changing anything |

## Notes

Hebrew text is traditional loshon hakodesh, aimed at the heimishe olam. The halachic
content is intentionally limited to what is safe to print; anything requiring a psak
(scope of perishah, kavua veset, dilug) is left to a מורה הוראה, and the page carries a
contact number for questions.

Distributed free, לזכות הרבים.
