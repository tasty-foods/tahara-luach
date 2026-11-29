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
# Where the luach is published; goes into the PDF's document properties only.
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
MARGIN   = 7
HEADER_H = 16
INNER_W  = PAGE_W - 2*MARGIN
LABEL_W  = 52
GRID_X   = MARGIN
DAY_W    = (INNER_W - LABEL_W) / 30.0

GRID_TOP = PAGE_H - MARGIN - HEADER_H - 2
GRID_BOT = MARGIN

ROW_ORDER = [(YEAR-1, 6)] + [(YEAR, m) for m in year_months(YEAR)]
SAMPLE_ROW_INDEX = 0
N_ROWS = len(ROW_ORDER)
ROW_H  = (GRID_TOP - GRID_BOT) / N_ROWS

NIGHT_TINT = HexColor('#EDEFF2'); REG_DAY = WHITE
SHAB_NIGHT = HexColor('#F2E8D6'); SHAB_DAY = HexColor('#FBF6EE')
YT_NIGHT   = HexColor('#EAE2F1'); YT_DAY   = HexColor('#F7F3FB')
SAMP_NIGHT = HexColor('#FFF0B5'); SAMP_DAY = HexColor('#FFF9DA')

CELL_BORDER = HexColor('#AEB6BE'); DIVIDER = HexColor('#C2C7CD')
PHANTOM     = HexColor('#F0F0F0')
GIM_DATE    = HexColor('#7C848D'); WEEKDAY_COL = HexColor('#4A535C')
PARSHA_COL  = HexColor('#7A3B3B'); CIVIL_DIM   = HexColor('#969FA8')
YT_TEXT     = HexColor('#6B4FA0'); SAMPLE_TXT  = HexColor('#000000')
HEADER_BG   = HexColor('#5A6B7C'); HEADER_TX   = HexColor('#FFFFFF')
LABEL_BG    = HexColor('#F4F6F8'); LABEL_BORD  = HexColor('#5A6B7C')
MONTH_HE    = HexColor('#1A237E'); MONTH_EN    = HexColor('#555555')
YEAR_TX     = HexColor('#777777')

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

