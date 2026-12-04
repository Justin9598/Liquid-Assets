"""Flavour profiles for the quiz (Plan 20 section 1).

`content/flavours.json` holds one entry per drink ID: the six scores (1 to 5), a `source` (estimate, researched or owner)
and a private `basis`. The build publishes only the six numbers and a `profileEstimated` flag. This module has the
estimate rules too, so the estimate tool and the build agree on one definition of each scale.

  E13  a score outside 1-5, a missing scale, or a bad source
  W35  a drink with no profile: it is left out of the quiz
  I05  how many profiles are still estimates
"""
from __future__ import annotations

import json
from pathlib import Path

from .ledger import to_number

SCALES = ["sweet", "body", "zing", "aroma", "fizz", "funk"]
SOURCES = ("estimate", "researched", "owner")
RANK = {"estimate": 0, "researched": 1, "owner": 2}

# The values the estimate rules use (Plan 20 section 1.3). Tuned values are noted in the step report.
RULES = {
    "smv_bands": [(-5.5, 1), (-1.5, 2), (2.5, 3), (6.5, 4)],          # SMV below the edge gives the score; above all gives 5
    "sweet_start": 3, "sweet_start_sugary": 1, "sweet_start_cloudy": 2, "sweet_sweet_style": -2,
    "acidity_bands": [(1.25, 2), (1.65, 3)],                           # below the edge gives the score; above all gives 4
    "zing_start": 3,
    "body_start": 3, "body_genshu": 1, "body_heavy_style": 1, "body_strong": 1, "body_light": -1, "body_sparkling": -1,
    "abv_strong": 18, "abv_light": 12,
    "aroma_start": 3, "aroma_fruity_grade": -1, "aroma_savoury_style": 1, "aroma_sugary": -2,
    "fizz_sparkling": 5, "fizz_beer": 4, "fizz_lively": 2, "fizz_still": 1,
    "funk_start": 2, "funk_wild_style": 1, "funk_cloudy": 1, "funk_natural": 1,
    # Tuned 2026-12-04 (the plain rules left most sake at 3/3/3): extra signals the ledger already holds.
    "rpr_polished": 45, "rpr_rustic": 65,                               # polishing ratio: low = more polished
    "zing_nama": 1, "zing_sparkling": 1, "zing_hopped": 1,
    "sweet_cloudy": -1, "sweet_plain_grade": 1,
    "body_polished": -1, "body_rustic": 1, "body_plain_grade": -1,
    "aroma_rice_grade": 1,
    "rice": {"gohyakumangoku": {"sweet": 1, "zing": 1}, "omachi": {"body": 1, "aroma": 1}},
    "other": {                                                          # non-sake drinks: what the category implies
        "beer": {"sweet": 1, "zing": 1, "body": -1}, "stout-porter": {"body": 2, "aroma": 1, "sweet": 0},
        "ipa": {"zing": 1}, "wheat": {"aroma": -1}, "saison": {"aroma": -1, "funk": 1}, "specialty": {"funk": 1},
        "wine-red": {"body": 1, "aroma": 1}, "wine-white": {"aroma": -1},
        "spirits": {"sweet": 1, "zing": 1}, "whisky": {"aroma": 1, "funk": 1}, "gin": {"aroma": -1, "zing": 1},
        "makgeolli": {"body": 1, "funk": 1, "zing": 1}, "highball": {"fizz": 4},
    },
}

FRUITY_GRADES = {"daiginjo", "junmai-daiginjo", "ginjo", "junmai-ginjo"}
HEAVY = {"nigori", "doburoku", "kijoshu", "cask-aged"}
SAVOURY = {"kimoto", "yamahai", "taruzake", "cask-aged", "yukimuro aged"}
WILD = {"muroka", "kimoto", "yamahai", "mizumoto"}
LIVELY = {"nama", "origarami", "arabashiri"}


def _clamp(n):
    return max(1, min(5, int(n)))


