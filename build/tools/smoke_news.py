"""Browser checks for the News tab and the header (Plan 19 sections 2.1 and 3), run from smoke_brutal.py.

The real news list is empty until the owner approves a refresh, so the empty state is checked on the real data, and the layouts, the client-side
hiding of past items, "Show more" and "On the horizon" are checked on a fixture (smoke_fixtures.py) that is served in place of data/news.json and
never published. The browser is told it is FIXED_TODAY (or another day) by a shim, so the hiding is checked against a known date.
"""
from __future__ import annotations

import json

from smoke_fixtures import FIXED_TODAY, news_fixture

SHIM = """(() => { const T = new Date('%sT12:00:00Z').getTime(); const R = Date;
  class D extends R { constructor(...a) { if (a.length === 0) super(T); else super(...a); } static now() { return T; } }
  window.Date = D; })();"""

DISCLAIMER = "Dates come from the organisers and can change. Check the event's own page before you go."


def fixed_date(page, day=FIXED_TODAY):
    """Tell this page's browser that today is `day` (before any script on the page runs)."""
    page.send("Page.addScriptToEvaluateOnNewDocument", source=SHIM % day)


def _open(sb, page, base, route):
    page.goto(f"{base}/#/{route}", settle=True)
    sb.wait_ready(page)


SECTION_JS = """(key) => { const s = document.querySelector('.news-' + key); if (!s) return null; const cs = getComputedStyle(s);
  return { h2: s.querySelector('h2').textContent, bg: cs.backgroundColor, color: cs.color, ids: [...s.querySelectorAll('.event')].map((e) => e.dataset.id),
    months: [...s.querySelectorAll('.tl-h')].map((e) => e.textContent), empty: [...s.querySelectorAll('.news-empty')].map((e) => e.textContent.trim()),
    news: [...s.querySelectorAll('.nl-item')].map((e) => ({ t: e.querySelector('.nl-title').textContent.replace(/ \\(opens in a new tab\\)$/, ''), hidden: e.hidden })),
    more: !!s.querySelector('[data-show-more]'), moreText: (s.querySelector('[data-show-more]') || {}).textContent || '',
    horizon: [...s.querySelectorAll('.horizon li')].map((e) => e.textContent), parts: [...s.querySelectorAll('.part-h')].map((e) => e.textContent),
    cols: getComputedStyle(s.querySelector('.event-grid') || s).gridTemplateColumns.split(' ').length, grid: !!s.querySelector('.event-grid'), timeline: !!s.querySelector('.timeline') }; }"""


