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


def test_the_real_places_file_matches_the_ledger_and_the_approved_research():
    places = json.loads((SHIP / "content" / "places.json").read_text(encoding="utf-8"))["places"]
    assert len(places) == 35 and len({p["key"] for p in places}) == 35
    aliases = [a for p in places for a in p["aliases"]]
    assert len(aliases) == 35 and "Unknown" not in aliases and "Gift" not in aliases
    assert {p["name"] for p in places if p["status"] == "draft"} == {"Ripple Sake", "Shoot Taproom", "Yakitori Yatagarasu / HANARE"}
    listed = {p["name"] for p in places if p["status"] == "listed"}
    assert listed == {"Sake Hub", "Mangwoo Makgeolli Bistro", "Hakkou Cafe 日本酒專賣店", "DoSake Bistro", "Space Box", "Yaki Soul Izakaya", "Sukseongdo",
                      "魚光る | SAKANAHIKARU"}, listed                                   # the owner: show their links, but no write-up
    assert all(p["status"] in ("draft", "listed", "approved") for p in places)
    for p in places:
        links = [p["website"], p["maps"]] + [s["url"] for s in p["socials"]]
        for url in filter(None, links):
            assert url.startswith("https://"), (p["key"], url)
            assert not re.search(r"[?&](gclid|srsltid|gad_source|gad_campaignid|hl|utm_[a-z]+|fbclid|igshid)=", url), (p["key"], url)
        if p["status"] == "approved":
            assert p["kind"] and p["blurb"], p["key"]
        if p["status"] == "listed":
            assert not p["blurb"] and (p["maps"] or p["website"] or p["socials"]), p["key"]
        text = json.dumps(p, ensure_ascii=False)
        assert "Enfri" not in text and not re.search(r"S[$]\s*\d|\bprice", text, re.I), p["key"]
    suk = next(p for p in places if p["key"] == "sukseongdo")
    assert suk["maps"] == "https://naver.me/IFEoWAgt" and suk["status"] == "listed"           # the owner named the Naver link: it is Sukseongdo's
    # the published file holds only what an approved place may show
    pub = {p["key"]: p for p in json.loads((DOCS / "data" / "places.json").read_text(encoding="utf-8"))}
    for p in places:
        if p["status"] == "draft":
            assert pub[p["key"]]["blurb"] is None and pub[p["key"]]["website"] is None and pub[p["key"]]["socials"] == [] and "maps" not in pub[p["key"]]
        elif p["status"] == "listed":
            q = pub[p["key"]]
            assert q["blurb"] is None and q["kind"] == p["kind"] and q["country"] == p["country"] and (q["website"] or q["socials"] or q["mapLinks"])
        else:
            assert pub[p["key"]]["blurb"] == p["blurb"]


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


def test_a_maps_link_is_checked_for_https():
    issues = Issues()
    places_mod.build_places([], [dict(ENTRIES[1], maps="http://maps.example/x")], issues)
    assert [i["code"] for i in issues.errors] == ["E11"]


def test_map_buttons_follow_the_owners_rule_google_first_and_a_draft_keeps_them():
    ml = places_mod.map_links
    google = "https://www.google.com/maps/place/Space+Box/@1.3,103.8,1378m/data=!3m2"
    assert ml({"name": "Space Box", "kind": "bar", "maps": google, "city": "Singapore"}) == [{"label": "Open in Google Maps", "url": google}]          # as it is
    out = ml({"name": "Matsui Shuzo", "kind": "brewery", "address": "1-6 Yoshida, Kyoto", "city": "Kyoto"})
    assert out == [{"label": "Open in Google Maps", "url": "https://www.google.com/maps/search/?api=1&query=Matsui%20Shuzo%201-6%20Yoshida%2C%20Kyoto"}]   # name + address
    assert ml({"name": "Sukseongdo", "kind": "bar", "city": "Jeju", "maps": "https://naver.me/IFEoWAgt"}) == [
        {"label": "Open in Google Maps", "url": "https://www.google.com/maps/search/?api=1&query=Sukseongdo%20Jeju"}, {"label": "Open in Naver Map", "url": "https://naver.me/IFEoWAgt"}]
    assert ml({"name": "Sake Matsuri", "kind": "event", "city": "Singapore"}) == [] and ml({"name": "Shopee", "kind": "online", "country": "Singapore"}) == []
    assert ml({"name": "Shop", "kind": "shop", "country": "Singapore"}) == []                                   # neither an address nor a city: no button
    out, _ = places_mod.build_places([_drink("a", ("Shop One", "2026-01-05"), ("The Bar", "2026-01-06"))],
                                     [dict(ENTRIES[0], kind="shop", city="X", maps="https://naver.me/abc"), dict(ENTRIES[1])], Issues())
    by = {p["key"]: p for p in out}
    assert by["shop-one"]["kind"] is None and by["shop-one"]["city"] is None                                     # a draft's research stays withheld
    assert [m["label"] for m in by["shop-one"]["mapLinks"]] == ["Open in Google Maps", "Open in Naver Map"]       # but the map buttons stay
    assert "tracking" not in json.dumps(by) and "maps" not in by["the-bar"]


def test_the_published_map_links_carry_no_tracking():
    for p in json.loads((DOCS / "data" / "places.json").read_text(encoding="utf-8")):
        for m in p["mapLinks"]:
            assert m["url"].startswith("https://") and not re.search(r"[?&](gclid|srsltid|gad_source|hl|utm_[a-z]+)=", m["url"]), (p["key"], m)
            assert m["label"] in ("Open in Google Maps", "Open in Naver Map")


def test_a_listed_place_shows_everything_but_the_write_up():
    out, _ = places_mod.build_places([_drink("a", ("Shop One", "2026-01-05"))],
                                     [dict(ENTRIES[0], status="listed", kind="bar", city="Taipei", country="Taiwan", blurb="Hidden.", website="https://s.example",
                                           socials=[{"network": "instagram", "url": "https://instagram.com/s"}])], Issues())
    p = out[0]
    assert p["blurb"] is None and p["kind"] == "bar" and p["city"] == "Taipei" and p["website"] == "https://s.example" and p["socials"] and p["mapLinks"]
    issues = Issues()
    checks.check_places({"drinks.json": json.dumps([{"id": "a"}]), "places.json": json.dumps([dict(p, blurb="Leak")])}, issues)
    assert any("Listed place" in i["message"] and "blurb" in i["message"] for i in issues.errors)
    issues = Issues()
    checks.check_places({"drinks.json": json.dumps([{"id": "a"}]), "places.json": json.dumps([p])}, issues)
    assert not issues.errors
