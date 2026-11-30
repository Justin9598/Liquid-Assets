"""Browser checks on the real, approved Shops and News data (Plan 19 step 4), run from smoke_brutal.py.

Approved places show their write-ups and links, drafts show ledger facts only, and the news lists what the owner approved. The browser is told it is
30 Nov 2026, the day of the approval, so the upcoming list does not depend on the day the check runs.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _open(sb, page, base, route):
    page.goto(f"{base}/#/{route}", settle=True)
    sb.wait_ready(page)


def check_real(b, base, docs=None):
    import smoke_brutal as sb
    from smoke_news import fixed_date
    problems = []
    docs = Path(docs or ROOT / "docs")
    places = json.loads((docs / "data" / "places.json").read_text(encoding="utf-8"))
    news = json.loads((docs / "data" / "news.json").read_text(encoding="utf-8"))
    approved = [p for p in places if p["status"] == "approved"]
    drafts = [p for p in places if p["status"] == "draft"]
    listed = [p for p in places if p["status"] == "listed"]
    page = b.page(1440, 900)
    fixed_date(page)
    _open(sb, page, base, "shops")
    d = page.eval("""({ cards: document.querySelectorAll('.place').length, kinds: [...document.querySelectorAll('#kind-row .tag')].map((a) => a.textContent),
      links: document.querySelectorAll('.place .icon-link').length, bad: [...document.querySelectorAll('.place a[target]')].filter((a) => !a.href.startsWith('https://') || !a.rel.includes('noopener')).length,
      draftLinks: [...document.querySelectorAll('.place')].filter((c) => c.querySelector('.place-name a').textContent === 'Ripple Sake').map((c) => c.querySelectorAll('a[target], .kind, .place-intro').length) })""")
    if d["cards"] != len(places) or not d["kinds"] or d["kinds"][0] != f"All{len(places)}":
        problems.append(f"real shops: {d['cards']} cards, kind chips {d['kinds']}")
    if d["bad"] or not d["links"]:
        problems.append(f"real shops: icon links missing or unsafe ({d})")
    if d["draftLinks"] != [0]:
        problems.append(f"real shops: a draft place (Ripple Sake) shows research {d['draftLinks']}")
    top = next(p for p in approved if p["website"] and p["socials"])
    _open(sb, page, base, f"shop/{top['key']}")
    d = page.eval("({ btns: [...document.querySelectorAll('.place-btns a')].map((a) => a.textContent.trim()), blurb: document.querySelector('.titleblock .blurb').textContent.length, addr: document.querySelectorAll('.place-address').length })")
    if len(d["btns"]) != 1 + len(top["socials"]) or not d["btns"][0].startswith("Website") or d["blurb"] < 80 or bool(d["addr"]) != bool(top["address"]):
        problems.append(f"real shop page {top['key']}: {d}")
    d0 = drafts[0]
    _open(sb, page, base, f"shop/{d0['key']}")
    d = page.eval("({ btns: document.querySelectorAll('.place-btns, .place-address > span, .titleblock .blurb, .titleblock .kind').length, cards: document.querySelectorAll('.shop-page .drink').length })")
    if d["btns"] or not d["cards"]:
        problems.append(f"real draft shop page {d0['key']}: {d}")
    # the map buttons: Google Maps first, then Naver; a venue with only an address gets a Google search; an event or an online shop gets none
    mapbtn = "[...document.querySelectorAll('.place-address a')].map((a) => [a.textContent.trim().replace(' (opens in a new tab)', ''), a.href])"
    # listed places (step 5): kind, place and links, but never a write-up; Sake Hub has no kind, so no chip
    for p in listed:
        _open(sb, page, base, f"shop/{p['key']}")
        d = page.eval("({ blurb: document.querySelectorAll('.titleblock .blurb').length, kind: (document.querySelector('.titleblock .kind') || {}).textContent || '', count: document.querySelector('.titleblock .count').textContent, btns: document.querySelectorAll('.place-btns a, .place-address a').length })")
        want_kind = {"bar": "Bar", "shop": "Shop"}.get(p["kind"], "")
        if d["blurb"] or d["kind"] != want_kind or not d["btns"] or (p["country"] and p["country"] not in d["count"]):
            problems.append(f"real listed place {p['key']}: {d} (wanted kind {want_kind!r}, {p['country']})")
    _open(sb, page, base, "shops")
    d = page.eval("({ kinds: [...document.querySelectorAll('#kind-row .tag')].map((a) => a.textContent), hub: [...document.querySelectorAll('.place')].filter((c) => c.dataset.key === 'sake-hub').map((c) => [c.querySelectorAll('.kind').length, c.querySelectorAll('.icon-link').length, c.querySelectorAll('.place-intro').length]) })")
    if d["hub"] != [[0, 1, 0]] or "All" + str(len(places)) != d["kinds"][0]:
        problems.append(f"real shops: the Sake Hub card is {d['hub']} (wanted no kind chip, its website icon, no write-up)")
    _open(sb, page, base, "shop/sukseongdo")
    got = page.eval(mapbtn)
    if [g[0] for g in got] != ["Open in Google Maps", "Open in Naver Map"] or got[1][1] != "https://naver.me/IFEoWAgt" or "api=1&query=Sukseongdo" not in got[0][1]:
        problems.append(f"real Sukseongdo: map buttons {got}")
    _open(sb, page, base, "shop/fermenteria-sake-mama")
    got = page.eval(mapbtn)
    if [g[0] for g in got] != ["Open in Google Maps"] or "5%20Silat%20Avenue" not in got[0][1]:
        problems.append(f"real Fermenteria: map buttons {got}")
    _open(sb, page, base, "shop/sake-hub")
    got = page.eval(mapbtn)
    if len(got) != 1 or "google.com/maps/place/Sake+Hub" not in got[0][1]:
        problems.append(f"real Sake Hub (listed): the owner's Google link should show as it is, got {got}")
    for key in ("sake-matsuri-sg", "shopee"):
        _open(sb, page, base, f"shop/{key}")
        if page.eval("document.querySelectorAll('.place-address').length"):
            problems.append(f"real {key}: an event or online shop shows a map button")
    _open(sb, page, base, "news")
    d = page.eval("""({ line: document.querySelector('.titleblock .blurb').textContent, sg: [...document.querySelectorAll('.news-sg .event')].map((e) => e.dataset.id), asia: [...document.querySelectorAll('.news-asia .event')].map((e) => e.dataset.id),
      empty: document.querySelectorAll('.news-empty').length, hz: [document.querySelectorAll('.news-sg .horizon li').length, document.querySelectorAll('.news-asia .horizon li').length],
      trade: [...document.querySelectorAll('[data-id="prowine-hong-kong-2027"] .tag')].map((e) => e.textContent), orchid: document.body.innerText.includes('Orchid Sake Brewery open bar') })""")
    want_asia = [i["id"] for i in sorted(news["asia"], key=lambda i: i["start"])]
    if d["line"] != "Sake and drinks news and events. Last checked 30 Nov 2026." or d["sg"] != [i["id"] for i in news["singapore"]] or d["asia"] != want_asia or d["empty"]:
        problems.append(f"real news: {d}")
    if d["hz"] != [len(news["horizon"]["singapore"]), len(news["horizon"]["asia"])] or d["trade"] != ["Trade only"] or d["orchid"]:
        problems.append(f"real news: horizon {d['hz']}, ProWine tags {d['trade']}, Orchid listed {d['orchid']}")
    page.close()
    return problems
