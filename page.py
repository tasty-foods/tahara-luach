"""Rendering the public pages, the sitemap and robots.txt.

Shared by app.py (the live service) and export_static.py (the static export), so
the two can never show different content.  Deliberately free of any web framework
import — the static export must work with only the core requirements.
"""
import io
import json
import os
import re
from html import escape, unescape
from urllib.parse import quote, urljoin
from pyluach.dates import HebrewDate

from hebyear import heb_year, current_year  # noqa: F401  (re-exported for app.py)

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, 'templates')

# Absolute origin + path the site is served from, no trailing slash.  Canonical
# tags, hreflang, the sitemap and og:image all need absolute URLs, so this has to
# be right or Google quietly indexes nothing useful.
SITE_URL = os.environ.get('SITE_URL', 'https://hluach.org')

QUESTIONS_TEL = "+32 491 28 03 50"

# Google Search Console verification token, from the "HTML tag" method — paste
# just the content value here (or set GSC_VERIFY) and it renders on both pages.
# Verifying is what unlocks submitting the sitemap and "Request indexing", which
# is by far the fastest route into the index; nothing else here substitutes.
GSC_VERIFY = os.environ.get('GSC_VERIFY', '0CrbzMblGw3tPxyqL1XeqNlRx5ADKzFL_WXpqdG2_34')

# Bing Webmaster Tools verification token, HTML-tag method. Bing matters beyond
# its own search share: Copilot and parts of ChatGPT's live browsing answer from
# Bing's index rather than crawling independently, so this is one of the more
# direct levers for AI-answer-engine visibility, not just classic web search.
BING_VERIFY = os.environ.get('BING_VERIFY', '6F45EE3707AC713E811AB7B99AA27628')

# IndexNow key. Bing, Yandex, Seznam and Naver accept an instant push; Google
# does not participate, so this speeds up everyone except the one that matters
# most. Free, so worth doing anyway.
INDEXNOW_KEY = os.environ.get('INDEXNOW_KEY', 'a7f3c1e94b2d48a6b5e0d9c8f1a24b73')

# How many years the picker offers, relative to current_year().
YEAR_SPAN = (-1, 3)

LANGS = {
    'he': {'tpl': 'index.html', 'path': '/'},
    'en': {'tpl': 'en.html',    'path': '/en/'},
}

# Yiddish is drafted (templates/yi.html) but deliberately kept out of LANGS: it
# is unreviewed machine-drafted text, and this audience — Antwerp Chassidish —
# will notice a wrong register or word immediately. ALL_TEMPLATES resolves the
# template file for any lang render() is asked to produce; LANGS alone drives
# hreflang, the sitemap and robots — so a page rendered via 'yi' can never end
# up cross-linked, indexed or submitted anywhere until someone moves it into
# LANGS on purpose, after a native speaker has actually read it.
ALL_TEMPLATES = {**LANGS, 'yi': {'tpl': 'yi.html', 'path': '/yi-draft/'}}


def _path_for(year, lang, default_year=None):
    """URL path for one (year, language) page.

    The current year's pages live at the clean root paths ('/', '/en/'); every
    other offered year gets its own path ('/5786/', '/5786/en/'). Which years
    are "other" shifts on its own as current_year() moves forward — and
    because export_static.py wipes and fully rebuilds dist/ on every deploy,
    there is never a stale leftover at an old /{year}/ path once that year
    ages out of offered_years().
    """
    suffix = LANGS[lang]['path']
    if year == (default_year or current_year()):
        return suffix
    return f"/{year}" + suffix

# ---------------------------------------------------------------------------
# Haskamos.  EMPTY ON PURPOSE.
#
# A haskama is a real endorsement by a named Rav, so nothing goes in this list
# until a Rav has genuinely seen the luach and agreed to be named. It briefly
# held an entry attributed to "הרב א. קובה" — reverted after the source image
# traced back to a file named like a ChatGPT-generated image, not a scan. That
# doesn't prove it was fabricated, but it's reason enough to not have it live
# on its own name while unresolved. If this Rav is real and did review the
# luach, get the actual signed letter (a photo of the physical page, not a
# re-generated image of it) and it can go back up from that.
#
#   HASKAMOS = [
#       {'name': 'הרב פלוני בן פלוני שליט״א',
#        'role': 'רב דקהל ..., אנטווערפן',
#        'words': 'ראיתי את הלוח ומצאתיו ...'},   # optional
#   ]
HASKAMOS = []

