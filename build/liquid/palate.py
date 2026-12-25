"""The tasting notes (Plan 24 section 3): content/palate.json -> `palate` on each drink page, from the approved entries only.

Each entry holds up to five short plain-words fields (aroma, palate, finish, serve, pair), where the information came from, and which
bottling it describes. It is research from published sources (the label, the brewery, sellers, critics), never the owner's own tasting.

  E18  an approved entry has a bad scope, no scopeNote where one is needed, an empty basis, a price, a URL, a phrase from the ledger's
       Tasting Notes sheet, a `from` value that is not a known kind, or a field that is not text
  W37  a field is over 120 characters, or uses a hype word (the W36 list)
  E19  (Plan 25) a `temp` has an unknown zone, a zone in both lists, an empty `best`, no text, a field that is too long, a price, a URL, or
       no `serve` beside it
  I07  how many drinks have no approved entry, and how many entries there are for each scope
  E04  the file is not valid JSON, or an entry is malformed (not an object, or a status that is not approved or draft)

`basis` (the links, the fields each supports, the date read) is internal and is never published.
"""
from __future__ import annotations

import json
from pathlib import Path

from .stories import HYPE, _PRICE, _URL, _has_word

STATUSES = ("approved", "draft")
SCOPES = ("exact", "other-year", "sibling")
FROM_KINDS = ("label", "brewery", "seller", "critic", "drinkers")
FIELDS = (("aroma", "Aroma"), ("palate", "Palate"), ("finish", "Finish"), ("serve", "Serve"), ("pair", "Goes with"))
MAX_FIELD = 120
ZONES = ("cold", "cool", "room", "warm", "hot")      # Plan 25: serving temperature zones
MAX_TEMP_TEXT = 45
MAX_TEMP_TIP = 120

_FROM_WORDS = {"label": "the label", "brewery": "the brewery", "seller": "a seller", "critic": "a critic", "drinkers": "drinkers"}


def load_palate(content_dir, issues):
    """content/palate.json as {drink id: entry}, or None when the file is missing (the site then has no Tasting Notes card)."""
    path = Path(content_dir) / "palate.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        issues.error("E04", f"content/palate.json is not valid JSON: {exc}")
        return None
    if not isinstance(data, dict):
        issues.error("E04", "content/palate.json must be a JSON object")
        return None
    return {k: v for k, v in data.items() if not k.startswith("_")}


