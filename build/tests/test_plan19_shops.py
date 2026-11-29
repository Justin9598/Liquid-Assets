"""Plan 19 section 2: the Shops data (content/places.json joined to the ledger's Bought From), its checks and the front end's wiring."""
import json
import re
import sys
from pathlib import Path

SHIP = Path(__file__).resolve().parents[2]
DOCS = SHIP / "docs"
JS = DOCS / "assets" / "js"
sys.path.insert(0, str(SHIP / "build" / "tools"))

from fixture import make_project                      # noqa: E402
from liquid import checks, places as places_mod      # noqa: E402
from liquid.common import Issues                      # noqa: E402
from liquid.pipeline import run                       # noqa: E402


def _drink(did, *visits):
    return {"id": did, "name": did.title(), "visits": [{"where": w, "date": d, "_row": 2} for w, d in visits]}


ENTRIES = [
    {"key": "shop-one", "name": "Shop One", "aliases": ["Shop One", "shop 1"], "status": "draft"},
    {"key": "the-bar", "name": "The Bar", "aliases": ["The Bar"], "status": "approved", "kind": "bar", "city": "Singapore", "country": "Singapore",
     "blurb": "A bar. It pours sake.", "website": "https://bar.example", "socials": [{"network": "instagram", "url": "https://instagram.com/bar"}],
     "address": "1 Road"},
    {"key": "empty-place", "name": "Empty Place", "aliases": ["Empty Place"], "status": "draft"},
]


def test_places_join_aliases_count_drinks_and_find_the_visit_range():
    drinks = [_drink("a", ("Shop One", "2026-01-05"), ("shop 1", "2026-03-09")), _drink("b", ("The Bar", None), ("Unknown", "2026-02-01")),
              _drink("c", ("Gift", "2026-02-02"), (None, None), ("Nowhere Ltd", "2026-04-01")), _drink("d", ("Shop One", "2025-12-24"))]
    issues = Issues()
    out, _ = places_mod.build_places(drinks, [dict(e) for e in ENTRIES], issues)
    by = {p["key"]: p for p in out}
    assert by["shop-one"]["drinkCount"] == 2 and by["shop-one"]["first"] == "2025-12-24" and by["shop-one"]["last"] == "2026-03-09"
    assert [v["date"] for v in by["shop-one"]["visits"]] == ["2026-03-09", "2026-01-05", "2025-12-24"]          # newest first
    assert by["the-bar"]["drinkCount"] == 1 and by["the-bar"]["first"] is None
    assert drinks[0]["visits"][0]["place"] == "shop-one" and drinks[0]["visits"][1]["place"] == "shop-one"
    assert drinks[1]["visits"][1]["place"] is None and drinks[2]["visits"][0]["place"] is None        # Unknown and Gift have no place link
    assert issues.counts("warning") == {"W32": 1, "W33": 1}                                            # Nowhere Ltd has no place; Empty Place has no drinks
    assert "Nowhere Ltd" in next(i["message"] for i in issues.items if i["code"] == "W32")
    assert not places_mod.is_place_value(None) and not places_mod.is_place_value(" unknown ") and not places_mod.is_place_value("GIFT")


def test_a_draft_place_shows_ledger_facts_only_and_an_approved_one_shows_its_write_up():
    out, _ = places_mod.build_places([_drink("a", ("Shop One", "2026-01-05"), ("The Bar", "2026-01-06"))],
                                     [dict(ENTRIES[0], kind="shop", blurb="Secret.", website="https://s.example", city="X"), dict(ENTRIES[1])], Issues())
    by = {p["key"]: p for p in out}
    d = by["shop-one"]
    assert d["status"] == "draft" and all(d[f] in (None, []) for f in ("kind", "city", "country", "native", "blurb", "website", "address", "socials"))
    assert by["the-bar"]["blurb"] == "A bar. It pours sake." and by["the-bar"]["socials"][0]["network"] == "instagram"


def test_a_link_that_is_not_https_is_e11_and_bad_entries_are_e04():
    issues = Issues()
    places_mod.build_places([], [dict(ENTRIES[1], website="http://bar.example"), dict(ENTRIES[0], socials=[{"network": "x", "url": "ftp://x"}], status="approved")], issues)
    assert [i["code"] for i in issues.errors] == ["E11", "E11"]
    issues = Issues()
    places_mod.build_places([], [{"name": "A", "key": "a", "aliases": ["Same"]}, {"name": "B", "key": "b", "aliases": ["same"]}, {"name": "C", "key": "A b"},
                                 {"name": "D", "key": "d", "status": "maybe", "kind": "castle"}], issues)
    assert {i["code"] for i in issues.errors} == {"E04"} and len(issues.errors) == 4