_PH = {
    'he': ('<div class="hask">'
           '<p class="ph">מקום להסכמות רבנים — יתווסף אי״ה.</p>'
           '<p class="ph-en">Haskamos to be added.</p>'
           '</div>'),
    'en': ('<div class="hask">'
           '<p class="ph">No haskamos have been published.</p>'
           '</div>'),
}


def haskamos_html(lang='he'):
    if not HASKAMOS:
        return _PH[lang]

    out = ['<div class="hask-list">']
    for h in HASKAMOS:
        out.append('<div class="hask-item">')
        out.append(f'<b>{escape(h["name"])}</b>')
        if h.get('role'):
            out.append(f'<span class="role">{escape(h["role"])}</span>')
        if h.get('words'):
            out.append(f'<div class="words">{escape(h["words"])}</div>')
        out.append('</div>')
    out.append('</div>')
    return "".join(out)


def offered_years(cur=None):
    cur = cur or current_year()
    return list(range(cur + YEAR_SPAN[0], cur + YEAR_SPAN[1] + 1))


# ---------------------------------------------------------------------------
# structured data

def _strip(html):
    """Visible text of a fragment, for reuse as schema content."""
    txt = re.sub(r'<[^>]+>', ' ', html)
    return re.sub(r'\s+', ' ', unescape(txt)).strip()


def _faq_from(html):
    """Build FAQPage entries from the page's own <details> blocks.

    Parsed out of the rendered markup rather than kept in a second list here —
    a duplicated copy would drift from what the page actually says, and Google
    treats structured data that disagrees with the page as a reason to drop the
    rich result entirely.
    """
    section = re.search(r'<section\b[^>]*\bid="faq"[^>]*>(.*?)</section>', html, re.S)
    if not section:
        return []
    out = []
    for m in re.finditer(r'<details\b[^>]*>(.*?)</details>', section.group(1), re.S):
        body = m.group(1)
        q = re.search(r'<summary\b[^>]*>(.*?)</summary>', body, re.S)
        if not q:
            continue
        answer = _strip(body[q.end():])
        if not answer:
            continue
        out.append({
            "@type": "Question",
            "name": _strip(q.group(1)),
            "acceptedAnswer": {"@type": "Answer", "text": answer},
        })
    return out


def _jsonld(lang, cur, canon, body_html, pdf_href, poster_href):
    site = SITE_URL
    hy = heb_year(cur)
    is_he = lang == 'he'

    name = 'לוח טהרה' if is_he else 'Tahara Calendar'
    desc = ('לוח טהרה להדפסה — שנה שלמה על גליון אחד, לרישום ולסימון ימי הוסת.'
            if is_he else
            'A free printable taharas hamishpacha calendar — a full Hebrew year '
            'on one sheet for recording the days and marking the vesos.')

    graph = [
        {
            "@type": "WebSite",
            "@id": f"{site}/#website",
            "url": f"{site}/",
            "name": name,
            "alternateName": "Luach Tahara",
            "description": desc,
            "inLanguage": ["he", "en"],
        },
        {
            "@type": "WebPage",
            "@id": f"{canon}#webpage",
            "url": canon,
            "name": name,
            "description": desc,
            "isPartOf": {"@id": f"{site}/#website"},
            "inLanguage": lang,
            "primaryImageOfPage": {"@id": f"{canon}#primaryimage"},
        },
        {
            # Scoped to this page's own year, not a site-wide constant — a
            # /5786/ page shows 5786's screenshot, not whatever year is current.
            "@type": "ImageObject",
            "@id": f"{canon}#primaryimage",
            "url": f"{site}/preview/{cur}/page1.jpg",
            "width": 2021,
            "height": 1429,
            "caption": name,
        },
        {
            # The luach itself: a free, downloadable PDF.  isAccessibleForFree
            # plus a zero-price Offer is what makes "free" legible to Google.
            "@type": "CreativeWork",
            "@id": f"{site}/#{cur}-luach",
            "name": (f'לוח טהרה {hy}' if is_he
                     else f'Tahara Calendar {hy} / {cur} — printable PDF'),
            "description": desc,
            "url": canon,
            "inLanguage": ["he", "en"],
            "encodingFormat": "application/pdf",
            "isAccessibleForFree": True,
            "license": f"{site}/",
            "learningResourceType": "Calendar",
            "genre": "Taharas hamishpacha",
            "keywords": ("לוח טהרה, טהרת המשפחה, וסתות, עונה בינונית, וסת החודש, "
                         "הפלגה, taharas hamishpacha calendar, luach tahara, "
                         "niddah calendar, vesos, printable PDF"),
            "offers": {
                "@type": "Offer",
                "price": "0",
                "priceCurrency": "EUR",
                "availability": "https://schema.org/InStock",
            },
            "associatedMedia": [
                {
                    "@type": "MediaObject",
                    "contentUrl": urljoin(canon, href),
                    "encodingFormat": "application/pdf",
                    "name": f"Luach Tahara {hy} / {cur} — {label}",
                }
                for href, label in ((pdf_href, 'A4'), (poster_href, '4 × A4'))
            ],
        },
    ]

    faq = _faq_from(body_html)
    if faq:
        graph.append({
            "@type": "FAQPage",
            "@id": f"{canon}#faq",
            "isPartOf": {"@id": f"{canon}#webpage"},
            "mainEntity": faq,
        })

    doc = {"@context": "https://schema.org", "@graph": graph}
    return ('<script type="application/ld+json">'
            + json.dumps(doc, ensure_ascii=False, separators=(',', ':'))
            + '</script>')


