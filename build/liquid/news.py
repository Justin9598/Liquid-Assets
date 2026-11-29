"""The News tab's data (Plan 19 section 3): content/news.json, checked and copied to docs/data/news.json.

The news is curated at build time: the owner approves a researcher's list and the approved items go into content/news.json. The page hides
past events and old news in the visitor's own browser, so nothing here depends on the day the site was built.

content/news.json is an object:
  checked    the date the list was last refreshed (YYYY-MM-DD), or null before the first refresh
  singapore  a list of items for the Singapore section
  asia       a list of items for the Asia section
  horizon    optional {"singapore": [...], "asia": [...]}: recurring events whose next date is not announced, each {name, month, url}
An item has id, type (event, festival, tasting, trade fair, release or news), title, summary, url, source, city, country, and dates: start and
end for an event (end defaults to start), published for news. `region` is optional and must agree with the list it is in. `tags` may hold
"Ticketed" or "Trade only". No prices, as everywhere (Plan 19 D5).

  E12  an item lacks a url, a source or its dates (or has an https-less url, a bad date or an end before its start)
  W34  `checked` is more than 45 days old: a reminder to ask for a refresh. Not raised while `checked` is null.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from urllib.parse import urlparse

from .common import clean

TYPES = ("event", "festival", "tasting", "trade fair", "release", "news")
REGIONS = ("singapore", "asia")
TAGS = ("Ticketed", "Trade only")
STALE_DAYS = 45


def _text(value):
    value = clean(value)
    return str(value) if value not in (None, "") else None


def _date(value):
    text = _text(value)
    if not text:
        return None
    try:
        return dt.date.fromisoformat(text).isoformat()
    except ValueError:
        return False                                  # present but not a date


def _https(url) -> bool:
    try:
        u = urlparse(str(url))
    except ValueError:
        return False
    return u.scheme == "https" and bool(u.netloc)


def empty() -> dict:
    return {"checked": None, "singapore": [], "asia": [], "horizon": {"singapore": [], "asia": []}}


def load_news(content_dir, issues, today=None) -> dict:
    """The validated, normalised news document. A missing file is a warning (the Shops-style W20) and an empty document."""
    path = Path(content_dir) / "news.json"
    if not path.exists():
        issues.warn("W20", "content/news.json not found; the News tab will be empty")
        return empty()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        issues.error("E04", f"content/news.json is not valid JSON: {exc}")
        return empty()
    if not isinstance(data, dict):
        issues.error("E04", "content/news.json must be a JSON object")
        return empty()
    out = empty()

    checked = _date(data.get("checked"))
    if checked is False:
        issues.error("E12", f"content/news.json: 'checked' is not a date ({data.get('checked')!r})")
        checked = None
    out["checked"] = checked
    today = today or dt.date.today()
    if checked and (today - dt.date.fromisoformat(checked)).days > STALE_DAYS:
        issues.warn("W34", f"The news was last checked on {checked}, more than {STALE_DAYS} days ago: ask for a refresh")

    seen = set()
    for region in REGIONS:
        items = data.get(region) or []
        if not isinstance(items, list):
            issues.error("E04", f"content/news.json: '{region}' must be a list")
            continue
        for n, raw in enumerate(items, start=1):
            item = _item(raw, region, n, seen, issues)
            if item:
                out[region].append(item)
    horizon = data.get("horizon") or {}
    if isinstance(horizon, dict):
        for region in REGIONS:
            for n, h in enumerate(horizon.get(region) or [], start=1):
                name, month, url = (_text(h.get(k)) if isinstance(h, dict) else None for k in ("name", "month", "url"))
                if not (name and month and url and _https(url)):
                    issues.error("E12", f"content/news.json: on the horizon ({region}) entry {n} needs a name, a month and an https url")
                    continue
                out["horizon"][region].append({"name": name, "month": month, "url": url})
    return out


def _item(raw, region, n, seen, issues):
    where = f"content/news.json: {region} item {n}"
    if not isinstance(raw, dict):
        issues.error("E04", f"{where} is not an object")
        return None
    iid = _text(raw.get("id")) or f"{region}-{n}"
    title = _text(raw.get("title"))
    label = f"{where} ('{title or iid}')"
    ok = True
    if iid in seen:
        issues.error("E04", f"{label}: the id '{iid}' is used twice")
        ok = False
    seen.add(iid)
    kind = _text(raw.get("type"))
    if kind not in TYPES:
        issues.error("E04", f"{label}: type '{kind}' is not one of {', '.join(TYPES)}")
        ok = False
    if _text(raw.get("region")) not in (None, region):
        issues.error("E04", f"{label}: region '{raw.get('region')}' disagrees with the {region} list it is in")
        ok = False
    if not title:
        issues.error("E12", f"{label}: no title")
        ok = False
    url = _text(raw.get("url"))
    if not url:
        issues.error("E12", f"{label}: no url")
        ok = False
    elif not _https(url):
        issues.error("E12", f"{label}: the url is not https ({url})")
        ok = False
    if not _text(raw.get("source")):
        issues.error("E12", f"{label}: no source")
        ok = False
    start, end, published = _date(raw.get("start")), _date(raw.get("end")), _date(raw.get("published"))
    if False in (start, end, published):
        issues.error("E12", f"{label}: a date is not YYYY-MM-DD")
        ok = False
    elif kind == "news":
        if not published:
            issues.error("E12", f"{label}: a news item needs a 'published' date")
            ok = False
    elif kind in TYPES:
        if not start:
            issues.error("E12", f"{label}: an event needs a 'start' date")
            ok = False
        else:
            end = end or start
            if end < start:
                issues.error("E12", f"{label}: ends before it starts")
                ok = False
    tags = [t for t in (raw.get("tags") or []) if t]
    bad = [t for t in tags if t not in TAGS]
    if bad:
        issues.error("E04", f"{label}: tags {bad} are not among {', '.join(TAGS)}")
        ok = False
    if not ok:
        return None
    return {"id": iid, "region": region, "type": kind, "title": title, "start": start if kind != "news" else None, "end": end if kind != "news" else None,
            "published": published if kind == "news" else None, "city": _text(raw.get("city")), "country": _text(raw.get("country")),
            "summary": _text(raw.get("summary")), "url": url, "source": _text(raw.get("source")), "tags": tags}
