"""Plan 20 section 1: the flavour profiles, the estimate rules, and the checks E13, W35 and I05."""
import json
import sys
from pathlib import Path

SHIP = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SHIP / "build" / "tools"))

from liquid import flavours as F          # noqa: E402
from liquid.common import Issues           # noqa: E402
import estimate_flavours as tool           # noqa: E402


def drink(**kw):
    d = {"id": "x", "name": "X", "category": "sake", "core_category": "Sake", "sub": "junmai", "styles": [], "abv": 15.0, "detail": {}}
    d.update(kw)
    return d


def sake(smv=None, acidity=None, rpr=None, rice=None):
    return {"Sake Detail": {"SMV": smv, "Acidity": acidity, "Milling % (RPR)": rpr, "Rice": rice}}


def test_smv_bands_and_the_sweet_adjustments():
    s = lambda smv, **kw: F.estimate(drink(detail=sake(smv=smv), **kw))[0]["sweet"]
    assert [s(v) for v in (-8, -3, 0, 4, 9)] == [1, 2, 3, 4, 5]
    assert F.estimate(drink(detail={}, category="umeshu", core_category="Umeshu", sub="all"))[0]["sweet"] == 1
    assert F.estimate(drink(detail={}, styles=["Kijoshu"]))[0]["sweet"] == 1            # 3 - 2
    assert F.estimate(drink(detail={}, core_category="Makgeolli", category="fermented", sub="makgeolli"))[0]["sweet"] <= 2


def test_fizz_and_funk_and_acidity_rules():
    assert F.estimate(drink(styles=["Sparkling"]))[0]["fizz"] == 5
    assert F.estimate(drink(styles=["Nama"]))[0]["fizz"] == 2
    assert F.estimate(drink())[0]["fizz"] == 1
    beer = F.estimate(drink(category="fermented", core_category="Beer", sub="lager"))[0]
    assert beer["fizz"] == 4
    assert F.estimate(drink(styles=["Muroka", "Kimoto"]))[0]["funk"] == 3          # the +1 counts once
    assert F.estimate(drink(styles=["Nigori", "Muroka"]))[0]["funk"] == 4
    assert F.estimate(drink(detail=sake(acidity=1.0)))[0]["zing"] == 2
    assert F.estimate(drink(detail=sake(acidity=1.9)))[0]["zing"] == 4


def test_every_estimate_is_a_whole_number_from_1_to_5():
    for d in tool.load_drinks():
        scores, _ = F.estimate(d)
        assert set(scores) == set(F.SCALES)
        assert all(isinstance(v, int) and 1 <= v <= 5 for v in scores.values()), d["id"]


def test_the_estimate_tool_never_overwrites_researched_or_owner_entries():
    ds = [drink(id="a"), drink(id="b"), drink(id="c"), drink(id="d")]
    keep = {"sweet": 5, "body": 5, "zing": 5, "aroma": 5, "fizz": 5, "funk": 5}
    existing = {"a": {**keep, "source": "researched", "basis": "r"}, "b": {**keep, "source": "owner", "basis": "o"},
                "c": {**keep, "source": "estimate", "basis": "old"}}
    out = tool.merged(ds, existing)
    assert out["a"]["source"] == "researched" and out["a"]["sweet"] == 5
    assert out["b"]["source"] == "owner" and out["b"]["body"] == 5
    assert out["c"]["source"] == "estimate" and out["c"]["basis"] != "old"        # an estimate is recomputed
    assert out["d"]["source"] == "estimate"                                        # a drink with none gets one


def test_e13_for_a_bad_score_a_missing_scale_or_a_bad_source():
    base = {s: 3 for s in F.SCALES}
    ds = [drink(id="ok"), drink(id="high"), drink(id="gap"), drink(id="src")]
    flav = {"ok": {**base, "source": "owner"}, "high": {**base, "zing": 6, "source": "owner"},
            "gap": {k: v for k, v in base.items() if k != "funk"} | {"source": "owner"}, "src": {**base, "source": "guess"}}
    issues = Issues()
    F.apply_flavours(ds, flav, issues)
    assert sorted(i["drink"] for i in issues.errors if i["code"] == "E13") == ["X", "X", "X"]
    assert ds[0]["profile"] == base and ds[1]["profile"] is None