# ---------------------------------------------------------------------------
# rendering

def _whatsapp_url(lang, cur, canon):
    """wa.me deep link with the message pre-filled — a tap instead of copy-paste.

    This audience shares almost everything in WhatsApp groups; a one-tap share
    matches how the link would actually spread, rather than assuming someone
    goes hunting for a copy button.  Yiddish (still a draft, see ALL_TEMPLATES)
    reuses the Hebrew message rather than drafting a third piece of text.
    """
    hy = heb_year(cur)
    if lang == 'en':
        msg = (f"Tahara Calendar {hy} / {cur} — a free printable taharas "
              f"hamishpacha calendar. {canon}")
    else:
        msg = (f'לוח טהרה {hy} — שנה שלמה על גליון אחד, לרישום ולסימון ימי הוסת. '
              f'חינם: {canon}')
    return 'https://wa.me/?text=' + quote(msg)


def render(*, fonts, previews, pdf_url, poster_url, lang='he', cur=None, root='',
           years=None, default_year=None):
    """Fill one (year, language) page.

    fonts       url prefix for the font files, no trailing slash
    previews    url prefix for THIS page's year's preview images, no trailing slash
    pdf_url     url pattern for the calendar, with a {y} placeholder
    poster_url  same, for the poster
    root        prefix back to the site root for navigation and the QR image.
                The web service uses '/'. Static files use '', '../', etc.
    years       editions available in this export, shared by every page
    default_year  edition served at the root
    """
    default_year = default_year or current_year()
    cur = cur or default_year
    years = offered_years(default_year) if years is None else years
    prefix = root.rstrip('/') + '/' if root else ''

    # Static exports may sit in a subdirectory or be opened from disk.
    # Keep navigation inside the same export as its calendar and previews.
    def page_href(year, language):
        path = _path_for(year, language, default_year)
        if root == '/':
            return path
        return prefix + path.lstrip('/') + 'index.html'

    if lang in LANGS:
        canon = SITE_URL + _path_for(cur, lang, default_year)
        alt_lang = 'en' if lang == 'he' else 'he'
        alt_url = page_href(cur, alt_lang)
        share_url = f"{SITE_URL}/{cur}{LANGS[lang]['path']}"
    else:
        # the Yiddish draft: a fixed path, no year variants, no sibling link
        canon = SITE_URL + ALL_TEMPLATES[lang]['path']
        alt_url = ''
        share_url = canon
    hreflang_he = SITE_URL + _path_for(cur, 'he', default_year)
    hreflang_en = SITE_URL + _path_for(cur, 'en', default_year)
    og_image = f"{SITE_URL}/preview/{cur}/og.jpg"

    opts = "\n".join(
        f'<option value="{y}"{" selected" if y == cur else ""}>'
        f'{escape(heb_year(y))} &nbsp;·&nbsp; {y}</option>'
        for y in years)

    current_attr = ' aria-current="page"'
    year_links = '\n'.join(
        f'<a href="{page_href(y, lang)}"'
        f'{current_attr if y == cur else ""}>'
        f'<bdi>{escape(heb_year(y))}</bdi> · <bdi>{y}</bdi></a>'
        for y in years
    ) if lang in LANGS else ''
    civil_span = f'{HebrewDate(cur, 7, 1).to_greg().year}–{HebrewDate(cur, 6, 29).to_greg().year}'
    pdf_href = pdf_url.replace("{y}", str(cur))
    poster_href = poster_url.replace("{y}", str(cur))

    # Read per call, so template edits show up without restarting the server.
    with io.open(os.path.join(TPL, ALL_TEMPLATES[lang]['tpl']), encoding='utf-8') as f:
        page = f.read()
    stylesheet = '_print_site.html' if lang in LANGS else '_style.html'
    with io.open(os.path.join(TPL, stylesheet), encoding='utf-8') as f:
        style = f.read()

    page = (page
            .replace("{{STYLE}}", style)
            .replace("{{OPTIONS}}", opts)
            .replace("{{YEAR_LINKS}}", year_links)
            .replace("{{CIVIL_SPAN}}", civil_span)
            .replace("{{YEAR}}", str(cur))
            .replace("{{HEBYEAR}}", escape(heb_year(cur)))
            .replace("{{HASKAMOS}}", haskamos_html(lang if lang in LANGS else 'he'))
            .replace("{{FONTS}}", fonts)
            .replace("{{PREVIEWS}}", previews)
            .replace("{{SITE}}", SITE_URL)
            .replace("{{CANON}}", canon)
            .replace("{{ALT_URL}}", alt_url)
            .replace("{{HREFLANG_HE}}", hreflang_he)
            .replace("{{HREFLANG_EN}}", hreflang_en)
            .replace("{{OG_IMAGE}}", og_image)
            .replace("{{WHATSAPP}}", _whatsapp_url(lang, cur, share_url))
            .replace("{{QR}}", prefix + "qr.png")
            .replace("{{ART}}", prefix + "static/pomegranate.webp")
            .replace("{{STATIC}}", prefix + "static")
            .replace("{{PDF_HREF}}", pdf_href)
            .replace("{{POSTER_HREF}}", poster_href)
            .replace("{{PDF_URL}}", pdf_url)
            .replace("{{POSTER_URL}}", poster_url)
            .replace("{{TEL_HREF}}", QUESTIONS_TEL.replace(" ", ""))
            .replace("{{TEL}}", QUESTIONS_TEL)
            .replace("{{GSC}}",
                     f'<meta name="google-site-verification" content="{escape(GSC_VERIFY)}">'
                     if GSC_VERIFY else '')
            .replace("{{BING}}",
                     f'<meta name="msvalidate.01" content="{escape(BING_VERIFY)}">'
                     if BING_VERIFY else ''))

    # JSON-LD last (FAQ entries are read back out of the finished markup), and
    # only for real, indexable languages — the Yiddish draft should not assert
    # structured data about text nobody has reviewed yet.
    jsonld = _jsonld(lang, cur, canon, page, pdf_href, poster_href) if lang in LANGS else ''
    return page.replace("{{JSONLD}}", jsonld)