def _join(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def source_line(entry):
    """The line at the foot of the card: the kinds of source, then (for another release or a sibling) what it describes."""
    kinds = [_FROM_WORDS[k] for k in entry.get("from") or [] if k in _FROM_WORDS]
    line = f"From {_join(kinds)}." if kinds else ""
    note = (entry.get("scopeNote") or "").strip()
    if entry.get("scope") != "exact" and note:
        line = f"{line} {note}".strip()
    return line


def apply_palate(drinks, palate, issues):
    """Set d["notes"] on drinks with an approved entry (a draft publishes nothing). Returns {"approved", "draft", "none", "scopes"}."""
    by_id = {d["id"]: d for d in drinks}
    counts = {"approved": 0, "draft": 0}
    scopes = {s: 0 for s in SCOPES}
    for did, e in (palate or {}).items():
        if did not in by_id:
            issues.warn("W16", f"content/palate.json has an entry for '{did}', which is not a drink in the ledger; it is ignored")
            continue
        if not isinstance(e, dict) or e.get("status") not in STATUSES:
            issues.error("E04", f"tasting notes for '{did}' need a status of approved or draft", drink=by_id[did]["name"])
            continue
        counts[e["status"]] += 1
        if e["status"] != "approved":
            continue
        rows = [{"label": label, "text": " ".join(e[key].split())} for key, label in FIELDS
                if isinstance(e.get(key), str) and e[key].strip()]
        scope = e.get("scope")
        if scope in scopes:
            scopes[scope] += 1
        d = by_id[did]
        if rows:
            d["palate"] = {"rows": rows, "source": source_line(e)}
            t = e.get("temp")
            if isinstance(t, dict) and any(r["label"] == "Serve" for r in rows):          # Plan 25: the Serve row becomes the zone blocks
                d["palate"]["temp"] = {"best": list(t.get("best") or []), "ok": list(t.get("ok") or []), "text": t.get("text"), "tip": t.get("tip")}
    have = sum(1 for d in drinks if d.get("palate"))
    none = len(drinks) - have
    issues.info("I07", f"{none} of {len(drinks)} drinks have no approved tasting notes; entries by scope: "
                       + ", ".join(f"{n} {s}" for s, n in scopes.items()))
    return {**counts, "none": none, "scopes": scopes}


def check_palate(drinks, palate, tasting_terms, issues):
    """E18 and W37 over the approved entries. `tasting_terms` is the deny-list from the ledger's Tasting Notes sheet (never copied out)."""
    by_id = {d["id"]: d for d in drinks}
    for did, e in sorted((palate or {}).items()):
        if did not in by_id or not isinstance(e, dict) or e.get("status") != "approved":
            continue
        name = by_id[did]["name"]
        published = [(key, e.get(key)) for key, _ in FIELDS if key in e] + [("scopeNote", e.get("scopeNote"))]
        if e.get("scope") not in SCOPES:
            issues.error("E18", f"tasting notes for '{did}' have scope {e.get('scope')!r} (exact, other-year or sibling)", drink=name)
        if e.get("scope") in ("other-year", "sibling") and not (isinstance(e.get("scopeNote"), str) and e["scopeNote"].strip()):
            issues.error("E18", f"tasting notes for '{did}' describe {e.get('scope')} but have no scopeNote", drink=name)
        basis = e.get("basis")
        label_ok = isinstance(e.get("from"), list) and "label" in e["from"]       # a label photo is a private basis; no URL is invented for it
        if not (isinstance(basis, list) and basis and all(isinstance(b, dict) and (b.get("url") or (label_ok and b.get("label"))) for b in basis)):
            issues.error("E18", f"tasting notes for '{did}' have an empty or malformed basis", drink=name)
        kinds = e.get("from")
        if not (isinstance(kinds, list) and kinds and all(k in FROM_KINDS for k in kinds)):
            issues.error("E18", f"tasting notes for '{did}' need a `from` list of {', '.join(FROM_KINDS)}", drink=name)
        if not any(isinstance(e.get(key), str) and e[key].strip() for key, _ in FIELDS):
            issues.error("E18", f"tasting notes for '{did}' have no text in any field", drink=name)
        for key, val in published:
            if val is None:                                  # a field with no source is simply left out
                continue
            if not isinstance(val, str):
                issues.error("E18", f"tasting notes for '{did}': {key} is not text", drink=name)
                continue
            low = " ".join(val.split()).casefold()
            if _PRICE.search(val):
                issues.error("E18", f"tasting notes for '{did}': {key} holds a price", drink=name)
            if _URL.search(val):
                issues.error("E18", f"tasting notes for '{did}': {key} holds a URL", drink=name)
            for t in tasting_terms:
                if len(t.split()) >= 2 and t in low:
                    issues.error("E18", f"tasting notes for '{did}': {key} holds a phrase from the owner's Tasting Notes ('{t}')", drink=name)
            if key != "scopeNote":
                if len(val) > MAX_FIELD:
                    issues.warn("W37", f"tasting notes for '{did}': {key} is {len(val)} characters (up to {MAX_FIELD})", drink=name)
                hits = [h for h in HYPE if _has_word(low, h)]
                if hits:
                    issues.warn("W37", f"tasting notes for '{did}': {key} uses hype words: {', '.join(hits)}", drink=name)


def check_temp(drinks, palate, tasting_terms, issues):
    """E19 over the `temp` of approved entries (Plan 25 section 4)."""
    by_id = {d["id"]: d for d in drinks}
    for did, e in sorted((palate or {}).items()):
        if did not in by_id or not isinstance(e, dict) or e.get("status") != "approved" or e.get("temp") is None:
            continue
        name = by_id[did]["name"]
        t = e["temp"]

        def bad(msg):
            issues.error("E19", f"serving temperature for '{did}': {msg}", drink=name)
        if not isinstance(t, dict):
            bad("temp must be an object")
            continue
        best, ok = t.get("best"), t.get("ok") or []
        if not (isinstance(best, list) and best):
            bad("best is empty")
            best = []
        if not isinstance(ok, list):
            bad("ok must be a list")
            ok = []
        for z in list(best) + list(ok):
            if z not in ZONES:
                bad(f"unknown zone {z!r} ({', '.join(ZONES)})")
        if set(best) & set(ok):
            bad(f"zone in both best and ok: {', '.join(sorted(set(best) & set(ok)))}")
        text, tip = t.get("text"), t.get("tip")
        if not (isinstance(text, str) and text.strip()):
            bad("no text")
        elif len(text) > MAX_TEMP_TEXT:
            bad(f"text is {len(text)} characters (up to {MAX_TEMP_TEXT})")
        if tip is not None and not isinstance(tip, str):
            bad("tip is not text")
        elif isinstance(tip, str) and len(tip) > MAX_TEMP_TIP:
            bad(f"tip is {len(tip)} characters (up to {MAX_TEMP_TIP})")
        if not (isinstance(e.get("serve"), str) and e["serve"].strip()):
            bad("there is no serve beside it")
        for key, val in (("text", text), ("tip", tip)):
            if not isinstance(val, str):
                continue
            low = " ".join(val.split()).casefold()
            if _PRICE.search(val):
                bad(f"{key} holds a price")
            if _URL.search(val):
                bad(f"{key} holds a URL")
            for term in tasting_terms:
                if len(term.split()) >= 2 and term in low:
                    bad(f"{key} holds a phrase from the owner's Tasting Notes ('{term}')")


def search_text(d):
    """The notes as one string for the site search (empty when the drink has none)."""
    n = d.get("palate")
    return " ".join(r["text"] for r in n["rows"]) if n else ""
