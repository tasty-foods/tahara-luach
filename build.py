#!/usr/bin/env python3
"""Tahara Calendar — generates for any Hebrew year.
Usage:  python3 build.py [YEAR]      e.g.  python3 build.py 5787
Page 1: month grid (starts with Elul of the previous year, which doubles as the דוגמה).
Page 2: bilingual instructions (Hebrew / English).
"""
import os, sys
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor, white as WHITE
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pyluach import dates, parshios
from bidi.algorithm import get_display
from hebyear import heb_year

YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else 5787
QUESTIONS_TEL = "+32 491 28 03 50"
# The address printed on the grid and recorded in the document properties.
SITE_NAME = os.environ.get('SITE_URL', 'https://hluach.org').split('://')[-1].strip('/')

HERE =os.path.dirname(os.path.abspath(__file__))
FD   = os.environ.get('FONT_DIR', os.path.join(HERE, 'fonts'))

# Latin/mono = DejaVu; Hebrew = Frank Ruhl Libre.  Both are vendored in fonts/ so the
# build is identical on every OS; FONT_DIR can point elsewhere, system dirs are a fallback.
_SYS_FONT_DIRS = [FD,
    '/usr/share/fonts/truetype/dejavu', '/usr/share/fonts/truetype/frank-ruhl-libre',
    'C:/Windows/Fonts', os.path.expanduser('~/AppData/Local/Microsoft/Windows/Fonts'),
    '/Library/Fonts', os.path.expanduser('~/Library/Fonts')]

def _font(fname):
    for d in _SYS_FONT_DIRS:
        p = os.path.join(d, fname)
        if os.path.isfile(p):
            return p
    sys.exit(f"Font not found: {fname}\n"
             f"Looked in: {', '.join(_SYS_FONT_DIRS)}\n"
             f"The fonts/ directory should hold DejaVu* and FrankRuhlLibre-*.ttf.")

