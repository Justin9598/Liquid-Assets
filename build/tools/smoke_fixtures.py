"""Test fixtures for the Shops and News pages (Plan 19). They are used only by the tests and the smoke checks, and are never published.

The real data is all draft (Shops) and empty (News) until the owner approves the write-ups, so the layouts that only show up with content
are exercised here: approved places with a write-up, links and an address, and news items on both sides of a fixed "today".

`FIXED_TODAY` is the date the browser is told it is, so the client-side hiding of past items is checked against a known day.
"""
from __future__ import annotations

import datetime as dt
import json

FIXED_TODAY = "2026-11-30"

BLURB = ("A small counter that stocks sake from makers all over Japan, with a fridge of nama and a few bottles open for tasting. "
         "Staff will talk you through the labels. It is where a good share of the log began.")

# (kind, city, country, native, address) for the first few real places by drink count; the rest stay draft
APPROVED = [
    ("shop", "Singapore", "Singapore", "未来酒ホール", "1 Example Street, Singapore 000001"),
    ("bar", "Singapore", "Singapore", None, "2 Example Lane, Singapore 000002"),
    ("event", "Singapore", "Singapore", "日本酒祭", None),
    ("brewery", "Kōriyama", "Japan", "酒造", "3 Example-cho, Kōriyama, Fukushima"),
    ("online", None, "Singapore", None, None),
    ("travel retail", "Singapore", "Singapore", None, None),
    ("bar", "Taipei", "Taiwan", "日本酒專賣店", "4 Example Road, Taipei"),
    ("event", "Taipei", "Taiwan", None, None),
]
SOCIALS = [("instagram", "https://www.instagram.com/example"), ("facebook", "https://www.facebook.com/example"), ("x", "https://x.com/example"),
           ("tiktok", "https://www.tiktok.com/@example"), ("youtube", "https://www.youtube.com/@example")]


def as_drafts(places: list) -> list:
    """Every place as a draft, with nothing but the ledger facts (what the build publishes for a place whose write-up is not approved)."""
    out = []
    for p in places:
        q = dict(p)
        q.update(status="draft", kind=None, native=None, city=None, country=None, blurb=None, website=None, mapLinks=[], socials=[], address=None)
        out.append(q)
    return out


def empty_news() -> dict:
    return {"checked": None, "singapore": [], "asia": [], "horizon": {"singapore": [], "asia": []}}


def approved_places(real: list) -> list:
    """The places.json list with every place a draft, then the busiest few turned into approved places carrying a full write-up."""
    out = as_drafts(real)
    for p, (kind, city, country, native, address) in zip(out, APPROVED):
        p.update(status="approved", kind=kind, city=city, country=country, native=native, address=address, blurb=BLURB,
                 website="https://example.com/" + p["key"], mapLinks=[], socials=[{"network": n, "url": u} for n, u in SOCIALS[: 1 + (len(p["key"]) % 5)]])
    gsearch = lambda q: {"label": "Open in Google Maps", "url": "https://www.google.com/maps/search/?api=1&query=" + q}  # noqa: E731
    out[0]["mapLinks"] = [gsearch("Mirai%20Sake%20Hall%201%20Example%20Street")]                      # a shop with an address: the Google search link
    out[3]["mapLinks"] = [gsearch("Example%20Kori"), {"label": "Open in Naver Map", "url": "https://naver.me/example"}]     # Google first, then Naver
    out[6]["mapLinks"] = [{"label": "Open in Google Maps", "url": "https://www.google.com/maps/place/Example"}]       # a real Google link, as it is
    return out


def _d(offset: int) -> str:
    return (dt.date.fromisoformat(FIXED_TODAY) + dt.timedelta(days=offset)).isoformat()


def news_fixture() -> dict:
    """News items around FIXED_TODAY: some upcoming, some past, news that is recent and news older than 60 days, and recurring events."""
    def item(i, region, typ, title, start, end=None, published=None, city="Singapore", country="Singapore", tags=(), **kw):
        d = {"id": i, "region": region, "type": typ, "title": title, "start": start, "end": end or start, "published": published, "city": city,
             "country": country, "summary": "A short line on what it is, who it is for and what to expect on the day.",
             "url": f"https://example.com/{i}", "source": "Organiser", "tags": list(tags)}
        d.update(kw)
        return d
    sg = [
        item("sg-past", "singapore", "event", "A past Singapore tasting", _d(-20), _d(-19)),
        item("sg-1", "singapore", "tasting", "Junmai nights at a Singapore bar", _d(3), tags=["Ticketed"]),
        item("sg-2", "singapore", "festival", "Singapore Sake Festival", _d(20), _d(22), tags=["Ticketed"]),
        item("sg-3", "singapore", "trade fair", "A trade fair on Asian drinks", _d(40), _d(42), tags=["Trade only"]),
        item("sg-4", "singapore", "event", "A one day whisky and sake pairing", _d(60)),
        item("sg-news-new", "singapore", "news", "A new sake bar opens in Singapore", None, None, published=_d(-5)),
        item("sg-news-old", "singapore", "news", "Older Singapore news that should be hidden", None, None, published=_d(-90)),
    ] + [item(f"sg-news-{n}", "singapore", "news", f"Singapore drinks news number {n}", None, None, published=_d(-6 - n)) for n in range(1, 8)]
    asia = [
        item("as-past", "asia", "festival", "A past festival in Japan", _d(-30), _d(-28), city="Tokyo", country="Japan"),
        item("as-1", "asia", "festival", "Tokyo Sake Fair", _d(12), _d(14), city="Tokyo", country="Japan", tags=["Ticketed"]),
        item("as-2", "asia", "release", "Seasonal release at a Niigata brewery", _d(25), city="Niigata", country="Japan"),
        item("as-3", "asia", "tasting", "Taipei sake tasting", _d(45), _d(46), city="Taipei", country="Taiwan"),
        item("as-4", "asia", "trade fair", "A Seoul drinks trade show", _d(80), _d(83), city="Seoul", country="South Korea", tags=["Trade only"]),
        item("as-news-new", "asia", "news", "A sake export record for the year", None, None, published=_d(-12), city=None, country="Japan"),
        item("as-news-old", "asia", "news", "Older Asia news that should be hidden", None, None, published=_d(-75), city=None, country="Japan"),
    ]
    return {"checked": _d(-3), "singapore": sg, "asia": asia,
            "horizon": {"singapore": [{"name": "A yearly Singapore sake fair", "month": "March", "url": "https://example.com/h1"}],
                        "asia": [{"name": "A yearly Tokyo sake fair", "month": "October", "url": "https://example.com/h2"},
                                 {"name": "A yearly Osaka brewers gathering", "month": "February", "url": "https://example.com/h3"}]}}


def news_fixture_json() -> str:
    return json.dumps(news_fixture(), ensure_ascii=False, indent=1)
