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

# ---------------------------------------------------------------------------
# Haskamos.  EMPTY ON PURPOSE.
#
# A haskama is a real endorsement by a named Rav.  On a taharas hamishpacha
# luach that women actually rely on, an invented one would misrepresent him, so
# nothing goes in this list until a Rav has genuinely seen the luach and agreed
# to be named.  While it is empty the page says so plainly, which is honest;
# fill it in and the section renders itself.  'words' is optional.
#
#   HASKAMOS = [
#       {'name': 'הרב פלוני בן פלוני שליט״א',
#        'role': 'רב דקהל ..., אנטווערפן',
#        'words': 'ראיתי את הלוח ומצאתיו ...'},
#   ]
HASKAMOS = []

_PH = {
    'he': ('<div class="hask">'
           '<p class="ph">מקום להסכמות רבנים — יתווסף אי״ה.</p>'
           '<p class="ph-en">Haskamos to be added.</p>'
           '</div>'),
    'en': ('<div class="hask">'
           '<p class="ph">No haskamos yet — to be added, אי״ה.</p>'
           '<p class="ph-en">Rabbinic approval pending</p>'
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
    out = []
    for m in re.finditer(r'<details\b[^>]*>(.*?)</details>', html, re.S):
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


def _jsonld(lang, cur, canon, body_html):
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
            "primaryImageOfPage": {"@id": f"{site}/#primaryimage"},
        },
        {
            "@type": "ImageObject",
            "@id": f"{site}/#primaryimage",
            "url": f"{site}/preview/page1.jpg",
            "width": 2021,
            "height": 1429,
            "caption": name,
        },
        {
            # The luach itself: a free, downloadable PDF.  isAccessibleForFree
            # plus a zero-price Offer is what makes "free" legible to Google.
            "@type": "CreativeWork",
            "@id": f"{site}/#luach",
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
                    "contentUrl": f"{site}/luach/Luach_Tahara_{y}.pdf",
                    "encodingFormat": "application/pdf",
                    "name": f"Luach Tahara {heb_year(y)} / {y}",
                }
                for y in offered_years(cur)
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

def render(*, fonts, previews, pdf_url, poster_url, lang='he', cur=None):
    """Fill a language's template.

    fonts       url prefix for the font files, no trailing slash
    previews    url prefix for the preview images, no trailing slash
    pdf_url     url pattern for the calendar, with a {y} placeholder
    poster_url  same, for the poster
    """
    cur = cur or current_year()
    canon = SITE_URL + LANGS[lang]['path']

    opts = "\n".join(
        f'<option value="{y}"{" selected" if y == cur else ""}>'
        f'{heb_year(y)} &nbsp;·&nbsp; {y}</option>'
        for y in offered_years(cur))

    # Read per call, so template edits show up without restarting the server.
    with io.open(os.path.join(TPL, LANGS[lang]['tpl']), encoding='utf-8') as f:
        page = f.read()
    with io.open(os.path.join(TPL, '_style.html'), encoding='utf-8') as f:
        style = f.read()

    page = (page
            .replace("{{STYLE}}", style)
            .replace("{{OPTIONS}}", opts)
            .replace("{{YEAR}}", str(cur))
            .replace("{{HEBYEAR}}", heb_year(cur))
            .replace("{{HASKAMOS}}", haskamos_html(lang))
            .replace("{{FONTS}}", fonts)
            .replace("{{PREVIEWS}}", previews)
            .replace("{{SITE}}", SITE_URL)
            .replace("{{CANON}}", canon)
            .replace("{{PDF_HREF}}", pdf_url.replace("{y}", str(cur)))
            .replace("{{POSTER_HREF}}", poster_url.replace("{y}", str(cur)))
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

    # JSON-LD last: the FAQ entries are read back out of the finished markup.
    return page.replace("{{JSONLD}}", _jsonld(lang, cur, canon, page))


def sitemap(lastmod, cur=None):
    """sitemap.xml covering both languages and every offered PDF.

    lastmod is passed in rather than read from the clock so the caller decides
    (the build stamps it), and so this stays deterministic.
    """
    cur = cur or current_year()
    urls = []

    for lang, meta in LANGS.items():
        loc = SITE_URL + meta['path']
        alts = "".join(
            f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE_URL + m["path"]}"/>'
            for l, m in LANGS.items())
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE_URL}/"/>'
        urls.append(f'<url><loc>{loc}</loc><lastmod>{lastmod}</lastmod>'
                    f'<changefreq>monthly</changefreq>'
                    f'<priority>{"1.0" if lang == "he" else "0.9"}</priority>'
                    f'{alts}</url>')

    for y in offered_years(cur):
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


def llms_txt(cur=None):
    """llms.txt — a plain-Markdown summary for AI agents and answer engines.

    Not a formal standard, but an increasingly-recognized convention
    (llmstxt.org): a short, unambiguous brief so a model doesn't have to infer
    what the site is from styled HTML. Kept in sync with the real content by
    pulling the same year list and URLs everything else uses.
    """
    cur = cur or current_year()
    site = SITE_URL
    years = offered_years(cur)

    lines = [
        "# Tahara Calendar (Luach Tahara)",
        "",
        "> A free printable taharas hamishpacha calendar. A full Hebrew year on one "
        "A4 sheet for recording re'iyah, hefsek taharah and tevilah, and marking the "
        "vesos (day 30 and day 31 of the count, veset hachodesh, haflagah). Rows are "
        "aligned by day-of-month, so the cell directly below a re'iyah is always the "
        "same Hebrew date — the veset hachodesh — and also day 30 or day 31 of the "
        "count. Free, no signup, distributed לזכות הרבים. In loshon hakodesh and "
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