def sitemap(lastmod, cur=None, years=None):
    """sitemap.xml covering every offered year, both languages, and every PDF.

    The Yiddish draft is never in here — ALL_TEMPLATES exists precisely so a
    'yi' render can happen without this function (or robots/hreflang) ever
    learning the URL exists.

    lastmod is passed in rather than read from the clock so the caller decides
    (the build stamps it), and so this stays deterministic.
    """
    cur = cur or current_year()
    years = offered_years(cur) if years is None else years
    urls = []

    for y in years:
        is_current = (y == cur)
        locs = {lang: SITE_URL + _path_for(y, lang, cur) for lang in LANGS}
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{u}"/>'
                       for l, u in locs.items())
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{locs["he"]}"/>'
        for lang, pri in (('he', '1.0' if is_current else '0.6'),
                          ('en', '0.9' if is_current else '0.55')):
            urls.append(f'<url><loc>{locs[lang]}</loc><lastmod>{lastmod}</lastmod>'
                        f'<changefreq>monthly</changefreq>'
                        f'<priority>{pri}</priority>{alts}</url>')

    for y in years:
        for name, pri in ((f'Luach_Tahara_{y}.pdf', '0.7'),
                          (f'Luach_Tahara_{y}_poster.pdf', '0.5')):
            urls.append(f'<url><loc>{SITE_URL}/luach/{name}</loc>'
                        f'<lastmod>{lastmod}</lastmod>'
                        f'<changefreq>yearly</changefreq>'
                        f'<priority>{pri}</priority></url>')

    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(urls) + '\n</urlset>\n')