def _band(value, bands, top):
    for edge, score in bands:
        if value < edge:
            return score
    return top


def estimate(d, rules=None):
    """The six estimated scores for one drink (a model.py drink dict, after classify), and a short private basis."""
    r = rules or RULES
    styles = {s.casefold() for s in d.get("styles") or []}
    cat, sub, core = d.get("category"), d.get("sub"), d.get("core_category")
    detail = d.get("detail") or {}
    sake = detail.get("Sake Detail") or {}
    smv = to_number(sake.get("SMV"))
    acidity = to_number(sake.get("Acidity"))
    abv = d.get("abv")
    used = []

    # sweet
    sugary = "flavoured" in styles or cat in ("umeshu", "liqueur")
    if smv is not None:
        sweet = _band(smv, r["smv_bands"], 5)
        used.append(f"SMV {smv:g}")
    else:
        sweet = r["sweet_start_sugary"] if sugary else (
            r["sweet_start_cloudy"] if (core == "Makgeolli" or "doburoku" in styles) else r["sweet_start"])
    if styles & {"kijoshu", "dessert"}:
        sweet += r["sweet_sweet_style"]

    # body
    body = r["body_start"]
    if "genshu" in styles:
        body += r["body_genshu"]
    if styles & HEAVY:
        body += r["body_heavy_style"]
    if abv is not None and abv >= r["abv_strong"]:
        body += r["body_strong"]
    elif abv is not None and abv <= r["abv_light"]:
        body += r["body_light"]
    if "sparkling" in styles:
        body += r["body_sparkling"]

    # zing
    if acidity is not None:
        zing = _band(acidity, r["acidity_bands"], 4)
        used.append(f"acidity {acidity:g}")
    else:
        zing = r["zing_start"]
    if styles & {"kimoto", "yamahai", "mizumoto"}:
        zing += 1
    if cat == "wine":
        zing += 1

    # aroma (1 fruity and floral ... 5 savoury and earthy)
    aroma = r["aroma_start"]
    if sub in FRUITY_GRADES:
        aroma += r["aroma_fruity_grade"]
    if styles & SAVOURY:
        aroma += r["aroma_savoury_style"]
    if "flavoured" in styles or cat == "umeshu":
        aroma += r["aroma_sugary"]

    # fizz
    beer = cat == "fermented" and core != "Makgeolli"
    if "sparkling" in styles:
        fizz = r["fizz_sparkling"]
    elif beer or "hopped" in styles:
        fizz = r["fizz_beer"]
    elif styles & LIVELY:
        fizz = r["fizz_lively"]
    else:
        fizz = r["fizz_still"]

    # funk
    funk = r["funk_start"]
    if styles & WILD:
        funk += r["funk_wild_style"]
    if styles & {"doburoku", "nigori"}:
        funk += r["funk_cloudy"]
    if cat == "wine" and any("natural" in s for s in styles):
        funk += r["funk_natural"]

    # tuned extras
    if "nama" in styles:
        zing += r["zing_nama"]
    if "sparkling" in styles:
        zing += r["zing_sparkling"]
    if "hopped" in styles:
        zing += r["zing_hopped"]
    if styles & {"nigori", "doburoku"} and smv is None:
        sweet += r["sweet_cloudy"]
    rpr = to_number(sake.get("Milling % (RPR)"))
    if cat == "sake":
        if rpr is not None and rpr <= r["rpr_polished"]:
            body += r["body_polished"]
        elif rpr is not None and rpr >= r["rpr_rustic"]:
            body += r["body_rustic"]
        if sub in ("honjozo", "futsushu"):
            sweet += r["sweet_plain_grade"]
            body += r["body_plain_grade"]
        if sub in ("junmai", "tokubetsu-junmai", "honjozo", "futsushu"):
            aroma += r["aroma_rice_grade"]
        rice = (sake.get("Rice") or "").casefold().replace(" ", "")
        for name, adj in r["rice"].items():
            if name in rice:
                sweet += adj.get("sweet", 0)
                zing += adj.get("zing", 0)
                body += adj.get("body", 0)
                aroma += adj.get("aroma", 0)
                used.append(f"rice {name}")
    else:
        keys = []
        if beer:
            keys += ["beer", sub]
        if cat == "wine":
            colour = (detail.get("Wine Detail") or {}).get("Colour") or ""
            keys.append("wine-white" if colour.casefold() in ("white", "rosé", "rose", "sparkling") else "wine-red")
        if cat == "spirits":
            keys += ["spirits", sub]
        if core == "Makgeolli":
            keys.append("makgeolli")
        if sub == "highball":
            keys.append("highball")
        for k in keys:
            adj = r["other"].get(k, {})
            sweet += adj.get("sweet", 0)
            body += adj.get("body", 0)
            zing += adj.get("zing", 0)
            aroma += adj.get("aroma", 0)
            funk += adj.get("funk", 0)
            if "fizz" in adj:
                fizz = max(fizz, adj["fizz"])

    scores = {"sweet": _clamp(sweet), "body": _clamp(body), "zing": _clamp(zing),
              "aroma": _clamp(aroma), "fizz": _clamp(fizz), "funk": _clamp(funk)}
    basis = "rule-based estimate from " + (", ".join(used + [f"styles {', '.join(sorted(styles))}"] if styles else used)
                                           or "category and grade")
    return scores, basis


