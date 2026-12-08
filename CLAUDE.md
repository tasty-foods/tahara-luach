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
the **same Hebrew date = וסת החודש** whenever that date exists in the next month.
An unused day-30 cell is crossed out. The length of the starting month determines
where the matching date falls in the count.

* **chodesh chaser (29 days)** → day 30 of the count; day 31 is the next cell along
* **chodesh malei (30 days)** → day 31 of the count; day 30 is the cell before it

Verified against a full year: 0 mismatches. This column alignment *is* the feature of
this luach — it's why finding the vesos is easy. **Never reflow the grid into a
week-based (7-column) layout, and never drop the empty day-30 "phantom" cells in
29-day months** — both would destroy the alignment. This rule is printed in a
highlighted box on page 2.

## Cell anatomy

Each dated cell has a diagonal rising from physical left to right. It divides the
writing space equally between the two onos. The Hebrew day starts at night.

* **Above the diagonal = עונת לילה** (tinted)
* **Below the diagonal = עונת יום** (white on regular weekdays)

The Hebrew date lives in the **lower** half — deliberately. Putting it on top made
readers assume the top half was the day. Contents:

| element | position | style |
|---|---|---|
| weekday | top-left | English 3-letter (SUN/MON…), 4.5pt gray |
| civil date | top-right | 3.8pt gray mono |
| Hebrew date (gimatria) | bottom-left | 6.4pt gray, regular weight |
| parsha | centered below the diagonal | maroon, **only Sunday + Shabbos** |
| Yom Tov name | same slot as parsha | purple |

Parsha appears on Sunday **and** Shabbos so the two ends bracket the week — that
replaced an earlier design that put extra spacing between weeks (now removed).

## Colors (explained on page 2, not page 1)

* neutral gray top / white bottom = night / day (regular weekday)
* tan = **Shabbos**, lavender = **Yom Tov** (no-melacha days only)
* yellow row = the **דוגמה** example row — this is Elul of the *previous* year, which
  doubles as a real trackable month. Its preprinted marks are separate examples.

Only Shabbos and true Yom Tov get color. Chol hamoed / fasts / Rosh Chodesh are
deliberately **not** colored — earlier versions were too busy.

## Halachic content — scope decisions

Included on page 2, in two groups:

* **רישום (as it happens):** ר׳ ראיה · ה׳ הפסק טהרה · ט׳ טבילה
* **וסתות (marked ahead):** ב׳ **יום הל׳ ויום הל״א — שניהם** · ח׳ וסת החודש · פ׳ וסת ההפלגה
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
* **PDF document properties are the one exception to the `heb()` rule.**
  `c.setTitle()` / `setSubject()` / `setKeywords()` take Hebrew in plain logical
  order — the viewer lays them out itself. `tile.py` copies them onto the poster.
* **`app.py`'s `_lock` must stay an `RLock`.** `get_preview()` holds it while
  calling `calendar_pdf()`, which takes it again on a cold cache; with a plain
  `Lock` the first preview request deadlocked the whole service.
* **A module `app.py` imports must also be on the `COPY` line in the Dockerfile.**
  CI only builds the static site, so nothing catches an image that cannot boot.

## Fonts

Two faces, and they are **not interchangeable**:

* **Hebrew → Frank Ruhl Libre** (`Heb` / `Heb-B`). Always set the font with
  `c.setFont(HEB_F, hsz(size))`, and measure with `hwidth(s, size)` — never
  `pdfmetrics.stringWidth(..., 'Deja', ...)` on Hebrew, or the centring is wrong.
* **Latin + the mono civil dates → DejaVu** (`Deja` / `Deja-B` / `DejaC`).

Where a Hebrew and an English string share one slot (page 2 is full of these), the
font must be **re-set between the two draw calls**. Forgetting that is the easiest
way to silently render English in the Hebrew face.

`HEB_SCALE` (default 1.12, env-overridable) exists because Frank Ruhl Libre runs
optically smaller than DejaVu at the same point size, and every layout number in
this file was calibrated against DejaVu. Change it only if the Hebrew stops
matching the English optically — don't re-tune individual sizes.

Both faces are vendored in `fonts/`; `_font()` searches `FONT_DIR` (default
`./fonts`) then the usual system dirs. Frank Ruhl Libre ships as a variable font —
the static Regular/Bold are instanced from it at wght 400/700 with
`fontTools.varLib.instancer`.

The website loads **WOFF2 copies** of those two static TTFs (same glyphs, ~28 KB
instead of ~71 KB), with the TTF as the `@font-face` fallback; `build.py` only
ever reads the TTFs. If the TTFs change, regenerate the web copies
(`pip install brotli` first):

```bash
python3 -c "from fontTools.ttLib import TTFont
for w in ('Regular','Bold'):
    f = TTFont(f'fonts/FrankRuhlLibre-{w}.ttf'); f.flavor = 'woff2'
    f.save(f'fonts/FrankRuhlLibre-{w}.woff2')"
```

## Verifying a build

**`python3 verify.py [first] [last]`** checks the invariant this whole luach rests
on — that the cell below a re'iyah is the same Hebrew date, and is day 30 in a
29-day month / day 31 in a 30-day month. Currently 0 mismatches over 8258 day
cells, years 5780–5800. Run it after touching `year_months`, `month_len` or
`ROW_ORDER`.

For layout, render and look:

```bash
python3 build.py 5787
python3 -c "import pypdfium2 as p; d=p.PdfDocument('out/Tahara_Calendar_5787.pdf'); \
  [d[i].render(scale=3).to_pil().save(f'p{i+1}.png') for i in range(len(d))]"
```
Eyeball the sample row for collisions between the parsha, the dugma marks and the
dates — that's where overflow shows up first when row height shrinks. A cheap
regression check is to hash the rendered pages before and after a refactor; a pure
refactor should be pixel-identical.

## Roadmap

1. ~~Web service~~ — done, `app.py`. FastAPI; year picker, subprocesses `build.py`
   / `tile.py` and caches the PDFs in `./cache/`. It defaults to *next* year once
   Elul arrives, since the luach opens with Elul of the previous year.
2. ~~Nicer Hebrew typography (Frank Ruhl Libre)~~ — done, see Fonts above.
3. Optional: A3/A2 native output, and a version with the instructions page omitted.
4. Optional: other languages for the instructions page (Yiddish).

## Page 2 layout

The English marking letters **mirror the Hebrew ones** — ר→R, ה→H, ט→T, ב→B,
ח→C, פ→P. Keep that mapping if you add a mark. (Tevilah was "M" until it was
corrected to T; the whole point is that the English column reads as a key to the
Hebrew letters she actually writes.)

**ב׳ is now the odd one out.** It began as ב for **ב**ינונית, but the mark is no
longer named after a shita — it is just "יום הל׳ ויום הל״א", both of which are
marked. The letter is kept anyway, because women carrying over a luach from a
previous year already know it. Don't "fix" it to a letter matching the new name.

The three closing boxes — rule / carry-over / guidance — are **not** stacked with
fixed gaps. Their heights are fixed (`rh, kh, nh`) and whatever vertical space is
left below the two text columns is divided into four equal gaps (`GAP2`): above
each box and below the last. So the page fills the sheet at any content length,
and adding a line to the columns just tightens the gaps instead of leaving a
third of the page blank.