pdfmetrics.registerFont(TTFont('Deja',   _font('DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('Deja-B', _font('DejaVuSans-Bold.ttf')))
pdfmetrics.registerFont(TTFont('DejaC',  _font('DejaVuSansMono.ttf')))
pdfmetrics.registerFont(TTFont('Heb',    _font('FrankRuhlLibre-Regular.ttf')))
pdfmetrics.registerFont(TTFont('Heb-B',  _font('FrankRuhlLibre-Bold.ttf')))

HEB_F, HEB_BF = 'Heb', 'Heb-B'
# Frank Ruhl Libre runs smaller than DejaVu at the same point size; sizes in the layout
# below are DejaVu-calibrated, so Hebrew is scaled up to match its optical weight.
HEB_SCALE = float(os.environ.get('HEB_SCALE', '1.12'))

def hsz(sz):
    return sz * HEB_SCALE
def hwidth(s, sz, bold=False):
    return pdfmetrics.stringWidth(s, HEB_BF if bold else HEB_F, hsz(sz))

def heb(s):
    return get_display(s)

GIMATRIA = {
    1:'א',2:'ב',3:'ג',4:'ד',5:'ה',6:'ו',7:'ז',8:'ח',9:'ט',10:'י',
    11:'יא',12:'יב',13:'יג',14:'יד',15:'טו',16:'טז',17:'יז',18:'יח',19:'יט',20:'כ',
    21:'כא',22:'כב',23:'כג',24:'כד',25:'כה',26:'כו',27:'כז',28:'כח',29:'כט',30:'ל',
}
def gim(n):
    return heb(GIMATRIA[n])

def month_len(y, m):
    try:
        dates.HebrewDate(y, m, 30); return 30
    except Exception:
        return 29

def year_months(y):
    ms = [7,8,9,10,11,12]
    try:
        dates.HebrewDate(y, 13, 1); ms.append(13)
    except Exception:
        pass
    return ms + [1,2,3,4,5,6]

PAGE_W, PAGE_H = landscape(A4)
MARGIN   = 15  # Just over 5 mm of unprinted paper around the sheet at actual size.
HEADER_H = 16
INNER_W  = PAGE_W - 2*MARGIN
LABEL_W  = 52
GRID_X   = MARGIN
DAY_W    = (INNER_W - LABEL_W) / 30.0

GRID_TOP = PAGE_H - MARGIN - HEADER_H - 2
GRID_BOT = MARGIN + 13

ROW_ORDER = [(YEAR-1, 6)] + [(YEAR, m) for m in year_months(YEAR)]
SAMPLE_ROW_INDEX = 0
N_ROWS = len(ROW_ORDER)
ROW_H  = (GRID_TOP - GRID_BOT) / N_ROWS

NIGHT_TINT = HexColor('#EDEFF2'); REG_DAY = WHITE
SHAB_NIGHT = HexColor('#F2E8D6'); SHAB_DAY = HexColor('#FBF6EE')
YT_NIGHT   = HexColor('#EAE2F1'); YT_DAY   = HexColor('#F7F3FB')
SAMP_NIGHT = HexColor('#FFF0B5'); SAMP_DAY = HexColor('#FFF9DA')

CELL_BORDER = HexColor('#9AA3A6'); DIVIDER = HexColor('#879398')
PHANTOM     = HexColor('#F0F0F0')
GIM_DATE    = HexColor('#59646B'); WEEKDAY_COL = HexColor('#414B50')
PARSHA_COL  = HexColor('#7A3B3B'); CIVIL_DIM   = HexColor('#59646B')
YT_TEXT     = HexColor('#6B4FA0'); SAMPLE_MARK = HexColor('#774623')
HEADER_BG   = HexColor('#29363D'); HEADER_TX   = HexColor('#FFFFFF')
LABEL_BG    = HexColor('#F4F6F8'); LABEL_BORD  = HexColor('#5A6B7C')
MONTH_HE    = HexColor('#26353C'); MONTH_EN    = HexColor('#414B50')

WD = {6:'SUN',0:'MON',1:'TUE',2:'WED',3:'THU',4:'FRI',5:'SAT'}
YOM_TOV = {(7,1),(7,2),(7,10),(7,15),(7,16),(7,22),(7,23),
           (1,15),(1,16),(1,21),(1,22),(3,6),(3,7)}
YT_LABEL = {'ראש השנה':'ר״ה','יום כיפור':'יו״כ','סוכות':'סוכות',
            'שמיני עצרת':'שמ״ע','שמחת תורה':'שמח״ת','פסח':'פסח','שבועות':'שבועות'}
SAMPLE_ANN = {(4,'day'):'ב',(5,'day'):'ב',(6,'day'):'פ 28',(7,'day'):'ח',
              (8,'night'):'ר',(9,'day'):'ר',(10,'day'):'ה',(17,'night'):'ט'}

INTRA, EDGE, V_INSET, RAD = 0.3, 0.6, 0.4, 1.6

def round_path(c, x, y, w, h, r):
    k = 0.5523*r
    p = c.beginPath()
    p.moveTo(x+r, y); p.lineTo(x+w-r, y)
    p.curveTo(x+w-r+k, y, x+w, y+r-k, x+w, y+r)
    p.lineTo(x+w, y+h-r)
    p.curveTo(x+w, y+h-r+k, x+w-r+k, y+h, x+w-r, y+h)
    p.lineTo(x+r, y+h)
    p.curveTo(x+r-k, y+h, x, y+h-r+k, x, y+h-r)
    p.lineTo(x, y+r)
    p.curveTo(x, y+r-k, x+r-k, y, x+r, y)
    p.close(); return p

def onah_boundary(height, x_fraction):
    """Height above the cell bottom at a physical left-to-right position."""
    return height * (0.32 + 0.36 * x_fraction)

def draw_onah_areas(c, x, y, w, h, r, night_color, day_color):
    left = y + onah_boundary(h, 0)
    right = y + onah_boundary(h, 1)
    c.saveState()
    c.clipPath(round_path(c, x, y, w, h, r), stroke=0, fill=0)
    c.setFillColor(day_color)
    c.rect(x, y, w, h, fill=1, stroke=0)
    night = c.beginPath()
    night.moveTo(x, left)
    night.lineTo(x + w, right)
    night.lineTo(x + w, y + h)
    night.lineTo(x, y + h)
    night.close()
    c.setFillColor(night_color)
    c.drawPath(night, fill=1, stroke=0)
    c.setStrokeColor(DIVIDER); c.setLineWidth(0.55)
    c.line(x, left, x + w, right)
    c.restoreState()

def draw_day_label(c, text, size, color, x, y, w, h):
    label = heb(text)
    while size > 3.0 and hwidth(label, size) > w - 2:
        size -= 0.1
    # The left end of a long parsha is closest to the rising boundary.
    left_fraction = (w - hwidth(label, size)) / (2 * w)
    baseline = min(h / 2 - 6.5, onah_boundary(h, left_fraction) - hsz(size) * 0.8 - 1)
    c.setFillColor(color); c.setFont(HEB_F, hsz(size))
    c.drawCentredString(x + w/2, y + baseline, label)

OUT_DIR = os.environ.get('OUT_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))
out = os.path.join(OUT_DIR, f'Tahara_Calendar_{YEAR}.pdf')
os.makedirs(OUT_DIR, exist_ok=True)
c = canvas.Canvas(out, pagesize=landscape(A4), pdfVersion=(1, 7))
c.setViewerPreference('PrintScaling', 'None')
c.setViewerPreference('Duplex', 'Simplex')

# Document properties.  Left unset, reportlab stamps the file "untitled" by
# "anonymous" — and that is what a browser tab, a print queue and a search
# result for the PDF then show.  This is the one place Hebrew must NOT go through
# heb(): properties are plain text the viewer lays out itself, so they stay in
# logical order.
c.setTitle(f'לוח טהרה {heb_year(YEAR)} · Tahara Calendar {YEAR}')
c.setAuthor(SITE_NAME)
c.setCreator(SITE_NAME)
c.setSubject(f'לוח טהרה להדפסה לשנת {heb_year(YEAR)} — printable taharas hamishpacha '
             f'calendar for {YEAR}. Free, from {SITE_NAME}.')
c.setKeywords('לוח טהרה, טהרת המשפחה, וסתות, luach tahara, '
              'taharas hamishpacha calendar, vesos')

hy0 = PAGE_H - MARGIN - HEADER_H
c.setFillColor(HEADER_BG); c.rect(MARGIN, hy0, INNER_W, HEADER_H, fill=1, stroke=0)
c.setFillColor(HEADER_TX); c.setFont('Deja-B', 10.5)
c.drawString(MARGIN + 10, hy0 + 4.5, "TAHARA CALENDAR")
c.setFont(HEB_BF, hsz(10.5))
c.drawRightString(MARGIN + INNER_W - 10, hy0 + 4.5, heb(heb_year(YEAR)) + f"  ·  {YEAR}")
title = heb('לוח טהרה')
ded   = heb("מופץ לזכות הרבים לעילוי נשמת הרה''צ ר' דוד בן הרה''ג ר' שמעון זצ''ל")
sep   = "   ·   "
dw = hwidth(ded, 6.5)
sw = pdfmetrics.stringWidth(sep, 'Deja', 8)
tw = hwidth(title, 10.5, bold=True)
gl = MARGIN + INNER_W/2 - (tw+sw+dw)/2
c.setFont(HEB_F, hsz(6.5));   c.drawString(gl, hy0 + 5, ded)
c.setFont('Deja', 8);         c.drawString(gl + dw, hy0 + 5, sep)
c.setFont(HEB_BF, hsz(10.5)); c.drawString(gl + dw + sw, hy0 + 4.5, title)

for ri, (hy, hm) in enumerate(ROW_ORDER):
    row_top = GRID_TOP - ri*ROW_H
    row_bot = row_top - ROW_H
    is_sample = (ri == SAMPLE_ROW_INDEX)
    mlen = month_len(hy, hm)

    for day in range(1, 31):
        cx = GRID_X + (30 - day)*DAY_W
        r_ins = EDGE if day == 1 else INTRA
        l_ins = EDGE if day >= mlen else INTRA
        if day > mlen: l_ins = r_ins = EDGE

        cell_x = cx + l_ins
        cell_y = row_bot + V_INSET
        cell_w = DAY_W - l_ins - r_ins
        cell_h = ROW_H - 2*V_INSET

        if day > mlen:
            c.saveState()
            c.clipPath(round_path(c, cell_x, cell_y, cell_w, cell_h, RAD), stroke=0, fill=0)
            c.setFillColor(PHANTOM); c.rect(cell_x, cell_y, cell_w, cell_h, fill=1, stroke=0)
            c.restoreState()
            c.setStrokeColor(CELL_BORDER); c.setLineWidth(0.4)
            c.line(cell_x + 2, cell_y + 2, cell_x + cell_w - 2, cell_y + cell_h - 2)
            c.line(cell_x + 2, cell_y + cell_h - 2, cell_x + cell_w - 2, cell_y + 2)
            c.roundRect(cell_x, cell_y, cell_w, cell_h, RAD, fill=0, stroke=1)
            continue

        g  = dates.HebrewDate(hy, hm, day)
        gd = g.to_pydate()
        is_shab = (gd.weekday() == 5)
        fest  = g.festival(israel=False, hebrew=True)
        is_yt = (hm, day) in YOM_TOV

        if is_sample:   nfill, dfill = SAMP_NIGHT, SAMP_DAY
        elif is_yt:     nfill, dfill = YT_NIGHT, YT_DAY
        elif is_shab:   nfill, dfill = SHAB_NIGHT, SHAB_DAY
        else:           nfill, dfill = NIGHT_TINT, REG_DAY

        draw_onah_areas(c, cell_x, cell_y, cell_w, cell_h, RAD, nfill, dfill)
        c.setStrokeColor(CELL_BORDER); c.setLineWidth(0.5)
        c.roundRect(cell_x, cell_y, cell_w, cell_h, RAD, fill=0, stroke=1)

        c.setFillColor(WEEKDAY_COL); c.setFont('Deja', 4.5)
        c.drawString(cell_x + 1, cell_y + cell_h - 5.8, WD[gd.weekday()])
        c.setFillColor(CIVIL_DIM); c.setFont('DejaC', 3.8)
        c.drawRightString(cell_x + cell_w - 1, cell_y + cell_h - 5.8,
                          f"{gd.day:02d}/{gd.month:02d}")
        c.setFillColor(GIM_DATE); c.setFont(HEB_F, hsz(6.4))
        c.drawString(cell_x + 1.5, cell_y + 2, gim(day))

        if gd.weekday() in (5, 6) and not is_yt:
            try:
                ps = parshios.getparsha_string(g, israel=False, hebrew=True)
            except Exception:
                ps = None
            if ps:
                draw_day_label(c, ps, 4.8, PARSHA_COL, cell_x, cell_y, cell_w, cell_h)

        if is_yt:
            draw_day_label(c, YT_LABEL.get(fest, fest or ''), 4.2, YT_TEXT,
                           cell_x, cell_y, cell_w, cell_h)

        if is_sample:
            nm = SAMPLE_ANN.get((day, 'night'))
            if nm:
                c.setFillColor(SAMPLE_MARK); c.setFont(HEB_BF, hsz(6))
                c.drawCentredString(cell_x + cell_w * 0.35, cell_y + cell_h * 0.58, heb(nm))
            dm = SAMPLE_ANN.get((day, 'day'))
            if dm:
                c.setFillColor(SAMPLE_MARK); c.setFont(HEB_BF, hsz(6))
                c.drawRightString(cell_x + cell_w - 1.5, cell_y + 2, heb(dm))

    lx = GRID_X + 30*DAY_W
    c.setFillColor(SAMP_DAY if is_sample else LABEL_BG)
    c.rect(lx, row_bot, LABEL_W, ROW_H, fill=1, stroke=0)
    c.setStrokeColor(LABEL_BORD); c.setLineWidth(0.6)
    c.rect(lx, row_bot, LABEL_W, ROW_H, fill=0, stroke=1)
    hname = dates.HebrewDate(hy, hm, 1).month_name(hebrew=True)
    ename = dates.HebrewDate(hy, hm, 1).month_name()
    c.setFillColor(MONTH_HE); c.setFont(HEB_BF, hsz(11))
    c.drawRightString(lx + LABEL_W - 4, row_top - 12.5, heb(hname))
    c.setFillColor(MONTH_EN); c.setFont('Deja', 7)
    c.drawRightString(lx + LABEL_W - 4, row_top - 22, f'{ename} {hy}' if is_sample else ename)
    # Month length is the datum needed to follow the next row in the same column.
    c.setFont('Deja', 6)
    c.drawString(lx + 4, row_bot + 4, f'{mlen} days')
    c.setFont(HEB_F, hsz(6.5))
    c.drawRightString(lx + LABEL_W - 4, row_bot + 4, heb('חסר' if mlen == 29 else 'מלא'))
    if is_sample:
        c.setFillColor(HexColor('#A04000')); c.setFont(HEB_BF, hsz(6.5))
        c.drawString(lx + 3, row_top - 10, heb('דוגמה'))

# A key stays with the grid when it is posted separately from the instructions.
c.setFillColor(MONTH_HE); c.setFont('Deja-B', 6.6)
c.drawString(MARGIN, MARGIN + 2, "Above the diagonal: night   /   Below: day     ·     Yellow Elul row: sample marks")
c.setFont(HEB_BF, hsz(7.5))
c.drawRightString(PAGE_W - MARGIN, MARGIN + 2, heb('מעל הקו האלכסוני — עונת לילה   /   מתחתיו — עונת יום     ·     בשורת אלול הצהובה — סימנים לדוגמה'))
c.setFont('Deja', 6.4)
c.drawCentredString(PAGE_W / 2, MARGIN + 2, SITE_NAME)

# ================= PAGE 2 =================
c.showPage()
P2T = 22
yt0 = PAGE_H - MARGIN - P2T
c.setFillColor(HEADER_BG); c.rect(MARGIN, yt0, INNER_W, P2T, fill=1, stroke=0)
c.setFillColor(HEADER_TX)
c.setFont(HEB_BF, hsz(12))
c.drawRightString(MARGIN + INNER_W - 12, yt0 + 6.5, heb('הוראות שימוש'))
c.setFont('Deja-B', 12)
c.drawString(MARGIN + 12, yt0 + 6.5, "INSTRUCTIONS FOR USE")

SUB   = MONTH_HE; BODY = HexColor('#2F3942')
ANN   = SAMPLE_MARK; GROUP = HexColor('#37474F')
GAP   = 18
COLW  = (INNER_W - GAP) / 2
HE_R  = MARGIN + INNER_W - 10
EN_L  = MARGIN + 10

bw, bh = 42, 54
bx = MARGIN + INNER_W/2 - bw/2
by = yt0 - 12 - bh
draw_onah_areas(c, bx, by, bw, bh, 4, NIGHT_TINT, WHITE)
c.setStrokeColor(HexColor('#5A6B7C')); c.setLineWidth(0.9)
c.roundRect(bx, by, bw, bh, 4, fill=0, stroke=1)
# Enlarge one actual entry from the yellow Elul row.
example_date = dates.HebrewDate(YEAR - 1, 6, 8)
example_civil = example_date.to_pydate()
c.setFillColor(WEEKDAY_COL); c.setFont('Deja', 6)
c.drawString(bx+4, by+bh-10, WD[example_civil.weekday()])
c.setFillColor(CIVIL_DIM); c.setFont('DejaC', 5)
c.drawRightString(bx+bw-4, by+bh-10, example_civil.strftime('%d/%m'))
c.setFillColor(GIM_DATE); c.setFont(HEB_F, hsz(7))
c.drawString(bx+4, by+5, gim(example_date.day))
c.setFillColor(ANN); c.setFont(HEB_BF, hsz(8))
c.drawCentredString(bx+bw*0.35, by+bh*0.58, heb(SAMPLE_ANN[example_date.day, 'night']))
c.setFillColor(BODY); c.setFont(HEB_BF, hsz(7.5))
c.drawString(bx+bw+8, by+bh*0.78, heb('עונת לילה'))
c.drawString(bx+bw+8, by+bh*0.20, heb('עונת יום'))
c.setFont('Deja-B', 7.5)
c.drawRightString(bx-8, by+bh*0.78, "Night onah")
c.drawRightString(bx-8, by+bh*0.20, "Day onah")
c.setStrokeColor(HexColor('#999999')); c.setLineWidth(0.4)
c.line(bx+bw, by+bh*0.80, bx+bw+6, by+bh*0.80)
c.line(bx+bw, by+bh*0.20, bx+bw+6, by+bh*0.20)
c.line(bx-6, by+bh*0.80, bx, by+bh*0.80)
c.line(bx-6, by+bh*0.20, bx, by+bh*0.20)

col_top = by - 14

def he_sub(t, y, sz=11):
    c.setFillColor(SUB); c.setFont(HEB_BF, hsz(sz)); c.drawRightString(HE_R, y, heb(t)); return y - 13.5
def he_line(t, y, sz=8.5, ind=0, col=None):
    c.setFillColor(col or BODY); c.setFont(HEB_F, hsz(sz)); c.drawRightString(HE_R-ind, y, heb(t)); return y - 11
def he_group(t, y):
    c.setFillColor(GROUP); c.setFont(HEB_BF, hsz(9)); c.drawRightString(HE_R, y, heb(t)); return y - 12
def he_mark(sym, name, desc, y):
    c.setFillColor(ANN); c.setFont(HEB_BF, hsz(9.5)); c.drawRightString(HE_R, y, heb(sym))
    c.setFillColor(SUB); c.setFont(HEB_BF, hsz(8.5)); c.drawRightString(HE_R-15, y, heb(name))
    y -= 10
    c.setFillColor(BODY); c.setFont(HEB_F, hsz(8.5)); c.drawRightString(HE_R-15, y, heb(desc))
    return y - 11.5

def en_sub(t, y, sz=11):
    c.setFillColor(SUB); c.setFont('Deja-B', sz); c.drawString(EN_L, y, t); return y - 13.5
def en_line(t, y, sz=8.5, ind=0, col=None):
    c.setFillColor(col or BODY); c.setFont('Deja', sz); c.drawString(EN_L+ind, y, t); return y - 11
def en_group(t, y):
    c.setFillColor(GROUP); c.setFont('Deja-B', 9); c.drawString(EN_L, y, t); return y - 12
def en_mark(hebrew_mark, sym, name, desc, y):
    c.setFillColor(ANN); c.setFont(HEB_BF, hsz(10)); c.drawString(EN_L, y, heb(hebrew_mark))
    c.setFillColor(SUB); c.setFont('Deja-B', 8.5); c.drawString(EN_L+15, y, f"{sym}  {name}")
    y -= 10
    c.setFillColor(BODY); c.setFont('Deja', 8.5); c.drawString(EN_L+15, y, desc)
    return y - 11.5

y = col_top
y = he_sub('מבנה הלוח', y)
for t in ['היום העברי מתחיל בשקיעת החמה, בערב שלפני התאריך הלועזי שבמשבצת.',
          'בעונת לילה כותבים בשטח המוצל שמעל הקו האלכסוני, ובעונת יום מתחת לקו.',
          "יום השבוע באותיות לועזיות למעלה משמאל; הפרשה ביום א' ובשבת קודש.",
          'התאריך העברי קטן למטה משמאל; התאריך הלועזי למעלה מימין.',
          'שבת קודש מסומנת בצבע חול ויום טוב בסגול בהיר.',
          'הסימנים שבשורת אלול הצהובה הם דוגמאות נפרדות לצורת הרישום.']:
    y = he_line(t, y)
y -= 4
y = he_sub('סימונים', y)
y = he_group('רישום — מה שכותבים בשעת מעשה', y)
y = he_mark("ר'", 'ראיה', "כשרואה ראיה — אות ר' בחלק הלילה או היום, כפי שעת הראיה.", y)
y = he_mark("ה'", 'הפסק טהרה', "ביום שעשתה הפסק טהרה — אות ה'.  (בשבעה נקיים אין צורך.)", y)
y = he_mark("ט'", 'טבילה', "בליל הטבילה — אות ט' בחלק הלילה.", y)
y -= 2
y = he_group('וסתות — ימי החשש (לסמנם מראש מן הראיה האחרונה)', y)
y = he_mark("ב'", 'יום הל\' ויום הל"א',
            'מיום הראיה: יום הל\' ויום הל"א — שניהם ימי חשש, לסמן שניהם.', y)
y = he_mark("ח'", 'וסת החודש', "אותו תאריך בחודש הבא, אם ישנו — אות ח'.", y)
y = he_mark("פ'", 'וסת ההפלגה', 'מספר ימי ההפלגה — אות פ\' עם המספר (כגון "פ 28").', y)
y = he_line("החשבון מתחיל מיום הראיה עצמו, והוא יום א' למנין.", y, 8.2)
y = he_line('בכל וסת — תפרוש באותה עונה של הראיה; גדרי הפרישה — אצל מורה הוראה.', y, 8.2)
he_end = y

y = col_top
y = en_sub("Calendar Structure", y)
for t in ["The Hebrew day begins at sunset (shkiah) on the evening before the civil date shown.",
          "Write above the diagonal in the shaded area for night, or below it for day.",
          "Weekday in English, top-left;  parsha on Sunday and Shabbos.",
          "Hebrew date small, bottom-left;  civil date, top-right.",
          "Tan marks Shabbos. Pale purple marks Yom Tov.",
          "The printed marks in the yellow Elul row are separate examples."]:
    y = en_line(t, y)
y -= 4
y = en_sub("Markings", y)
y = en_group("Recording — what you write as it happens", y)
y = en_mark("ר", "R", "Re'iyah", "When she sees re'iyah — mark it in the night or day half.", y)
y = en_mark("ה", "H", "Hefsek Taharah", "On the day of the hefsek — mark it.  (Clean days need no mark.)", y)
y = en_mark("ט", "T", "Tevilah", "On the night of tevilah — mark it in the night half.", y)
y -= 2
y = en_group("Vesos — days to watch (marked ahead from the last re'iyah)", y)
y = en_mark("ב", "B", "Day 30 and day 31",
            "Counting from the re'iyah itself: mark both days.", y)
y = en_mark("ח", "C", "Veset HaChodesh", "The same Hebrew date as the previous re'iyah, when it exists.", y)
y = en_mark("פ", "P", "Haflagah", 'The interval in days — mark it with the number (e.g. "28").', y)
y = en_line("The count starts from the day of the re'iyah itself, which is day 1.", y, 8.2)
y = en_line("On each veset be poresh the matching onah; ask a Rav for its scope.", y, 8.2)
en_end = y

# The three closing boxes have fixed heights, and the two text columns above them
# end wherever they end.  Split whatever vertical space is left over the four gaps
# (above each box and below the last) so page 2 fills the sheet, instead of the
# boxes bunching at the top with a third of the page blank underneath.
rh, kh, nh = 61, 61, 30
_top   = min(he_end, en_end)
_slack = (_top - MARGIN) - (rh + kh + nh)
GAP2   = max(10, _slack / 4.0)   # floor keeps the boxes apart if the columns grow

ry = _top - GAP2 - rh
c.setFillColor(HexColor('#FFF8E1')); c.rect(MARGIN, ry, INNER_W, rh, fill=1, stroke=0)
c.setStrokeColor(HexColor('#A04000')); c.setLineWidth(1.0)
c.rect(MARGIN, ry, INNER_W, rh, fill=0, stroke=1)
c.setFillColor(HexColor('#A04000')); c.setFont(HEB_BF, hsz(9.5))
c.drawRightString(HE_R, ry + rh - 12, heb('כלל הלוח — למצוא את ימי הוסת בנקל'))
c.setFont('Deja-B', 9.5)
c.drawString(EN_L, ry + rh - 12, "The rule of this luach — finding the veset days at a glance")
c.setFillColor(BODY); c.setFont(HEB_F, hsz(8.2))
c.drawRightString(HE_R, ry + rh - 24, heb('אותו תאריך בחודש הבא, אם ישנו, נמצא באותו טור בשורה שמתחת לראיה.'))
c.drawRightString(HE_R, ry + rh - 34, heb('אם חודש הראיה חסר, תאריך זה הוא יום הל׳ ויום הל״א למחרתו. אם הוא מלא, הרי זה יום הל״א ויום הל׳ לפניו.'))
c.drawRightString(HE_R, ry + rh - 44, heb('יש לסמן את שניהם. מונים מימין לשמאל, ובסוף שורה ממשיכים לשורה הבאה ומדלגים על משבצת מחוקה.'))
c.drawRightString(HE_R, ry + rh - 54, heb('אם אין אותו תאריך בחודש הבא, נכון לשאול אצל מורה הוראה כיצד לנהוג.'))
c.setFont('Deja', 8.2)
c.drawString(EN_L, ry + rh - 24, "When the Hebrew date exists next month, find it directly below the re'iyah.")
c.drawString(EN_L, ry + rh - 34, "After a 29-day month it is day 30 (31 follows). After a 30-day month it is day 31 (30 precedes).")
c.drawString(EN_L, ry + rh - 44, "Mark both. Count right to left, skip crossed-out spaces and continue on the next row.")
c.drawString(EN_L, ry + rh - 54, "If that date is absent next month, ask a Rav how to proceed.")
ky = ry - GAP2 - kh
c.setStrokeColor(HexColor('#5A6B7C')); c.setLineWidth(0.8)
c.rect(MARGIN, ky, INNER_W, kh, fill=0, stroke=1)
c.setFillColor(SUB); c.setFont(HEB_BF, hsz(9))
c.drawRightString(HE_R, ky + kh - 12, heb('רישום מן השנה שעברה (למלא בכתב יד)'))
c.setFont('Deja-B', 9)
c.drawString(EN_L, ky + kh - 12, "Record carried over from last year (fill in by hand)")
fields_he = ['הראיה האחרונה — תאריך ועונה:', 'ההפלגה האחרונה — מספר ימים:', 'וסת קבוע (אם יש):']
fields_en = ["Last re'iyah — date & onah:", "Last haflagah — no. of days:", "Kavua veset (if any):"]
fw = (INNER_W - 24) / 3
for i in range(3):
    fx = MARGIN + 12 + i*fw
    c.setFillColor(BODY); c.setFont('Deja', 8)
    c.drawString(fx, ky + 35, fields_en[i])
    c.setFont(HEB_F, hsz(8))
    c.drawRightString(fx + fw - 14, ky + 35, heb(fields_he[i]))
    c.setStrokeColor(HexColor('#9AA3AC')); c.setLineWidth(0.6)
    c.line(fx, ky + 10, fx + fw - 14, ky + 10)
ny = ky - GAP2 - nh
c.setFillColor(HexColor('#EFF3F7')); c.rect(MARGIN, ny, INNER_W, nh, fill=1, stroke=0)
c.setStrokeColor(HexColor('#5A6B7C')); c.setLineWidth(1.0)
c.rect(MARGIN, ny, INNER_W, nh, fill=0, stroke=1)
c.setFillColor(HexColor('#2F4A66')); c.setFont(HEB_BF, hsz(8.5))
c.drawRightString(HE_R, ny + nh - 10, heb('הדרכה'))
c.setFont('Deja-B', 8.5)
c.drawString(EN_L, ny + nh - 10, "Guidance")
c.setFillColor(HexColor('#2F2F2F')); c.setFont(HEB_F, hsz(8.2))
_he_txt = heb('בכל ספק או דבר שאינו ברור — נכון לשאול אצל רב מורה הוראה.   לשאלות:')
c.drawRightString(HE_R, ny + 7, _he_txt)
_he_w = hwidth(_he_txt, 8.2)
c.setFont('Deja', 8.2)
c.drawRightString(HE_R - _he_w - 4, ny + 7, QUESTIONS_TEL)
c.drawString(EN_L, ny + 7, "For anything unclear or in doubt, it is best to ask a Rav.   Questions: " + QUESTIONS_TEL)

c.save()
print(f"Wrote {out}  ({os.path.getsize(out)} bytes)  rows={N_ROWS}  row_h={ROW_H:.1f}pt  day_w={DAY_W:.1f}pt")