OUT_DIR = os.environ.get('OUT_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))
out = os.path.join(OUT_DIR, f'Tahara_Calendar_{YEAR}.pdf')
os.makedirs(OUT_DIR, exist_ok=True)
c = canvas.Canvas(out, pagesize=landscape(A4))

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
        mid    = cell_y + cell_h/2

        if day > mlen:
            c.saveState()
            c.clipPath(round_path(c, cell_x, cell_y, cell_w, cell_h, RAD), stroke=0, fill=0)
            c.setFillColor(PHANTOM); c.rect(cell_x, cell_y, cell_w, cell_h, fill=1, stroke=0)
            c.restoreState()
            c.setStrokeColor(CELL_BORDER); c.setLineWidth(0.4)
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

        gcol = SAMPLE_TXT if is_sample else GIM_DATE
        ccol = SAMPLE_TXT if is_sample else CIVIL_DIM

        c.saveState()
        c.clipPath(round_path(c, cell_x, cell_y, cell_w, cell_h, RAD), stroke=0, fill=0)
        c.setFillColor(nfill); c.rect(cell_x, mid, cell_w, cell_h/2, fill=1, stroke=0)
        c.setFillColor(dfill); c.rect(cell_x, cell_y, cell_w, cell_h/2, fill=1, stroke=0)
        c.restoreState()
        c.setStrokeColor(DIVIDER); c.setLineWidth(0.5)
        c.line(cell_x, mid, cell_x + cell_w, mid)
        c.setStrokeColor(CELL_BORDER); c.setLineWidth(0.5)
        c.roundRect(cell_x, cell_y, cell_w, cell_h, RAD, fill=0, stroke=1)

        c.setFillColor(WEEKDAY_COL); c.setFont('Deja', 4.5)
        c.drawString(cell_x + 1.5, cell_y + cell_h - 7.5, WD[gd.weekday()])
        c.setFillColor(ccol); c.setFont('DejaC', 3.1)
        c.drawRightString(cell_x + cell_w - 1.5, cell_y + cell_h - 7.5,
                          f"{gd.day:02d}/{gd.month:02d}")
        c.setFillColor(gcol); c.setFont(HEB_F, hsz(5.4))
        c.drawString(cell_x + 2, cell_y + 2.5, gim(day))

        if gd.weekday() in (5, 6) and not is_yt:
            try:
                ps = parshios.getparsha_string(g, israel=False, hebrew=True)
            except Exception:
                ps = None
            if ps:
                pd = heb(ps); fs = 4.8
                while fs > 3.0 and hwidth(pd, fs) > cell_w - 2:
                    fs -= 0.1
                c.setFillColor(PARSHA_COL); c.setFont(HEB_F, hsz(fs))
                c.drawCentredString(cell_x + cell_w/2, mid - 6.5, pd)

        if is_yt:
            c.setFillColor(YT_TEXT); c.setFont(HEB_F, hsz(4.2))
            c.drawCentredString(cell_x + cell_w/2, mid - 6.5,
                                heb(YT_LABEL.get(fest, fest or '')))

        if is_sample:
            nm = SAMPLE_ANN.get((day, 'night'))
            if nm:
                c.setFillColor(SAMPLE_TXT); c.setFont(HEB_BF, hsz(6))
                c.drawCentredString(cell_x + cell_w/2, mid + 1.5, heb(nm))
            dm = SAMPLE_ANN.get((day, 'day'))
            if dm:
                c.setFillColor(SAMPLE_TXT); c.setFont(HEB_BF, hsz(6))
                c.drawCentredString(cell_x + cell_w/2, cell_y + 6.5, heb(dm))

    lx = GRID_X + 30*DAY_W
    c.setFillColor(SAMP_DAY if is_sample else LABEL_BG)
    c.rect(lx, row_bot, LABEL_W, ROW_H, fill=1, stroke=0)
    c.setStrokeColor(LABEL_BORD); c.setLineWidth(0.6)
    c.rect(lx, row_bot, LABEL_W, ROW_H, fill=0, stroke=1)
    midL = row_bot + ROW_H/2
    hname = dates.HebrewDate(hy, hm, 1).month_name(hebrew=True)
    ename = dates.HebrewDate(hy, hm, 1).month_name()
    c.setFillColor(MONTH_HE); c.setFont(HEB_BF, hsz(11))
    c.drawString(lx + 4, midL + 1.5, heb(hname))
    c.setFillColor(MONTH_EN); c.setFont('Deja', 7)
    c.drawString(lx + 4, midL - 9, ename)
    c.setFillColor(YEAR_TX); c.setFont('Deja', 6)
    c.drawRightString(lx + LABEL_W - 3, row_bot + 2.5, str(hy))
    if is_sample:
        c.setFillColor(HexColor('#A04000')); c.setFont(HEB_BF, hsz(6.5))
        c.drawRightString(lx + LABEL_W - 3, row_bot + ROW_H - 9, heb('דוגמה'))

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

SUB   = HexColor('#1A237E'); BODY = HexColor('#2F3942')
ANN   = HexColor('#0D47A1'); GROUP = HexColor('#37474F')
GAP   = 18
COLW  = (INNER_W - GAP) / 2
HE_R  = MARGIN + INNER_W - 10
EN_L  = MARGIN + 10

bw, bh = 118, 46
bx = MARGIN + INNER_W/2 - bw/2
by = yt0 - 12 - bh
c.saveState()
c.clipPath(round_path(c, bx, by, bw, bh, 4), stroke=0, fill=0)
c.setFillColor(NIGHT_TINT); c.rect(bx, by+bh/2, bw, bh/2, fill=1, stroke=0)
c.setFillColor(WHITE);      c.rect(bx, by, bw, bh/2, fill=1, stroke=0)
c.restoreState()
c.setStrokeColor(DIVIDER); c.setLineWidth(0.6); c.line(bx, by+bh/2, bx+bw, by+bh/2)
c.setStrokeColor(HexColor('#5A6B7C')); c.setLineWidth(0.9)
c.roundRect(bx, by, bw, bh, 4, fill=0, stroke=1)
c.setFillColor(WEEKDAY_COL); c.setFont('Deja', 6); c.drawString(bx+4, by+bh-10, "TUE")
c.setFillColor(CIVIL_DIM); c.setFont('DejaC', 5); c.drawRightString(bx+bw-4, by+bh-10, "18/08")
c.setFillColor(GIM_DATE); c.setFont(HEB_F, hsz(7)); c.drawString(bx+4, by+5, gim(18))
c.setFillColor(ANN); c.setFont(HEB_BF, hsz(8))
c.drawCentredString(bx+bw*0.5, by+bh*0.62, heb('ר'))
c.drawCentredString(bx+bw*0.5, by+bh*0.18, heb('ה'))
c.setFillColor(BODY); c.setFont(HEB_BF, hsz(7.5))
c.drawString(bx+bw+8, by+bh*0.68, heb('עונת לילה'))
c.drawString(bx+bw+8, by+bh*0.20, heb('עונת יום'))
c.setFont('Deja-B', 7.5)
c.drawRightString(bx-8, by+bh*0.68, "Night onah")
c.drawRightString(bx-8, by+bh*0.20, "Day onah")
c.setStrokeColor(HexColor('#999999')); c.setLineWidth(0.4)
c.line(bx+bw, by+bh*0.70, bx+bw+6, by+bh*0.70)
c.line(bx+bw, by+bh*0.20, bx+bw+6, by+bh*0.20)
c.line(bx-6, by+bh*0.70, bx, by+bh*0.70)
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
def en_mark(sym, name, desc, y):
    c.setFillColor(ANN); c.setFont('Deja-B', 9.5); c.drawString(EN_L, y, sym)
    c.setFillColor(SUB); c.setFont('Deja-B', 8.5); c.drawString(EN_L+15, y, name)
    y -= 10
    c.setFillColor(BODY); c.setFont('Deja', 8.5); c.drawString(EN_L+15, y, desc)
    return y - 11.5

y = col_top
y = he_sub('מבנה הלוח', y)
for t in ['כל משבצת היא יום אחד, המתחיל משקיעת החמה.',
          'החלק העליון — עונת לילה; החלק התחתון — עונת יום.',
          "יום השבוע באותיות לועזיות למעלה משמאל; הפרשה ביום א' ובשבת קודש.",
          'התאריך העברי קטן למטה משמאל; התאריך הלועזי למעלה מימין.',
          'את הסימן תכתוב בתוך החלק של העונה שבה אירע הדבר.']:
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
y = he_mark("ח'", 'וסת החודש', "אותו יום בחודש שראתה בחודש הקודם — אות ח'.", y)
y = he_mark("פ'", 'וסת ההפלגה', 'מספר ימי ההפלגה — אות פ\' עם המספר (כגון "פ 28").', y)
y = he_line("החשבון מתחיל מיום הראיה עצמו, והוא יום א' למנין.", y, 8.2)
y = he_line('בכל וסת — תפרוש באותה עונה של הראיה; גדרי הפרישה — אצל מורה הוראה.', y, 8.2)
he_end = y

y = col_top
y = en_sub("Calendar Structure", y)
for t in ["Each cell is one Hebrew day, beginning at sunset (shkiah).",
          "Upper half — Night onah;  lower half — Day onah.",
          "Weekday in English, top-left;  parsha on Sunday and Shabbos.",
          "Hebrew date small, bottom-left;  civil date, top-right.",
          "Write the marking inside the half of the onah it occurred in."]:
    y = en_line(t, y)
y -= 4
y = en_sub("Markings", y)
y = en_group("Recording — what you write as it happens", y)
y = en_mark("R", "Re'iyah", "When she sees re'iyah — mark it in the night or day half.", y)
y = en_mark("H", "Hefsek Taharah", "On the day of the hefsek — mark it.  (Clean days need no mark.)", y)
y = en_mark("T", "Tevilah", "On the night of tevilah — mark it in the night half.", y)
y -= 2
y = en_group("Vesos — days to watch (marked ahead from the last re'iyah)", y)
y = en_mark("B", "Day 30 and day 31",
            "Counting from the re'iyah itself: mark both days.", y)
y = en_mark("C", "Veset HaChodesh", "The same Hebrew date as the previous re'iyah.", y)
y = en_mark("P", "Haflagah", 'The interval in days — mark it with the number (e.g. "28").', y)
y = en_line("The count starts from the day of the re'iyah itself, which is day 1.", y, 8.2)
y = en_line("On each veset be poresh the matching onah; ask a Rav for its scope.", y, 8.2)
en_end = y

# The three closing boxes have fixed heights, and the two text columns above them
# end wherever they end.  Split whatever vertical space is left over the four gaps
# (above each box and below the last) so page 2 fills the sheet, instead of the
# boxes bunching at the top with a third of the page blank underneath.
rh, kh, nh = 48, 42, 26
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
c.drawRightString(HE_R, ry + rh - 24, heb('המשבצת שמתחת לראיה — אותו מקום בשורה הבאה — היא תמיד אותו יום בחודש, והיא וסת החודש.'))
c.drawRightString(HE_R, ry + rh - 34, heb('בחודש חסר היא יום הל\' מן הראיה, ויום הל"א הוא המשבצת שמשמאלה;'))
c.drawRightString(HE_R, ry + rh - 44, heb('ובחודש מלא היא יום הל"א, ויום הל\' הוא המשבצת שמימינה. ויש לסמן שניהם.'))
c.setFont('Deja', 8.2)
c.drawString(EN_L, ry + rh - 24, "The cell directly below a re'iyah — same place, next row — is always the same")
c.drawString(EN_L, ry + rh - 34, "Hebrew date, i.e. the Veset HaChodesh. In a 29-day month it is day 30 and day 31")
c.drawString(EN_L, ry + rh - 44, "is the cell left of it; in a 30-day month it is day 31, day 30 right of it. Mark both.")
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
    c.setFillColor(BODY); c.setFont('Deja', 7)
    c.drawString(fx, ky + 17, fields_en[i])
    c.setFont(HEB_F, hsz(7))
    c.drawRightString(fx + fw - 14, ky + 17, heb(fields_he[i]))
    c.setStrokeColor(HexColor('#9AA3AC')); c.setLineWidth(0.6)
    c.line(fx, ky + 8, fx + fw - 14, ky + 8)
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
