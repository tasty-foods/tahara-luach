"""Hebrew year helpers, shared by build.py (the PDF header), app.py (the web
year picker) and export_static.py, so none of them can drift apart.

Note the טו/טז substitution: 15 and 16 are never written יה / יו, to avoid
spelling out combinations of the Divine Name.
"""
from pyluach import dates

_VALUES = [(400, 'ת'), (300, 'ש'), (200, 'ר'), (100, 'ק'), (90, 'צ'), (80, 'פ'),
           (70, 'ע'), (60, 'ס'), (50, 'נ'), (40, 'מ'), (30, 'ל'), (20, 'כ'),
           (10, 'י'), (9, 'ט'), (8, 'ח'), (7, 'ז'), (6, 'ו'), (5, 'ה'),
           (4, 'ד'), (3, 'ג'), (2, 'ב'), (1, 'א')]


def heb_year(y):
    """5787 -> תשפ"ז   (the thousands are dropped, as is usual in print)."""
    n = y % 1000
    s = ''
    for v, ch in _VALUES:
        while n >= v:
            s += ch
            n -= v
    s = s.replace('יה', 'טו').replace('יו', 'טז')
    return s[:-1] + '"' + s[-1] if len(s) > 1 else s


def current_year():
    """The year to offer by default.

    The luach opens with Elul of the previous year, so once Elul arrives the
    year people actually want is the next one.
    """
    today = dates.HebrewDate.today()
    return today.year + 1 if today.month == 6 else today.year