# AI answer engines (ChatGPT, Perplexity, Claude, Copilot) crawl with their own
# named bots rather than relying on the generic '*' rule, and some default to
# treating an unnamed agent cautiously. Naming them explicitly as Allow is a
# clear, low-cost signal of intent — there is nothing on this site any of them
# shouldn't read; it is free and meant to be found and cited.
_AI_BOTS = [
    'GPTBot', 'ChatGPT-User', 'OAI-SearchBot',      # OpenAI
    'PerplexityBot', 'Perplexity-User',             # Perplexity
    'ClaudeBot', 'Claude-User', 'Claude-SearchBot',  # Anthropic
    'Google-Extended',                               # Gemini / AI Overviews training
    'Bingbot',                                       # Copilot rides on the Bing index
    'Applebot-Extended',                             # Apple Intelligence / Siri
    'CCBot',                                         # Common Crawl — many models train on this
    'Amazonbot', 'meta-externalagent',
]


def robots():
    bots = "\n\n".join(f"User-agent: {b}\nAllow: /" for b in _AI_BOTS)
    return ("User-agent: *\n"
            "Allow: /\n"
            "\n"
            f"{bots}\n"
            "\n"
            f"Sitemap: {SITE_URL}/sitemap.xml\n")


def indexnow_payload(cur=None, years=None):
    """The IndexNow submission: every page the sitemap lists, both languages.

    Built from the same year list and paths as sitemap(), so the two cannot
    disagree about which pages exist.  PDFs are left out — they only change
    when the luach itself does, and the pages link to them anyway.
    """
    cur = cur or current_year()
    years = offered_years(cur) if years is None else years
    host = SITE_URL.split('://')[-1].split('/')[0]
    return {
        "host": host,
        "key": INDEXNOW_KEY,
        "keyLocation": f"{SITE_URL}/{INDEXNOW_KEY}.txt",
        "urlList": [SITE_URL + _path_for(y, lang, cur)
                    for y in years for lang in LANGS],
    }


def llms_txt(cur=None, years=None):
    """llms.txt — a plain-Markdown summary for AI agents and answer engines.

    Not a formal standard, but an increasingly-recognized convention
    (llmstxt.org): a short, unambiguous brief so a model doesn't have to infer
    what the site is from styled HTML. Kept in sync with the real content by
    pulling the same year list and URLs everything else uses.
    """
    cur = cur or current_year()
    site = SITE_URL
    years = offered_years(cur) if years is None else years

    lines = [
        "# Tahara Calendar (Luach Tahara)",
        "",
        "> A free printable taharas hamishpacha calendar. A full Hebrew year on one "
        "A4 sheet for recording re'iyah, hefsek taharah and tevilah, and marking the "
        "vesos (day 30 and day 31 of the count, veset hachodesh, haflagah). Rows are "
        "aligned by day-of-month, so matching Hebrew dates share a column. The 30th "
        "column is blank in a 29-day month. Free, no signup, distributed לזכות הרבים. "
        "In loshon hakodesh and "
        "English.",
        "",
        "## Pages",
        "",
        f"- [English]({site}/en/): full explanation, markings, FAQ, download",
        f"- [עברית]({site}/): same content in Hebrew",
        "",
        "## Download",
        "",
    ]
    for y in years:
        lines.append(f"- {heb_year(y)} / {y}: "
                     f"[calendar]({site}/luach/Luach_Tahara_{y}.pdf) · "
                     f"[wall poster]({site}/luach/Luach_Tahara_{y}_poster.pdf)")
    lines += [
        "",
        "## Scope",
        "",
        "The luach covers: recording re'iyah, hefsek taharah and tevilah; marking "
        "day 30 and day 31 of the count from the re'iyah, veset hachodesh, and "
        "haflagah. It deliberately does not rule on the scope of perishah, kavua "
        "veset, veset hadilug, or minimum-day counting — those are left to a moreh "
        "horaah, and the luach says so on its own instructions page.",
        "",
        f"Source: {site}/",
    ]
    return "\n".join(lines) + "\n"
