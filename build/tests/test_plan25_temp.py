"""Plan 25: the serving temperature zone blocks. `temp` in content/palate.json -> `palate.temp` on the drink page, with E19."""
import json
import re
from pathlib import Path

from fixture import make_project
from liquid import palate as P
from liquid.common import Issues
from liquid.pipeline import run

SHIP = Path(__file__).resolve().parents[2]
BASIS = [{"url": "https://example.test/x", "fields": ["serve"], "scope": "exact", "read": "2026-12-25"}]


def entry(**kw):
    e = {"serve": "Well chilled, about 5°C.", "temp": {"best": ["cold"], "ok": ["cool"], "text": "Well chilled, 5°C", "tip": None},
         "scope": "exact", "scopeNote": None, "from": ["brewery"], "status": "approved", "basis": BASIS}
    e.update(kw)
    return e


def e19(palate):
    ds = [{"id": k, "name": k.upper()} for k in palate]
    issues = Issues()
    P.check_temp(ds, palate, ["wet stone and plum"], issues)
    return sorted({i["drink"] for i in issues.errors if i["code"] == "E19"})


def test_e19_for_each_bad_temp():
    t = lambda **kw: entry(temp={**entry()["temp"], **kw})   # noqa: E731
    assert e19({
        "a": t(best=["lukewarm"]),
        "b": t(best=["cold"], ok=["cold"]),
        "c": t(best=[]),
        "d": t(text=""),
        "e": t(text="x" * 46),
        "f": t(tip="y" * 121),
        "g": t(text="About S$45"),
        "h": t(tip="See https://x.test"),
        "i": t(tip="Wet stone and plum."),
        "j": entry(serve=None),
        "k": t(),                                             # fine
        "l": entry(status="draft", temp={"best": []}),        # a draft is not checked
    }) == ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"]


def test_e19_fails_the_build_and_a_good_temp_is_published(tmp_path):
    ship = make_project(tmp_path)
    (ship / "content" / "palate.json").write_text(json.dumps({"sake-a": entry(temp={"best": [], "ok": [], "text": "x", "tip": None})}), encoding="utf-8")
    res = run(ship)
    assert res.exit_code != 0 and "E19" in [i["code"] for i in res.issues.errors]
    ship2 = make_project(tmp_path / "ok")
    (ship2 / "content" / "palate.json").write_text(json.dumps({"sake-a": entry(), "sake-b": entry(temp=None)}), encoding="utf-8")
    res = run(ship2)
    assert res.exit_code == 0, res.issues.errors
    a = json.loads((ship2 / "docs" / "data" / "drinks" / "sake-a.json").read_text(encoding="utf-8"))["palate"]
    assert a["temp"] == {"best": ["cold"], "ok": ["cool"], "text": "Well chilled, 5°C", "tip": None}
    assert [r["label"] for r in a["rows"]] == ["Serve"]                         # the text row is still there for search
    b = json.loads((ship2 / "docs" / "data" / "drinks" / "sake-b.json").read_text(encoding="utf-8"))["palate"]
    assert "temp" not in b


def section3():
    text = (SHIP / "plans" / "25-serving-temperature-bar.md").read_text(encoding="utf-8")
    sec = text.split("## 3. Values for the current entries")[1].split("**Text row only")[0]
    rows = {}
    for line in sec.splitlines():
        if line.startswith("| ") and not line.startswith("| ID") and not line.startswith("|---"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            rows[c[0]] = {"best": [z.strip() for z in c[1].split(",") if z.strip()], "ok": [z.strip() for z in c[2].split(",") if z.strip()],
                          "text": c[3], "tip": c[4] or None}
    return rows


def drink(did):
    return json.loads((SHIP / "docs" / "data" / "drinks" / f"{did}.json").read_text(encoding="utf-8"))


def test_every_row_of_section_3_matches_the_built_data():
    rows = section3()
    assert len(rows) == 23
    for did, want in rows.items():
        assert drink(did)["palate"]["temp"] == want, did


def test_degrees_in_the_heading_also_appear_in_serve_and_drinks_without_temp_keep_the_text_row():
    palate = json.loads((SHIP / "content" / "palate.json").read_text(encoding="utf-8"))
    with_temp = {k: e for k, e in palate.items() if "temp" in e}
    assert len(with_temp) == 104
    for did, e in with_temp.items():
        for deg in re.findall(r"\d+(?:\.\d+)?\s?°C?", e["temp"]["text"]):
            assert deg.replace(" ", "") in e["serve"].replace(" ", ""), (did, deg)
        assert drink(did)["palate"]["temp"]["best"], did
    for did in ("odayaka-sparkling", "taiheikai-sparkling"):
        p = drink(did)["palate"]
        assert "temp" not in p and "Serve" in [r["label"] for r in p["rows"]], did
    idx = json.loads((SHIP / "docs" / "data" / "drinks.json").read_text(encoding="utf-8"))
    assert all(isinstance(d.get("palate", ""), str) for d in idx)             # the index holds only the text, never the zones