def check_news(b, base, nbase, docs=None):
    """`base` serves the real (empty) news; `nbase` serves the fixture."""
    import smoke_brutal as sb
    problems = []
    fx = news_fixture()
    section = lambda page, key: page.eval(f"({SECTION_JS})({json.dumps(key)})")  # noqa: E731

    # ---- the real data: the empty state, well laid out
    page = b.page(1440, 900)
    _open(sb, page, base, "events")
    top = page.eval("({ h1: document.querySelector('h1').textContent, line: document.querySelector('.titleblock .blurb').textContent, dis: document.querySelector('.disclaimer').textContent, "
                    "events: document.querySelectorAll('.event, .nl-item').length })")
    if top["h1"] != "Events" or top["line"] != "Sake and drinks events and news. Not checked yet." or top["dis"] != DISCLAIMER or top["events"]:
        problems.append(f"news (empty): the title block, the disclaimer or the empty list is wrong ({top})")
    for key, name in (("sg", "Singapore"), ("asia", "Asia")):
        s = section(page, key)
        if not s or s["h2"] != name or s["empty"] != ["No upcoming items yet."] or s["ids"] or s["more"]:
            problems.append(f"news (empty): the {name} section is wrong ({s})")
    page.close()

    # ---- the fixture, on a fixed day
    page = b.page(1440, 900)
    fixed_date(page)
    _open(sb, page, nbase, "events")
    top = page.eval("({ line: document.querySelector('.titleblock .blurb').textContent })")
    if top["line"] != "Sake and drinks events and news. Last checked 27 Nov 2026.":
        problems.append(f"news fixture: the checked line reads {top['line']!r}")
    sg, asia = section(page, "sg"), section(page, "asia")
    want_sg = ["sg-1", "sg-2", "sg-3", "sg-4"]
    if sg["ids"] != want_sg:
        problems.append(f"news fixture: Singapore shows {sg['ids']} (wanted {want_sg}: the past one hidden, the rest by date)")
    if asia["ids"] != ["as-1", "as-2", "as-3", "as-4"]:
        problems.append(f"news fixture: Asia shows {asia['ids']}")
    if asia["months"] != ["December 2026", "January 2027", "February 2027"]:
        problems.append(f"news fixture: the Asia months read {asia['months']}")
    if not sg["grid"] or sg["cols"] != 2 or sg["timeline"] or not asia["timeline"] or asia["grid"]:
        problems.append(f"news fixture: the layouts do not differ (Singapore grid {sg['grid']} with {sg['cols']} columns, Asia timeline {asia['timeline']})")
    if sg["bg"] == asia["bg"]:
        problems.append(f"news fixture: the two sections have the same ground {sg['bg']}")
    # the ink band takes the ink colour with paper text; the Singapore ground is the card colour
    tokens = page.eval("(() => { const r = getComputedStyle(document.documentElement); const probe = (v) => { const e = document.createElement('i'); e.style.color = 'var(' + v + ')'; document.body.appendChild(e); "
                       "const c = getComputedStyle(e).color; e.remove(); return c; }; return { ink: probe('--ink'), card: probe('--card'), paper: probe('--paper'), accent: probe('--accent') }; })()")
    if asia["bg"] != tokens["ink"] or asia["color"] != tokens["paper"] or sg["bg"] != tokens["card"]:
        problems.append(f"news fixture: the grounds are {sg['bg']} and {asia['bg']} (wanted {tokens['card']} and {tokens['ink']} with paper text)")
    blocks = page.eval("""({ asia: [...document.querySelectorAll('.news-asia .date-block')].map((e) => getComputedStyle(e).backgroundColor),
      sg2: (() => { const e = document.querySelector('[data-id="sg-2"] .date-block'); return { d: e.querySelector('.db-d').textContent, m: e.querySelector('.db-m').textContent, to: (e.querySelector('.db-to') || {}).textContent }; })(),
      sg1: (() => { const e = document.querySelector('[data-id="sg-1"] .date-block'); return { d: e.querySelector('.db-d').textContent, to: !!e.querySelector('.db-to') }; })(),
      year: (document.querySelector('[data-id="as-3"] .db-y') || {}).textContent,
      fonts: getComputedStyle(document.querySelector('.db-d')).fontFamily, mono: getComputedStyle(document.querySelector('.db-m')).fontFamily })""")
    if any(c != tokens["accent"] for c in blocks["asia"]):
        problems.append(f"news fixture: Asia date blocks are {set(blocks['asia'])}, not the accent {tokens['accent']}")
    if blocks["sg2"] != {"d": "20", "m": "Dec", "to": "to 22"} or blocks["sg1"] != {"d": "3", "to": False} or blocks["year"] != "2027":
        problems.append(f"news fixture: date blocks read {blocks}")
    if "Bricolage" not in blocks["fonts"] or "Space Mono" not in blocks["mono"]:
        problems.append(f"news fixture: date block fonts {blocks['fonts']} and {blocks['mono']}")
    tags = page.eval("(() => { const t = (id) => [...document.querySelectorAll('[data-id=\"' + id + '\"] .event-top > *')].map((e) => e.textContent); return { a: t('sg-1'), b: t('sg-3'), c: t('sg-4') }; })()")
    if tags != {"a": ["Tasting", "Ticketed"], "b": ["Trade fair", "Trade only"], "c": ["Event"]}:
        problems.append(f"news fixture: type chips and tags read {tags}")
    links = page.eval("[...document.querySelectorAll('.news-page a[href^=\"http\"]')].filter((a) => a.target !== '_blank' || !a.rel.includes('noopener') || !a.href.startsWith('https://')).length")
    if links:
        problems.append(f"news fixture: {links} outside links are not https, new-tab, noopener")
    # the news: newest first, six shown, the rest behind "Show more", old news hidden
    titles = [n["t"] for n in sg["news"]]
    if len(titles) != 8 or "Older Singapore news that should be hidden" in titles or titles[0] != "A new sake bar opens in Singapore":
        problems.append(f"news fixture: Singapore news list is {titles}")
    shown = [n for n in sg["news"] if not n["hidden"]]
    if len(shown) != 6 or not sg["more"] or sg["moreText"] != "Show more (2 more)":
        problems.append(f"news fixture: {len(shown)} news items shown, button {sg['moreText']!r}")
    if [n["t"] for n in asia["news"]] != ["A sake export record for the year"] or asia["more"]:
        problems.append(f"news fixture: Asia news is {asia['news']}")
    page.eval("document.querySelector('[data-show-more]').click()")
    after = section(page, "sg")
    if any(n["hidden"] for n in after["news"]) or after["more"]:
        problems.append("news fixture: Show more did not reveal every news item")
    if len(sg["horizon"]) != 1 or not sg["horizon"][0].startswith("A yearly Singapore sake fair") or "Usually March" not in sg["horizon"][0]:
        problems.append(f"news fixture: Singapore horizon {sg['horizon']}")
    if len(asia["horizon"]) != 2:
        problems.append(f"news fixture: Asia horizon {asia['horizon']}")
    if sg["parts"] != ["Upcoming", "News"]:
        problems.append(f"news fixture: Singapore parts {sg['parts']}")
    page.close()

    # ---- later days: items go out of date in the visitor's browser without a rebuild
    page = b.page(1440, 900)
    fixed_date(page, "2026-12-21")
    _open(sb, page, nbase, "events")
    sg, asia = section(page, "sg"), section(page, "asia")
    if sg["ids"] != ["sg-2", "sg-3", "sg-4"] or asia["ids"] != ["as-2", "as-3", "as-4"]:
        problems.append(f"news fixture on 21 Dec: Singapore {sg['ids']} and Asia {asia['ids']} (a 20 to 22 Dec event is still on; 3 Dec and 12 Dec are over)")
    if len(sg["news"]) != 8:
        problems.append(f"news fixture on 21 Dec: {len(sg['news'])} Singapore news items (wanted 8: the 90 day old one stays hidden)")
    page.close()
    page = b.page(1440, 900)
    fixed_date(page, "2027-01-20")
    _open(sb, page, nbase, "events")
    sg, asia = section(page, "sg"), section(page, "asia")
    if sg["ids"] != ["sg-4"] or asia["ids"] != ["as-4"] or asia["months"] != ["February 2027"]:
        problems.append(f"news fixture on 20 Jan: Singapore {sg['ids']}, Asia {asia['ids']} {asia['months']}")
    if len(sg["news"]) != 4 or asia["news"]:
        problems.append(f"news fixture on 20 Jan: {len(sg['news'])} Singapore news items (wanted 4) and Asia news {asia['news']} (news over 60 days old is hidden)")
    page.close()
    page = b.page(1440, 900)
    fixed_date(page, "2028-01-01")
    _open(sb, page, nbase, "events")
    sg, asia = section(page, "sg"), section(page, "asia")
    want = ["Everything listed here has passed. Last checked 27 Nov 2026."]
    if sg["empty"] != want or asia["empty"] != want or sg["ids"] or asia["news"] or not sg["horizon"] or len(asia["horizon"]) != 2:
        problems.append(f"news fixture in 2028: the all-passed message is {sg['empty']} and {asia['empty']}, horizon kept: {len(sg['horizon'])}, {len(asia['horizon'])}")
    page.close()
    return problems


