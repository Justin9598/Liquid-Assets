"""Start (or extend) content/places.json from the ledger's `Bought From` values only (Plan 19 section 2.2).

One draft entry per value, except Unknown, Gift and blank: key, name, aliases and status "draft", with kind, blurb, website, socials and
address left empty for the approved write-ups. Entries already in the file are never changed, and a value that is already an alias of an
entry is not added again. The ledger is opened read-only.

    python build/tools/seed_places.py            add what is missing
    python build/tools/seed_places.py --dry-run  show what would be added
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build"))
from liquid.common import Issues, clean, slugify  # noqa: E402
from liquid.ledger import load_ledger  # noqa: E402
from liquid.places import is_place_value  # noqa: E402


def blank(key, name, alias):
    return {"key": key, "name": name, "native": None, "kind": None, "city": None, "country": None, "blurb": None, "website": None,
            "socials": [], "address": None, "aliases": [alias], "status": "draft"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=str(ROOT.parent / "Drinks Ledger.xlsx"))
    ap.add_argument("--file", default=str(ROOT / "content" / "places.json"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    path = Path(a.file)
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    places = doc.get("places", []) if isinstance(doc, dict) else doc
    have = {str(x).casefold() for p in places for x in p.get("aliases", [])}
    keys = {p["key"] for p in places}
    ledger = load_ledger(Path(a.ledger), Issues())
    values = []
    for _, row in ledger.core:
        v = clean(row.get("Bought From"))
        if is_place_value(v) and str(v).casefold() not in have and v not in values:
            values.append(v)
    added = []
    for v in values:
        key = base = slugify(v, "place")
        n = 2
        while key in keys:
            key, n = f"{base}-{n}", n + 1
        keys.add(key)
        added.append(blank(key, v, v))
    print(f"{len(added)} new draft places" + (": " + ", ".join(p["name"] for p in added) if added else ""))
    if added and not a.dry_run:
        out = {"_note": "Hand-edited. Drafts show ledger facts only; set status to approved once the write-up is approved. aliases are the exact "
                        "'Bought From' strings from the ledger. kind is one of shop, bar, event, brewery, online, travel retail.",
               "places": places + added}
        path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
