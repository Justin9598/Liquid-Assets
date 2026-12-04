"""Plan 21 step 1: content/stories.json -> `story` on the drink page, in the search index, with E15, W36 and I06."""
import json
from pathlib import Path

from fixture import make_project
from liquid import stories as S
from liquid.common import Issues
from liquid.pipeline import run

SHIP = Path(__file__).resolve().parents[2]
GOOD = "A junmai from a small brewery, milled to 60 percent. Sellers describe it as dry and clean, a good partner for grilled fish."


def build(tmp_path, stories):
    ship = make_project(tmp_path)
    (ship / "content" / "stories.json").write_text(json.dumps(stories), encoding="utf-8")
    res = run(ship)
    return ship, res


def codes(res):
    return [i["code"] for i in res.issues.items]


def drink_json(ship, did):
    return json.loads((ship / "docs" / "data" / "drinks" / f"{did}.json").read_text(encoding="utf-8"))


def test_only_approved_entries_are_published_and_basis_never_reaches_docs(tmp_path):
    ship, res = build(tmp_path, {"sake-a": {"text": GOOD, "status": "approved", "basis": "https://example.test/secret-basis ; ledger specs"},
                                 "sake-b": {"text": GOOD.replace("junmai", "ginjo"), "status": "draft", "basis": "owner notes (private) zzdraftzz"}})
    assert res.exit_code == 0, res.issues.errors
    assert drink_json(ship, "sake-a")["story"] == GOOD
    assert drink_json(ship, "sake-b")["story"] is None
    idx = {d["id"]: d for d in json.loads((ship / "docs" / "data" / "drinks.json").read_text(encoding="utf-8"))}
    assert idx["sake-a"]["story"] == GOOD and "story" not in idx["sake-b"]
    everything = "".join(p.read_text(encoding="utf-8", errors="ignore") for p in (ship / "docs").rglob("*") if p.is_file() and p.suffix in (".json", ".js", ".html"))
    assert "basis" not in (ship / "docs" / "data" / "drinks" / "sake-a.json").read_text(encoding="utf-8")


def test_an_empty_file_gives_no_stories_and_one_i06(tmp_path):
    ship, res = build(tmp_path, {"_readme": "x"})
    assert res.exit_code == 0
    assert drink_json(ship, "sake-b")["story"] is None          # (the fixture's sake-a still carries a legacy Public Notes line)
    assert codes(res).count("I06") == 1 and "E15" not in codes(res)


def test_e15_for_a_price_a_url_or_a_tasting_phrase():
    ds = [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}, {"id": "c", "name": "C"}, {"id": "d", "name": "D"}]
    issues = Issues()
    S.check_stories(ds, {"a": GOOD + " It cost S$45 at the shop.", "b": GOOD + " See https://x.test", "c": GOOD + " Notes of wet stone and plum.", "d": GOOD + " Aged 20 years."},
                    ["wet stone and plum"], issues)
    assert sorted(i["drink"] for i in issues.errors if i["code"] == "E15") == ["A", "B", "C"]


def test_e15_fails_the_build(tmp_path):
    _, res = build(tmp_path, {"sake-a": {"text": GOOD + " Paid 3000円.", "status": "approved", "basis": "x"}})
    assert res.exit_code != 0 and "E15" in [i["code"] for i in res.issues.errors]


def test_w36_for_hype_words_and_for_length():
    ds = [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}, {"id": "c", "name": "C"}, {"id": "d", "name": "D"}]
    issues = Issues()
    S.check_stories(ds, {"a": GOOD + " A true delight.", "b": "Too short.", "c": GOOD * 5, "d": GOOD}, [], issues)
    w = [i for i in issues.items if i["code"] == "W36"]
    assert sorted(i["drink"] for i in w) == ["A", "B", "C"]


def test_a_malformed_entry_is_e04_and_an_unknown_id_is_w16():
    ds = [{"id": "a", "name": "A", "story": None}]
    issues = Issues()
    S.apply_stories(ds, {"a": {"text": GOOD, "status": "maybe"}, "zzz": {"text": GOOD, "status": "approved"}}, issues)
    assert [i["code"] for i in issues.errors] == ["E04"] and any(i["code"] == "W16" for i in issues.items)
    assert ds[0]["story"] is None


def test_the_real_file_is_empty_so_far_and_publishes_no_story():
    data = json.loads((SHIP / "content" / "stories.json").read_text(encoding="utf-8"))
    approved = {k for k, v in data.items() if not k.startswith("_") and v.get("status") == "approved"}
    text = (SHIP / "docs" / "data" / "drinks.json").read_text(encoding="utf-8")
    assert text.count('"story"') == len(approved)
    assert '"basis"' not in text
