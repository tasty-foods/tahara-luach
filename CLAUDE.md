# Tahara Luach — project context

Generates a printable **לוח טהרה** (taharas hamishpacha tracking calendar) as a
2-page A4 landscape PDF, for any Hebrew year. Page 1 is the grid a woman marks by
hand with a pen; page 2 is bilingual instructions (Hebrew right column / English left).

Audience: heimishe / Hasidic olam (Antwerp). Hebrew is traditional **loshon hakodesh**,
not Modern Israeli Hebrew. Distributed free, לזכות הרבים.

## Run

```bash
pip install -r requirements.txt
python3 build.py 5787       # -> Tahara_Calendar_5787.pdf  (year arg optional)
python3 tile.py  5787       # -> ..._poster_4xA4.pdf (A2 split over 4 A4 sheets)
```
Output goes to `OUT_DIR` (default `./out`, see build.py).

Print: **A4 · Landscape · Actual size (100%, NOT fit-to-page) · single-sided.**

## The core idea — do not break this

The grid is **30 columns, RTL: day 1 rightmost, day 30 leftmost. One row = one month.**
Because every row is aligned by day-of-month, the cell **directly below** a re'iyah is
always the **same Hebrew date = וסת החודש**. And since a month is 29 or 30 days, that
same cell is also:

* **chodesh chaser (29 days)** → day 30 of the count = **עונה בינונית**
* **chodesh malei (30 days)** → day 31 = **עונת אור זרוע**, and day 30 is the day before it

Verified against a full year: 0 mismatches. This column alignment *is* the feature of
this luach — it's why finding the vesos is easy. **Never reflow the grid into a
week-based (7-column) layout, and never drop the empty day-30 "phantom" cells in
29-day months** — both would destroy the alignment. This rule is printed in a
highlighted box on page 2.

## Cell anatomy

Each day cell is split into **two halves**, because the Hebrew day starts at night:

* **upper half = עונת לילה** (tinted)
* **lower half = עונת יום** (white)

The Hebrew date lives in the **lower** half — deliberately. Putting it on top made
readers assume the top half was the day. Contents:

| element | position | style |
|---|---|---|
| weekday | top-left | English 3-letter (SUN/MON…), 4.5pt gray |
| civil date | top-right | 3.1pt gray mono |
| Hebrew date (gimatria) | bottom-left | 5.4pt light gray, **not bold** |
| parsha | centered, top of day half | maroon, **only Sunday + Shabbos** |
| Yom Tov name | same slot as parsha | purple |

Parsha appears on Sunday **and** Shabbos so the two ends bracket the week — that
replaced an earlier design that put extra spacing between weeks (now removed).

## Colors (explained on page 2, not page 1)

* neutral gray top / white bottom = night / day (regular weekday)
* tan = **Shabbos**, lavender = **Yom Tov** (no-melacha days only)
* yellow row = the **דוגמה** example row — this is Elul of the *previous* year, which
  doubles as a real trackable month; there is no separate sample row.

Only Shabbos and true Yom Tov get color. Chol hamoed / fasts / Rosh Chodesh are
deliberately **not** colored — earlier versions were too busy.

## Halachic content — scope decisions

Included on page 2, in two groups:

* **רישום (as it happens):** ר׳ ראיה · ה׳ הפסק טהרה · ט׳ טבילה
* **וסתות (marked ahead):** ב׳ עונה בינונית **ואור זרוע (יום הל״א)** · ח׳ וסת החודש · פ׳ וסת ההפלגה
* the count starts from the day of the re'iyah itself = day 1
* on each veset, perishah in the matching onah — **scope left to a מורה הוראה**
* a fill-in-by-hand box carrying last year's data forward (last re'iyah, last haflagah, kavua veset)

**Deliberately excluded** (would mislead in print; defer to a Rav): perishah scope
(whole day vs onah), kavua-veset rules, veset hadilug, minimum-days counting.

The closing note is soft **הדרכה** ("for anything unclear or in doubt it is best to ask
a Rav") — *not* "you must consult a Rav before using this", which wrongly implied she
may not start. Contact phone is in `QUESTIONS_TEL` in build.py.

## Code gotchas

* **All Hebrew must pass through `heb()`** (python-bidi `get_display`) at render time.
* **Never pass digits/phone numbers through `heb()`** — bidi reverses the groups
  ("+32 491 28 03 50" → "50 03 28 491 32+"). Draw them as separate LTR strings.
* Gimatria uses **טו/טז** for 15/16 (avoids divine-name combos).
* pyluach API: `HebrewDate(y,m,d).festival(israel=False, hebrew=True)`,
  `parshios.getparsha_string(date, israel=False, hebrew=True)` (returns the *week's*
  parsha for any weekday, `None` on Yom Tov weeks). Month 13 exists only in leap years —
  `year_months()` handles this; leap years get 13 month rows + Elul = 14 rows.
* Fonts are DejaVu (bundled with the OS). A real Hebrew face (e.g. Frank Ruhl Libre)
  would look better — see roadmap.

## Verifying a build

Rendering PNGs is useful, but the reliable automated check is bounding boxes:

```bash
pdftotext -bbox -f 1 -l 1 out/Tahara_Calendar_5787.pdf - | \
  grep -c '<word'      # sanity: content exists
```
Check no word falls outside the page box, and eyeball the sample row for collisions
between the parsha, the dugma marks and the dates — that's where overflow shows up
first when row height shrinks.

## Roadmap

1. **Web service**: year selector → auto-generate + download. `build.py` already takes
   the year as an argument and auto-detects leap years, so this is mostly a thin
   FastAPI/Flask wrapper + caching of generated PDFs.
2. Nicer Hebrew typography (Frank Ruhl Libre) — needs the TTF vendored.
3. Optional: A3/A2 native output, and a version with the instructions page omitted.
4. Optional: other languages for the instructions page (Yiddish).
