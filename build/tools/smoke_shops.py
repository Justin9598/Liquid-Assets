"""Browser checks for the Shops tab's behaviour (Plan 19 section 2), run from smoke_brutal.py.

The real data is all draft until the owner approves the write-ups, so the draft rule is checked on the real data, and the filters, sorts,
links and the shop page are checked on the approved-place fixture (smoke_fixtures.py), served in place of data/places.json and never published.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _open(sb, page, base, route):
    page.goto(f"{base}/#/{route}", settle=True)
    sb.wait_ready(page)


def _wait_count(page, n, secs=4):
    page.eval(f"new Promise((r) => {{ const t = Date.now(); const f = () => (document.querySelectorAll('.place').length === {n} || Date.now() - t > {secs * 1000}) ? r() : setTimeout(f, 50); f(); }})", await_promise=True)


def check_shops(b, base, fbase, docs=None):
    import smoke_brutal as sb
    from smoke_fixtures import approved_places, as_drafts
    problems = []
    docs = Path(docs or ROOT / "docs")
    real = as_drafts(json.loads((docs / "data" / "places.json").read_text(encoding="utf-8")))          # `base` serves this draft-only state
    page = b.page(1440, 900)

    # ---- the real data is all draft: ledger facts only, no kinds, no links, no write-up
    _open(sb, page, base, "shops")
    d = page.eval("""({ cards: document.querySelectorAll('.place').length, links: document.querySelectorAll('.place-links, .place a[target]').length,
      kinds: document.querySelectorAll('.kind, #kind-row, #country-row').length, intro: document.querySelectorAll('.place-intro').length,
      counts: [...document.querySelectorAll('.place .place-n b')].map((e) => Number(e.textContent)),
      sub: document.querySelector('.titleblock .blurb').textContent, h1: document.querySelector('h1').textContent })""")
    if d["cards"] != len(real):
        problems.append(f"shops: {d['cards']} cards for {len(real)} places")
    if d["links"] or d["kinds"] or d["intro"]:
        problems.append(f"shops: a draft place shows research ({d})")
    if d["counts"] != sorted(d["counts"], reverse=True):
        problems.append("shops: the default sort is not most drinks first")
    if d["sub"] != "Shops, bars and events where the portfolio gets topped up." or d["h1"] != "Shops":
        problems.append(f"shops: the title block reads {d['h1']!r} and {d['sub']!r}")
    _open(sb, page, base, f"shop/{real[0]['key']}")
    d = page.eval("""({ btn: document.querySelectorAll('.titleblock--shop a[target], .place-address').length, blurb: document.querySelectorAll('.titleblock--shop .blurb').length,
      cards: document.querySelectorAll('.shop-page .drink').length, h2: document.querySelector('#h-had').textContent })""")
    if d["btn"] or d["blurb"]:
        problems.append(f"shop page: a draft place shows links or a write-up ({d})")
    if d["cards"] != len({v['id'] for v in real[0]['visits']}) or d["h2"] != "What I had here":
        problems.append(f"shop page: {d['cards']} drink cards for {real[0]['drinkCount']} drinks")
    _open(sb, page, base, "shop/not-a-shop")
    if page.eval("document.querySelectorAll('.place, .shop-page').length"):
        problems.append("an unknown shop key does not show the empty page")
    # The Tab on a drink page links the place name to its shop page
    did = real[0]["visits"][0]["id"]
    _open(sb, page, base, f"drink/{did}")
    href = page.eval("""(() => { const a = document.querySelector('.tab-list a[href^="#/shop/"]'); return a ? a.getAttribute('href') : ''; })()""")
    if href != f"#/shop/{real[0]['key']}":
        problems.append(f"The Tab: the place link on {did} is {href!r}")
    page.close()

    # ---- the approved fixture: kinds, countries, filters, sorts, links
    page = b.page(1440, 900)
    _open(sb, page, fbase, "shops")
    d = page.eval("""({ kinds: [...document.querySelectorAll('#kind-row .tag')].map((a) => a.textContent), countries: [...document.querySelectorAll('#country-row .tag')].map((a) => a.textContent),
      links: document.querySelectorAll('.place .icon-link').length, bad: [...document.querySelectorAll('.place .icon-link')].filter((a) => !a.href.startsWith('https://') || a.target !== '_blank' || !a.rel.includes('noopener') || !a.getAttribute('aria-label')).length,
      intro: [...document.querySelectorAll('.place-intro')].map((e) => e.textContent) })""")
    want = ["All36", "Shops1", "Bars2", "Events2", "Breweries1", "Online1", "Travel retail1"]
    if d["kinds"] != want:
        problems.append(f"shops fixture: kind chips {d['kinds']} (wanted {want})")
    if d["countries"][:4] != ["All countries36", "Singapore5", "Taiwan2", "Japan1"]:
        problems.append(f"shops fixture: country chips {d['countries']}")
    if not d["links"] or d["bad"]:
        problems.append(f"shops fixture: icon links missing or unsafe ({d['links']} links, {d['bad']} bad)")
    if not d["intro"] or any(not t.endswith(".") or len(t) > 130 for t in d["intro"]):
        problems.append(f"shops fixture: the card shows more than the first sentence {d['intro'][:1]}")
    page.eval("document.querySelector('#kind-row [data-kind=\"bar\"]').click()")
    _wait_count(page, 2)
    got = page.eval("({ n: document.querySelectorAll('.place').length, h: location.hash, cur: document.querySelector('#kind-row [aria-current]').textContent })")
    if got["n"] != 2 or "kind=bar" not in got["h"] or not got["cur"].startswith("Bars"):
        problems.append(f"shops fixture: the Bars chip gives {got}")
    page.eval("document.querySelector('#country-row [data-country=\"taiwan\"]').click()")
    _wait_count(page, 1)
    if page.eval("document.querySelectorAll('.place').length") != 1:
        problems.append("shops fixture: Bars plus Taiwan should leave one place")
    _open(sb, page, fbase, "shops?kind=bar&sort=az")
    names = page.eval("[...document.querySelectorAll('.place-name')].map((e) => e.textContent)")
    if names != sorted(names, key=str.lower) or page.eval("document.querySelector('#sort').value") != "az":
        problems.append(f"shops fixture: A to Z gives {names}")
    _open(sb, page, fbase, "shops?sort=recent")
    last = page.eval("[...document.querySelectorAll('.place')].map((e) => e.dataset.key)")
    want_last = [p["key"] for p in sorted(sorted(real, key=lambda p: p["name"].lower()), key=lambda p: p["last"] or "", reverse=True)][:3]   # newest first, ties by name A to Z (as shops.js does)
    if len(last) != len(real) or last[0] != want_last[0]:
        problems.append(f"shops fixture: Most recent visit starts with {last[:2]} (wanted {want_last[:1]})")
    page.close()

    # ---- a kind with no entries is hidden: the fixture with the one brewery turned back into a draft
    alt = approved_places(real)
    for p in alt:
        if p["kind"] == "brewery":
            p.update(status="draft", kind=None, native=None, city=None, country=None, blurb=None, website=None, socials=[], address=None)
    asrv, abase = sb.serve(docs, {"/data/places.json": json.dumps(alt, ensure_ascii=False)})
    page = b.page(1440, 900)
    _open(sb, page, abase, "shops")
    kinds = page.eval("[...document.querySelectorAll('#kind-row .tag')].map((a) => a.textContent)")
    if any(k.startswith("Breweries") for k in kinds) or len(kinds) != 6:
        problems.append(f"shops: a kind with zero entries is not hidden ({kinds})")
    page.close()
    asrv.shutdown()

    # ---- the shop page for an approved shop and for an event
    page = b.page(1440, 900)
    _open(sb, page, fbase, f"shop/{real[0]['key']}")
    d = page.eval("""({ btns: [...document.querySelectorAll('.place-btns a')].map((a) => ({ t: a.textContent.trim(), h: a.href, ok: a.target === '_blank' && a.rel.includes('noopener') })),
      maps: (document.querySelector('.place-address a') || {}).href || '', addr: (document.querySelector('.place-address span') || {}).textContent || '',
      blurb: document.querySelector('.titleblock .blurb').textContent.length, kind: (document.querySelector('.titleblock .kind') || {}).textContent,
      dates: [...document.querySelectorAll('.drink-extra')].map((e) => e.textContent), embed: document.querySelectorAll('iframe').length })""")
    if not d["btns"] or not d["btns"][0]["t"].startswith("Website") or any(not x["ok"] or not x["h"].startswith("https://") for x in d["btns"]):
        problems.append(f"shop fixture: link buttons {d['btns']}")
    if not d["maps"].startswith("https://www.google.com/maps/search/") or not d["addr"] or d["embed"]:
        problems.append(f"shop fixture: address or map link {d['maps']!r} {d['addr']!r} (embedded frames: {d['embed']})")
    if d["kind"] != "Shop" or d["blurb"] < 100:
        problems.append(f"shop fixture: kind {d['kind']!r}, blurb {d['blurb']} chars")
    if not d["dates"] or not all(t.startswith("Visited ") or t.startswith("Had here") for t in d["dates"]):
        problems.append(f"shop fixture: drink cards lack the visit date {d['dates'][:2]}")
    _open(sb, page, fbase, f"shop/{real[2]['key']}")
    d = page.eval("({ addr: document.querySelectorAll('.place-address').length, kind: document.querySelector('.titleblock .kind').textContent })")
    if d["addr"] or d["kind"] != "Event":
        problems.append(f"shop fixture (event): an event with no address shows one, or the wrong kind ({d})")
    want = {3: [("Open in Google Maps", "https://www.google.com/maps/search/?api=1&query=Example%20Kori"), ("Open in Naver Map", "https://naver.me/example")],
            6: [("Open in Google Maps", "https://www.google.com/maps/place/Example")]}
    for idx, buttons in want.items():
        _open(sb, page, fbase, f"shop/{real[idx]['key']}")
        d = page.eval("[...document.querySelectorAll('.place-address a')].map((a) => [a.textContent.trim().replace(' (opens in a new tab)', ''), a.href])")
        if [tuple(x) for x in d] != buttons:
            problems.append(f"shop fixture: the map buttons on place {idx} are {d} (wanted {buttons}, Google first)")
    page.close()
    return problems