def test_w35_for_a_drink_without_a_profile_and_i05_counts_estimates():
    base = {s: 2 for s in F.SCALES}
    ds = [drink(id="a"), drink(id="b"), drink(id="c")]
    issues = Issues()
    counts = F.apply_flavours(ds, {"a": {**base, "source": "estimate"}, "b": {**base, "source": "researched"}}, issues)
    assert counts == {"estimate": 1, "researched": 1, "owner": 0, "none": 1}
    assert [i["code"] for i in issues.items if i["code"] in ("W35", "I05")] == ["W35", "I05"]
    assert ds[0]["profile_estimated"] is True and ds[1]["profile_estimated"] is False and ds[2]["profile"] is None


def test_a_missing_file_gives_one_warning_not_one_per_drink():
    issues = Issues()
    assert F.load_flavours(SHIP / "build" / "no-such-dir", issues) is None
    F.apply_flavours([drink(id="a"), drink(id="b")], None, issues)
    assert [i["code"] for i in issues.items] == ["W20"]


def test_the_real_file_covers_every_drink_and_the_site_publishes_only_the_numbers():
    flav = json.loads((SHIP / "content" / "flavours.json").read_text(encoding="utf-8"))
    published = json.loads((SHIP / "docs" / "data" / "drinks.json").read_text(encoding="utf-8"))
    for d in published:
        e = flav[d["id"]]
        assert d["profile"] == {s: e[s] for s in F.SCALES}
        assert d["profileEstimated"] == (e["source"] == "estimate")
    text = (SHIP / "docs" / "data" / "drinks.json").read_text(encoding="utf-8")
    assert '"basis"' not in text and "rule-based" not in text


def test_batch_1_is_in_as_researched_and_its_basis_is_not_published():
    flav = json.loads((SHIP / "content" / "flavours.json").read_text(encoding="utf-8"))
    researched = {k: v for k, v in flav.items() if isinstance(v, dict) and v.get("source") == "researched"}
    assert len(researched) == 275  # 206 after Plan 24 section 1, plus the four trial drinks that return to researched with their approved scores; plus Tenmei Arabashiri (11); Favourites and repeats (2026-12-25): nine estimates became researched and Niida Taruzake went the other way, 211 + 8; weak sources batch 1: 24 estimates became researched (219 + 24); weak sources batches 2 and 3: 19 + 11 estimates became researched (243 + 30); weak sources batch 4: 16 more (273 + 16); weak sources batch 5: five went back to estimate and none became researched (289 - 5); weak sources batch 6: four went back to estimate and none became researched (284 - 4); plus Kagura Leap Super Frozen Ruri, a new researched drink (280 + 1); weak sources batch 7: Kenkonichi Ryu Ryu Shinka, Kirinzan Nagareboshi, Sara and Setoichi Kakupi went back to estimate (281 - 4); weak sources batch 8: Wataribune Terroir Ohta-Valley and Yamamoto Wain went back to estimate (277 - 2)
    assert all(isinstance(v["basis"], str) and v["basis"].strip() for v in researched.values())          # every researched entry says where it came from
    published = {d["id"]: d for d in json.loads((SHIP / "docs" / "data" / "drinks.json").read_text(encoding="utf-8"))}
    for k, v in researched.items():
        assert published[k]["profile"] == {s: v[s] for s in F.SCALES} and published[k]["profileEstimated"] is False
    for p in (SHIP / "docs" / "data").rglob("*.json"):
        text = p.read_text(encoding="utf-8")
        assert "owner notes (private)" not in text and "no published description" not in text, p.name
