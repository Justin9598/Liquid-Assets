"""The Shops tab's data (Plan 19 section 2): where each drink was bought, joined to content/places.json.

Every Core row's `Bought From` is matched to a place through the place's `aliases` (the exact ledger strings). `Unknown`, `Gift` and
blank are never places. A place with `status: draft` publishes only what the ledger knows (its name, how many drinks, when, which
drinks); the research fields (kind, city, country, native name, blurb, website, socials, address) are published only for `approved`
places, the same rule as draft producers (Plan 09). A `listed` place shows its kind, place, links and map buttons but no
write-up (the owner chose name, count and drinks for these places, and then asked for their links). No prices and no Notes, as everywhere.

  W32  a `Bought From` value has no place in content/places.json
  W33  a place has no drinks
  E11  a place link (website, maps or a social) is not https
  I04  how many places are still drafts
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import quote, urlparse

from .common import clean, slugify, sort_key

KINDS = ["shop", "bar", "event", "brewery", "online", "travel retail"]
NOT_PLACES = {"", "unknown", "gift"}
STATUSES = ("draft", "listed", "approved")
SAFE_KEY = re.compile(r"^[a-z0-9][a-z0-9-]*$")
RESEARCH_FIELDS = ("native", "kind", "city", "country", "blurb", "website", "address")
FIXED_KINDS = ("shop", "bar", "brewery")          # venues you can walk into: they get an "Open in Google Maps" button
_GOOGLE = re.compile(r"(^|\.)(google\.[a-z.]+|goo\.gl)$")
_NAVER = re.compile(r"(^|\.)naver\.(me|com)$")


def is_place_value(value) -> bool:
    """False for blank, `Unknown` and `Gift`: a drink with one of those has no place link."""
    text = clean(value)
    return bool(text) and str(text).casefold() not in NOT_PLACES


def _fold(value) -> str:
    return str(clean(value) or "").casefold()


def load_places(content_dir, issues) -> list:
    """content/places.json: a list of places, or an object with a `places` list. A missing file is a warning, not an error."""
    path = Path(content_dir) / "places.json"
    if not path.exists():
        issues.warn("W20", "content/places.json not found; the Shops tab will be empty")
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        issues.error("E04", f"content/places.json is not valid JSON: {exc}")
        return []
    if isinstance(data, dict):
        data = data.get("places", [])
    if not isinstance(data, list):
        issues.error("E04", "content/places.json must be a list of places (or an object with a `places` list)")
        return []
    return data


def _is_https(url) -> bool:
    try:
        u = urlparse(str(url))
    except ValueError:
        return False
    return u.scheme == "https" and bool(u.netloc)


def _text(value):
    value = clean(value)
    return str(value) if value not in (None, "") else None


def map_links(p) -> list:
    """The place's "open in a map" buttons, Google Maps first (Plan 19, the owner's rule). A real Google Maps link from the research is used as it is.
    Without one, a fixed venue (shop, bar or brewery) with an address or a city gets a Google Maps search for its name and that address or city.
    A Naver link is a second button. No tracking parameters: the links carry only what identifies the place."""
    maps = p.get("maps")
    host = (urlparse(maps).hostname or "") if maps else ""
    out = []
    if maps and _GOOGLE.search(host):
        out.append({"label": "Open in Google Maps", "url": maps})
    elif p.get("kind") in FIXED_KINDS and (p.get("address") or p.get("city")):
        query = f"{p['name']} {p.get('address') or p.get('city')}"
        out.append({"label": "Open in Google Maps", "url": f"https://www.google.com/maps/search/?api=1&query={quote(query, safe="")}"})
    if maps and _NAVER.search(host):
        out.append({"label": "Open in Naver Map", "url": maps})
    elif maps and not out:
        out.append({"label": "Open map", "url": maps})
    return out


def build_places(drinks, entries, issues) -> tuple[list, dict]:
    """Returns (places in A to Z order, {folded Bought From string: place key}). Also sets `place` on every drink visit."""
    places, by_alias, seen = [], {}, set()
    for n, e in enumerate(entries, start=1):
        if not isinstance(e, dict):
            issues.error("E04", f"content/places.json entry {n} is not an object")
            continue
        name = _text(e.get("name"))
        key = _text(e.get("key")) or (slugify(name) if name else None)
        if not name or not key:
            issues.error("E04", f"content/places.json entry {n} needs a name and a key")
            continue
        if not SAFE_KEY.match(key) or key in seen:
            issues.error("E04", f"content/places.json: place key '{key}' is not unique or not a safe route name")
            continue
        seen.add(key)
        status = _text(e.get("status")) or "draft"
        if status not in STATUSES:
            issues.error("E04", f"content/places.json: place '{name}' has status '{status}' (draft, listed or approved)")
            status = "draft"
        kind = _text(e.get("kind"))
        if kind and kind not in KINDS:
            issues.error("E04", f"content/places.json: place '{name}' has kind '{kind}' (one of {', '.join(KINDS)})")
            kind = None
        aliases = [a for a in (e.get("aliases") or []) if _text(a)]
        for a in aliases:
            f = _fold(a)
            if f in by_alias and by_alias[f] != key:
                issues.error("E04", f"content/places.json: the alias '{a}' belongs to both '{by_alias[f]}' and '{key}'")
            by_alias[f] = key
        socials = []
        for s in e.get("socials") or []:
            if isinstance(s, dict) and _text(s.get("url")):
                socials.append({"network": _text(s.get("network")) or "link", "url": _text(s["url"])})
        links = ([("website", _text(e.get("website")))] if _text(e.get("website")) else []) + ([("maps", _text(e.get("maps")))] if _text(e.get("maps")) else [])             + [(s["network"], s["url"]) for s in socials]
        for label, url in links:
            if not _is_https(url):
                issues.error("E11", f"Place '{name}': the {label} link is not https ({url})")
        places.append({"key": key, "name": name, "status": status, "kind": kind, "native": _text(e.get("native")), "city": _text(e.get("city")),
                       "country": _text(e.get("country")), "blurb": _text(e.get("blurb")), "website": _text(e.get("website")), "maps": _text(e.get("maps")),
                       "socials": socials, "address": _text(e.get("address")), "_visits": []})
    by_key = {p["key"]: p for p in places}

    # join the drinks' visits
    for d in drinks:
        for v in d["visits"]:
            v["place"] = None
            raw = v.get("where")
            if not is_place_value(raw):
                continue
            key = by_alias.get(_fold(raw))
            if key is None:
                issues.warn_once(("W32", _fold(raw)), "W32", f"'Bought From' value '{raw}' has no place in content/places.json",
                                 sheet="Core", row=v.get("_row"), drink=d["name"])
                continue
            v["place"] = key
            by_key[key]["_visits"].append({"id": d["id"], "date": v["date"]})

    out = []
    for p in places:
        visits = sorted(p.pop("_visits"), key=lambda v: (v["date"] is None, "" if v["date"] is None else _neg(v["date"]), v["id"]))
        ids = list(dict.fromkeys(v["id"] for v in visits))
        dates = sorted(v["date"] for v in visits if v["date"])
        if not ids:
            issues.warn("W33", f"Place '{p['name']}' has no drinks")
        p["mapLinks"] = map_links(p)                               # worked out first: the owner's map buttons show on a draft too
        p.pop("maps", None)
        if p["status"] == "draft":                                 # a draft shows ledger facts only
            for f in RESEARCH_FIELDS:
                p[f] = None
            p["socials"] = []
        elif p["status"] == "listed":                              # listed: everything an approved place shows, except the write-up
            p["blurb"] = None
        p.update(drinkCount=len(ids), first=dates[0] if dates else None, last=dates[-1] if dates else None, visits=visits)
        out.append(p)
    out.sort(key=lambda p: (-p["drinkCount"], sort_key(p["name"])))
    drafts = [p for p in out if p["status"] == "draft"]
    if drafts:
        issues.info("I04", f"{len(drafts)} of {len(out)} places are drafts: they show ledger facts only until the write-ups are approved")
    return out, by_alias


def _neg(date: str) -> str:
    """A sort key that puts later ISO dates first (a string sort, so each digit is complemented)."""
    return "".join(str(9 - int(c)) if c.isdigit() else c for c in date)
