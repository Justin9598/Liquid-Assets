"""Plan 24 section 3: content/palate.json -> the Tasting Notes card data (`palate` on the drink page and in the search index),
with E18, W37 and I07. Only approved entries are published and `basis` never reaches docs/."""
import json
from pathlib import Path

from fixture import make_project
from liquid import palate as P
from liquid.common import Issues
from liquid.pipeline import run

SHIP = Path(__file__).resolve().parents[2]
BASIS = [{"url": "https://example.test/secret-basis-page", "fields": ["aroma"], "scope": "exact", "read": "2026-12-24"}]


def entry(**kw):
    e = {"aroma": "Light melon.", "palate": "Soft and clean.", "scope": "exact", "scopeNote": None, "from": ["brewery", "seller"],
         "status": "approved", "basis": BASIS}
    e.update(kw)
    return e


def build(tmp_path, palate):
    ship = make_project(tmp_path)
    (ship / "content" / "palate.json").write_text(json.dumps(palate), encoding="utf-8")
    return ship, run(ship)


def drink_json(ship, did):
    return json.loads((ship / "docs" / "data" / "drinks" / f"{did}.json").read_text(encoding="utf-8"))


def test_only_approved_entries_are_published_and_basis_never_reaches_docs(tmp_path):
    ship, res = build(tmp_path, {"sake-a": entry(), "sake-b": entry(aroma="zzdraftzz", status="draft")})
    assert res.exit_code == 0, res.issues.errors
    a = drink_json(ship, "sake-a")["palate"]
    assert a["rows"] == [{"label": "Aroma", "text": "Light melon."}, {"label": "Palate", "text": "Soft and clean."}]
    assert a["source"] == "From the brewery and a seller."
    assert "palate" not in drink_json(ship, "sake-b")
    idx = {d["id"]: d for d in json.loads((ship / "docs" / "data" / "drinks.json").read_text(encoding="utf-8"))}
    assert idx["sake-a"]["palate"] == "Light melon. Soft and clean." and "palate" not in idx["sake-b"]
    for p in (ship / "docs").rglob("*"):
        if p.is_file() and p.suffix in (".json", ".js", ".html"):
            text = p.read_text(encoding="utf-8", errors="ignore")
            assert "secret-basis-page" not in text and "zzdraftzz" not in text, p.name


def test_the_five_rows_come_in_order_and_empty_rows_are_left_out():
    drinks = [{"id": "a", "name": "A"}]
    P.apply_palate(drinks, {"a": entry(pair="Fish.", serve="Chilled.", finish="  ", aroma="Pear.", palate=None)}, Issues())
    assert [r["label"] for r in drinks[0]["palate"]["rows"]] == ["Aroma", "Serve", "Goes with"]


def test_the_source_line_names_the_kinds_and_what_another_release_or_a_sibling_describes():
    assert P.source_line({"scope": "exact", "from": ["seller"]}) == "From a seller."
    assert P.source_line({"scope": "exact", "scopeNote": "ignored", "from": ["label", "brewery", "seller"]}) == "From the label, the brewery and a seller."
    assert P.source_line({"scope": "sibling", "scopeNote": "Describes the maker's Kitashizuku bottling.", "from": ["seller"]}) \
        == "From a seller. Describes the maker's Kitashizuku bottling."


def test_e18_for_each_bad_entry():
    ds = [{"id": k, "name": k.upper()} for k in "abcdefghij"]
    issues = Issues()
    P.check_palate(ds, {
        "a": entry(scope="weird"),
        "b": entry(scope="sibling", scopeNote=None),
        "c": entry(basis=[]),
        "d": entry(aroma="Costs S$45."),
        "e": entry(aroma="See https://x.test now."),
        "f": entry(aroma="Wet stone and plum."),
        "g": entry(**{"from": ["somebody"]}),
        "h": entry(aroma=None, palate=None),
        "i": entry(scope="other-year", scopeNote="Describes the 2024 release.", pair="Fish."),
        "j": entry(status="draft", basis=[], scope="weird"),
    }, ["wet stone and plum"], issues)
    assert sorted({i["drink"] for i in issues.errors if i["code"] == "E18"}) == ["A", "B", "C", "D", "E", "F", "G", "H"]


def test_w37_for_a_long_field_and_a_hype_word():
    ds = [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}]
    issues = Issues()
    P.check_palate(ds, {"a": entry(palate="x " * 70), "b": entry(aroma="A stunning nose.")}, [], issues)
    assert sorted(i["drink"] for i in issues.warnings if i["code"] == "W37") == ["A", "B"]
    assert not issues.errors


def test_e18_fails_the_build_and_i07_counts_entries_by_scope(tmp_path):
    _, res = build(tmp_path, {"sake-a": entry(basis=[])})
    assert res.exit_code != 0 and "E18" in [i["code"] for i in res.issues.errors]
    _, res = build(tmp_path / "ok", {"sake-a": entry(), "sake-b": entry(scope="sibling", scopeNote="Describes a sibling.")})
    infos = [i["message"] for i in res.issues.items if i["code"] == "I07"]
    assert len(infos) == 1 and "1 exact" in infos[0] and "1 sibling" in infos[0] and "0 other-year" in infos[0]


def test_a_missing_file_gives_no_card_and_a_bad_one_is_e04(tmp_path):
    ship = make_project(tmp_path)
    res = run(ship)
    assert res.exit_code == 0 and "palate" not in drink_json(ship, "sake-a")
    ship2 = make_project(tmp_path / "bad")
    (ship2 / "content" / "palate.json").write_text("{not json", encoding="utf-8")
    assert "E04" in [i["code"] for i in run(ship2).issues.errors]


def test_a_label_photo_is_a_basis_only_for_a_label_sourced_entry():
    ds = [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}]
    issues = Issues()
    lab = [{"label": "Front label photo (private)", "fields": ["aroma"]}]
    P.check_palate(ds, {"a": entry(basis=lab, **{"from": ["label"]}), "b": entry(basis=lab, **{"from": ["seller"]})}, [], issues)
    assert sorted({i["drink"] for i in issues.errors if i["code"] == "E18"}) == ["B"]


def test_the_real_trial_entries_are_approved_and_published_with_no_basis():
    palate = json.loads((SHIP / "content" / "palate.json").read_text(encoding="utf-8"))
    assert len(palate) == 162 and all(v["status"] == "approved" for v in palate.values())
    assert palate["kagura-hae"]["scopeNote"] == "Describes this summer sake across releases; this bottle was made in June 2025."
    for did, e in palate.items():
        doc = json.loads((SHIP / "docs" / "data" / "drinks" / f"{did}.json").read_text(encoding="utf-8"))
        assert doc["palate"]["rows"] and doc["palate"]["source"].startswith("From ")
        shown = [e[k] for k in ("aroma", "palate", "finish", "serve", "pair") if e.get(k)]
        assert [r["text"] for r in doc["palate"]["rows"]] == shown, did
        raw = json.dumps(doc, ensure_ascii=False)
        assert "basis" not in raw and "http" not in json.dumps(doc["palate"]), did
        assert not [b["url"] for b in e["basis"] if b.get("url") and b["url"] in raw], did          # no source link reaches the page data
    idx = json.loads((SHIP / "docs" / "data" / "drinks.json").read_text(encoding="utf-8"))
    assert sum(1 for d in idx if d.get("palate")) == 162
