"""The write-ups (Plan 21): content/stories.json -> `story` on each drink page, from the approved entries only.

  E15  an approved write-up holds a price, a URL, or a phrase from the owner's Tasting Notes sheet (it fails the build)
  W36  an approved write-up uses a hype word, or is shorter than 80 or longer than 500 characters
  I06  how many drinks have no approved write-up
  E04  the file is not valid JSON, or an entry is malformed (no text, or a status that is not approved or draft)

The `basis` of an entry (URLs, "ledger specs", "owner notes (private)") is internal and is never published.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

STATUSES = ("approved", "draft")
MIN_LEN, MAX_LEN = 80, 500

HYPE = ("exquisite", "elevate", "elevates", "elevated", "unparalleled", "symphony", "a journey", "perfect harmony", "delight", "delights",
        "delightful", "delightfully", "stunning", "masterpiece", "nectar", "divine", "heavenly", "sublime", "unforgettable", "world-class",
        "must-try", "ethereal", "breathtaking", "luxurious", "indulgent")
_PRICE = re.compile(r"(?:S\s?\$|US\s?\$|\$|¥|￥|€|£)\s?\d|\d\s?(?:円|yen\b|sgd\b|usd\b)|円", re.I)
_URL = re.compile(r"https?://|www\.|\b[a-z0-9-]+\.(?:com|jp|sg|net|org|co)\b", re.I)


def _has_word(text, term):
    return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None


def load_stories(content_dir, issues):
    """content/stories.json as {drink id: entry}, or None when the file is missing (one W20)."""
    path = Path(content_dir) / "stories.json"
    if not path.exists():
        issues.warn("W20", "content/stories.json not found; no drink has a write-up")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        issues.error("E04", f"content/stories.json is not valid JSON: {exc}")
        return None
    if not isinstance(data, dict):
        issues.error("E04", "content/stories.json must be a JSON object")
        return None
    return {k: v for k, v in data.items() if not k.startswith("_")}


def apply_stories(drinks, stories, issues):
    """Set d["story"] on drinks with an approved entry (a draft publishes nothing) and give I06. Returns {"approved", "draft", "none"}."""
    by_id = {d["id"]: d for d in drinks}
    approved = {}
    counts = {"approved": 0, "draft": 0}
    for did, e in (stories or {}).items():
        if did not in by_id:
            issues.warn("W16", f"content/stories.json has an entry for '{did}', which is not a drink in the ledger; it is ignored")
            continue
        if not isinstance(e, dict) or not isinstance(e.get("text"), str) or not e["text"].strip() or e.get("status") not in STATUSES:
            issues.error("E04", f"write-up for '{did}' needs a text and a status of approved or draft", drink=by_id[did]["name"])
            continue
        counts[e["status"]] += 1
        if e["status"] == "approved":
            approved[did] = " ".join(e["text"].split())
    for d in drinks:
        if d["id"] in approved:
            d["story"] = approved[d["id"]]
    d_approved = sum(1 for d in drinks if d["id"] in approved)
    none = len(drinks) - d_approved
    if none:
        issues.info("I06", f"{none} of {len(drinks)} drinks have no approved write-up")
    return {**counts, "none": none, "approved_text": approved}


def check_stories(drinks, approved_text, tasting_terms, issues):
    """E15 and W36 over the approved write-ups. `tasting_terms` is the deny-list from the ledger's Tasting Notes sheet (never copied out)."""
    by_id = {d["id"]: d for d in drinks}
    for did, text in sorted(approved_text.items()):
        name = by_id[did]["name"]
        low = " ".join(text.split()).casefold()
        if _PRICE.search(text):
            issues.error("E15", f"write-up for '{did}' holds a price", drink=name)
        if _URL.search(text):
            issues.error("E15", f"write-up for '{did}' holds a URL", drink=name)
        for t in tasting_terms:
            if len(t.split()) >= 2 and t in low:
                issues.error("E15", f"write-up for '{did}' holds a phrase from the owner's Tasting Notes ('{t}')", drink=name)
        hits = [h for h in HYPE if _has_word(low, h)]
        if hits:
            issues.warn("W36", f"write-up for '{did}' uses hype words: {', '.join(hits)}", drink=name)
        if not MIN_LEN <= len(text) <= MAX_LEN:
            issues.warn("W36", f"write-up for '{did}' is {len(text)} characters (aim for {MIN_LEN} to {MAX_LEN})", drink=name)