def test_a_draft_place_that_publishes_research_fails_the_privacy_check():
    files = {"drinks.json": json.dumps([{"id": "a"}]), "places.json": json.dumps([{
        "key": "k", "name": "K", "status": "draft", "kind": "bar", "native": None, "city": None, "country": None, "blurb": "Secret", "website": None,
        "socials": [{"network": "x", "url": "https://x.com/k"}], "address": None, "drinkCount": 1, "first": None, "last": None,
        "visits": [{"id": "a", "date": None}, {"id": "ghost", "date": None}]}])}
    issues = Issues()
    checks.check_places(files, issues)
    msgs = " ".join(i["message"] for i in issues.errors)
    assert "publishes kind" in msgs and "publishes blurb" in msgs and "publishes socials" in msgs and "ghost" in msgs


def test_the_pipeline_publishes_places_and_links_each_visit(tmp_path):
    ship = make_project(tmp_path)
    (ship / "content" / "places.json").write_text(json.dumps({"places": [
        {"key": "sake-hub", "name": "Sake Hub", "aliases": ["Sake Hub"], "status": "draft"},
        {"key": "shop-one", "name": "Shop One", "aliases": ["Shop One"], "status": "approved", "kind": "shop", "blurb": "A shop.", "website": "https://one.example"}]}),
        encoding="utf-8")
    res = run(ship)
    assert res.exit_code == 0, res.issues.errors
    data = ship / "docs" / "data"
    places = json.loads((data / "places.json").read_text(encoding="utf-8"))
    by = {p["key"]: p for p in places}
    assert by["sake-hub"]["drinkCount"] == 1 and by["sake-hub"]["blurb"] is None and by["shop-one"]["kind"] == "shop"
    visits = json.loads((data / "drinks" / "sake-a.json").read_text(encoding="utf-8"))["visits"]
    assert {v["where"]: v["place"] for v in visits} == {"Sake Hub": "sake-hub", None: None}           # the Unknown visit has no place
    codes = res.issues.counts("warning")
    assert codes.get("W32") == 2 and "W33" not in codes                                               # Shop Two and Wine Shop have no place
    assert "price" not in (data / "places.json").read_text(encoding="utf-8").lower()
    assert res.summary["places"] == 2


def test_the_pipeline_without_a_places_file_warns_and_publishes_an_empty_list(tmp_path):
    ship = make_project(tmp_path)
    res = run(ship)
    assert res.exit_code == 0 and json.loads((ship / "docs" / "data" / "places.json").read_text(encoding="utf-8")) == []
    assert any(w["code"] == "W20" and "places.json" in w["message"] for w in res.issues.warnings)


def test_the_real_places_file_is_all_draft_names_from_the_ledger_only():
    places = json.loads((SHIP / "content" / "places.json").read_text(encoding="utf-8"))["places"]
    assert len(places) == 35 and len({p["key"] for p in places}) == 35
    for p in places:
        assert p["status"] == "draft" and p["aliases"] == [p["name"]]
        assert all(p[f] in (None, [], "") for f in ("kind", "blurb", "website", "socials", "address", "city", "country", "native")), p["key"]
    names = " ".join(p["name"].casefold() for p in places)
    assert "unknown" not in names and "gift" not in names


# ---- the front end's wiring ---------------------------------------------------------------------------------------------

def test_the_header_and_router_know_the_shops_pages():
    shell = (JS / "shell.js").read_text(encoding="utf-8")
    labels = re.findall(r"label: '([^']+)', href: '(#/[^']*)'", shell.split("export const NAV", 1)[1].split("];", 1)[0])
    assert [name for name, _ in labels][-3:] == ["Makers", "Shops", "About"] and ("Shops", "#/shops") in labels
    main = (JS / "main.js").read_text(encoding="utf-8")
    assert "a === 'shops'" in main and "a === 'shop' && b" in main and "shops: () => import('./shops.js')" in main and "shop: () => import('./shop.js')" in main
    drink = (JS / "drink.js").read_text(encoding="utf-8")
    assert "#/shop/${encodeURIComponent(v.place)}" in drink


def test_the_social_glyphs_are_phosphor_files_with_the_same_path_data_in_icons_js():
    icons = (JS / "icons.js").read_text(encoding="utf-8")
    for name in ("instagram-logo", "facebook-logo", "x-logo", "tiktok-logo", "youtube-logo", "globe", "map-pin", "link"):
        svg = (DOCS / "assets" / "icons" / f"{name}.svg").read_text(encoding="utf-8")
        path = re.search(r'<path d="([^"]+)"', svg).group(1)
        assert f'"{name}"' in icons and path in icons, name