def check_header(b, base):
    """Plan 19 section 2.1: Events first; six links on one line from 1024 px up; below that New arrivals sits in the Menu panel."""
    import smoke_brutal as sb
    problems = []
    js = """({ nav: [...document.querySelectorAll('.nav a')].filter((a) => a.offsetParent).map((a) => a.textContent), tops: [...new Set([...document.querySelectorAll('.nav a')].filter((a) => a.offsetParent).map((a) => Math.round(a.getBoundingClientRect().top)))].length,
      menu: getComputedStyle(document.querySelector('#menu-btn')).display, sw: document.documentElement.scrollWidth, iw: innerWidth, bar: Math.round(document.querySelector('.head-bar').getBoundingClientRect().height),
      panel: [...document.querySelectorAll('.menu-links a')].map((a) => a.textContent) })"""
    six = ["Events", "Shelves", "New arrivals", "Makers", "Shops", "About"]
    for w in (1024, 1100, 1180, 1440):
        page = b.page(w, 800)
        _open(sb, page, base, "shops")
        d = page.eval(js)
        if d["nav"] != six or d["tops"] != 1 or d["menu"] != "none" or d["sw"] > d["iw"] or d["bar"] != 68:
            problems.append(f"header at {w}px: {d}")
        page.close()
    for w in (901, 960, 1023):
        page = b.page(w, 800)
        _open(sb, page, base, "shops")
        d = page.eval(js)
        if d["nav"] != [x for x in six if x != "New arrivals"] or d["tops"] != 1 or d["menu"] == "none" or d["sw"] > d["iw"] or d["bar"] != 68:
            problems.append(f"header at {w}px: {d}")
        page.eval("document.querySelector('#menu-btn').click()")
        panel = page.eval("[...document.querySelectorAll('.menu-links a')].filter((a) => a.offsetParent).map((a) => a.textContent)")
        if panel != six:
            problems.append(f"header at {w}px: the Menu panel holds {panel}")
        page.close()
    for w in (390, 745, 900):
        page = b.page(w, 800, mobile=w < 600)
        _open(sb, page, base, "events")
        d = page.eval(js)
        if d["nav"] or d["menu"] == "none" or d["sw"] > d["iw"]:
            problems.append(f"header at {w}px: {d}")
        page.close()
    return problems