# ---------------------------------------------------------------- the file

def load_flavours(content_dir, issues):
    """content/flavours.json as {drink id: entry}, or None when the file is missing (one W20, no per-drink W35)."""
    path = Path(content_dir) / "flavours.json"
    if not path.exists():
        issues.warn("W20", "content/flavours.json not found; the quiz has no flavour profiles")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        issues.error("E04", f"content/flavours.json is not valid JSON: {exc}")
        return None
    if not isinstance(data, dict):
        issues.error("E04", "content/flavours.json must be a JSON object")
        return None
    return {k: v for k, v in data.items() if not k.startswith("_")}


def validate_entry(did, e):
    """Problems with one entry, as a list of messages (empty when it is fine)."""
    if not isinstance(e, dict):
        return ["entry must be an object"]
    out = []
    for s in SCALES:
        v = e.get(s)
        if v is None:
            out.append(f"missing scale '{s}'")
        elif isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 5:
            out.append(f"'{s}' is {v!r}; it must be a whole number from 1 to 5")
    if e.get("source") not in SOURCES:
        out.append(f"source must be one of {', '.join(SOURCES)}")
    return out


def apply_flavours(drinks, flavours, issues):
    """Set d["profile"] (six numbers) and d["profile_estimated"] on drinks with an entry. Returns counts."""
    counts = {"estimate": 0, "researched": 0, "owner": 0, "none": 0}
    by_id = {d["id"]: d for d in drinks}
    for d in drinks:
        d["profile"], d["profile_estimated"] = None, False
    if flavours is None:
        return counts
    for did, e in flavours.items():
        if did not in by_id:
            issues.warn("W16", f"content/flavours.json has an entry for '{did}', which is not a drink in the ledger; it is ignored")
            continue
        problems = validate_entry(did, e)
        for p in problems:
            issues.error("E13", f"flavour profile for '{did}': {p}", drink=by_id[did]["name"])
        if problems:
            continue
        d = by_id[did]
        d["profile"] = {s: e[s] for s in SCALES}
        d["profile_estimated"] = e["source"] == "estimate"
        counts[e["source"]] += 1
    for d in drinks:
        if d["profile"] is None:
            counts["none"] += 1
            issues.warn("W35", "Drink has no flavour profile, so the quiz leaves it out", drink=d["name"])
    if counts["estimate"]:
        issues.info("I05", f"{counts['estimate']} of {len(drinks)} flavour profiles are still estimates")
    return counts
