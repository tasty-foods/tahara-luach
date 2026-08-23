"""Hebrew year numerals in gimatria.  Shared by build.py (the PDF header) and
app.py (the web year picker), so the two can never drift apart.

Note the טו/טז substitution: 15 and 16 are never written יה / יו, to avoid
spelling out combinations of the Divine Name.
"""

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
