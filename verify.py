#!/usr/bin/env python3
"""Verify the invariant the whole luach is built on.

The grid is one row per month, aligned by day-of-month.  So the cell *directly
below* a re'iyah is the same Hebrew date in the next month — the וסת החודש.
And because a month is 29 or 30 days, that same cell is also:

    chodesh chaser (29 days) -> day 30 of the count (day 31 is the next cell)
    chodesh malei  (30 days) -> day 31 of the count (day 30 is the cell before)

Both days are marked; the luach names neither after a particular shita.

The count starts from the day of the re'iyah itself = day 1, so the day number
of a later date d relative to re'iyah r is (d - r) + 1 in real days.

Usage:  python3 verify.py [FIRST_YEAR] [LAST_YEAR]      default 5780..5800
"""
import sys
from pyluach import dates

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def month_len(y, m):
    try:
        dates.HebrewDate(y, m, 30)
        return 30
    except Exception:
        return 29


def year_months(y):
    ms = [7, 8, 9, 10, 11, 12]
    try:
        dates.HebrewDate(y, 13, 1)
        ms.append(13)
    except Exception:
        pass
    return ms + [1, 2, 3, 4, 5, 6]


def row_order(year):
    """Same rows build.py draws: Elul of the previous year, then the year."""
    return [(year - 1, 6)] + [(year, m) for m in year_months(year)]


def check_year(year):
    """Return list of failure strings for one year's grid."""
    fails = []
    rows = row_order(year)

    for i in range(len(rows) - 1):
        hy, hm = rows[i]
        ny, nm = rows[i + 1]
        mlen = month_len(hy, hm)

        for day in range(1, mlen + 1):
            reiyah = dates.HebrewDate(hy, hm, day)

            # The cell directly below: same column = same day-of-month, next row.
            # A 30th column in a 29-day month is a phantom cell — nothing below to hit.
            if day > month_len(ny, nm):
                continue
            below = dates.HebrewDate(ny, nm, day)

            # 1. same Hebrew date -> it is the veset hachodesh
            if below.day != reiyah.day:
                fails.append(f"{year} {hm}/{day}: cell below is day {below.day}, not {day}")
                continue

            # 2. its day-number in the count, counting the re'iyah as day 1
            count = (below.to_pydate() - reiyah.to_pydate()).days + 1
            expected = mlen + 1          # 29-day month -> 30, 30-day month -> 31
            if count != expected:
                fails.append(
                    f"{year} {hm}/{day}: cell below is day {count} of the count, "
                    f"expected {expected} (month is {mlen} days)")
                continue

            # 3. and that lands on the right vesos concept
            if mlen == 29 and count != 30:
                fails.append(f"{year} {hm}/{day}: chodesh chaser but cell below is not day 30")
            if mlen == 30 and count != 31:
                fails.append(f"{year} {hm}/{day}: chodesh malei but cell below is not day 31")

    return fails


def main():
    first = int(sys.argv[1]) if len(sys.argv) > 1 else 5780
    last = int(sys.argv[2]) if len(sys.argv) > 2 else 5800

    total_cells = 0
    all_fails = []
    for year in range(first, last + 1):
        rows = row_order(year)
        total_cells += sum(month_len(y, m) for y, m in rows)
        f = check_year(year)
        all_fails += f
        leap = len(rows) == 14
        print(f"  {year}  {len(rows):2d} rows{'  (leap)' if leap else '        '}  "
              f"{'OK' if not f else str(len(f)) + ' MISMATCH'}")

    print(f"\nYears {first}-{last}: {total_cells} day cells checked, "
          f"{len(all_fails)} mismatches.")
    for f in all_fails[:20]:
        print("  !", f)
    return 1 if all_fails else 0


if __name__ == '__main__':
    sys.exit(main())
