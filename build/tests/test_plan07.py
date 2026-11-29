"""Plan 07 (kept by Plan 18): bottle shells cut from the sheet and the counter picks."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from liquid import counter as counter_mod
from liquid import scene as scene_mod
from liquid import shells as shells_mod
from liquid.common import Issues

SHIP = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------ shells

def _sheet(path: Path):
    """A black sheet with a solid green bottle shape and a clear glass outline."""
    im = Image.new("RGB", (400, 300), (0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([60, 40, 120, 250], fill=(30, 120, 40))              # opaque bottle
    d.rectangle([230, 60, 330, 250], outline=(235, 235, 235), width=2)  # glass: only its outline is lit
    im.save(path)


def _cfg():
    return {"version": 2, "sources": {"sheet-test": {"file": "sheet-test.png", "size": [400, 300]}}, "shells": {
        "sake-green": {"source": "sheet-test", "mode": "opaque", "scale": 1.0, "crop": [50, 30, 130, 260], "labelSheet": [66, 120, 114, 200], "labelBlend": "multiply"},
        "spirit-clear": {"source": "sheet-test", "mode": "glass", "scale": 0.95, "crop": [220, 50, 340, 260], "labelSheet": [250, 130, 310, 200], "labelBlend": "multiply"},
    }}


def test_shells_are_cut_clean_translucent_and_the_sheet_is_never_published(tmp_path):
    src, docs, cache = tmp_path / "scene", tmp_path / "docs", tmp_path / "c.json"
    (src / "shells").mkdir(parents=True)
    _sheet(src / "shells" / "sheet-test.png")
    info, _, stats = scene_mod.convert(src, docs, cache, shells_cfg=_cfg())
    assert set(info["shells"]) == {"sake-green", "spirit-clear"} and stats["encoded"] == 4
    out = docs / "img" / "scene"
    with Image.open(out / "shell-sake-green@2x.webp") as im:
        assert im.mode == "RGBA" and im.size == (80, 230) and not im.getexif()
        a = np.asarray(im)[..., 3]
    assert a[2, 2] == 0 and a[-3, 3] == 0                              # corners are transparent: the black is gone
    assert a[115, 40] == 255                                           # the body is solid
    with Image.open(out / "shell-sake-green@1x.webp") as im:
        assert im.size == (40, 115)
    # clear glass keeps partial transparency: the empty middle is almost see-through, the lit rim is not,
    # and the blank label is forced fully opaque (Plan 15 section 3.1)
    with Image.open(out / "shell-spirit-clear@2x.webp") as im:
        g = np.asarray(im)[..., 3]
    assert g[10, 60] > 180 and g[30, 60] < 40 and g[100, 60] == 255 and g[120, 40] == 255
    # the label rectangle comes out as fractions of the shell, the scale is the hand-set one, and the originals stay out of docs
    sake = info["shells"]["sake-green"]
    assert sake["labelRect"] == [0.2, 0.3913, 0.6, 0.3478] and sake["labelBlend"] == "multiply" and sake["scale"] == 1.0
    assert info["shells"]["spirit-clear"]["scale"] == 0.95
    assert not list(docs.rglob("sheet-test*")) and "source" not in sake
    _, _, again = scene_mod.convert(src, docs, cache, shells_cfg=_cfg())
    assert again["encoded"] == 0 and again["skipped"] == 4


def test_w29_flags_a_sheet_that_changed_size_and_a_crop_outside_it(tmp_path):
    from liquid.common import Issues
    (tmp_path / "shells").mkdir()
    _sheet(tmp_path / "shells" / "sheet-test.png")
    cfg = _cfg()
    issues = Issues()
    scene_mod.check_shell_sources(cfg, tmp_path, issues)
    assert not issues.counts("warning")
    cfg["sources"]["sheet-test"]["size"] = [800, 600]
    cfg["shells"]["sake-green"]["crop"] = [50, 30, 130, 400]
    issues = Issues()
    scene_mod.check_shell_sources(cfg, tmp_path, issues)
    assert issues.counts("warning") == {"W29": 2}


def test_shells_polygon_is_trusted_over_the_picture(tmp_path):
    cfg = _cfg()["shells"]["sake-green"]
    cfg["maskPolygon"] = [[10, 10], [70, 10], [70, 100], [10, 100]]
    _sheet(tmp_path / "s.png")
    with Image.open(tmp_path / "s.png") as im:
        out = np.asarray(shells_mod.cut_cell(im.convert("RGB"), cfg))
    assert out[50, 40, 3] > 200 and out[150, 40, 3] == 0              # the hand-made polygon wins: the lower body is cut


# ------------------------------------------------------------------ counter picks

def _drink(i, name, cat="sake", styles=(), story="", abv=15.0, fav=False, visits=None, typ=None):
    return {"id": f"d{i}", "name": name, "category": cat, "sub": "x", "styles": list(styles), "story": story, "abv": abv,
            "favourite": fav, "visits": visits or [{"date": None, "_row": i}],
            "detail": {"Other Detail": {"Type": typ}} if typ else {}}


CFG = {"keywords": {"spring": ["haru"], "summer": ["yuzu", "Lager"], "autumn": ["aki", "kimoto"], "winter": ["Stout/Porter"]},
       "summerAbvMax": 13, "recentWindow": 3, "maxPerCategory": 2, "pins": {}, "exclude": []}


def test_new_arrivals_rank_by_latest_occasion_with_ties_to_the_later_row():
    ds = [_drink(1, "A", visits=[{"date": "2026-10-01", "_row": 2}]),
          _drink(2, "B", visits=[{"date": "2026-10-01", "_row": 9}]),            # same day, later row: ahead of A
          _drink(3, "C", visits=[{"date": "2026-01-01", "_row": 3}, {"date": "2026-10-20", "_row": 30}]),   # a repeat visit
          _drink(4, "D"), _drink(5, "E"), _drink(6, "F")]
    got = [d["id"] for d in counter_mod.rank_recent(ds)]
    assert got[:3] == ["d3", "d2", "d1"] and len(set(got)) == len(got)
    c, _ = counter_mod.build_counter(ds, {}, CFG, Issues())
    assert [x["id"] for x in c["newArrivals"]] == got and len(got) <= counter_mod.LIMIT      # the first 5 are the counter's, the rest feed the view


def test_season_picks_match_whole_words_cap_categories_and_honour_pins_and_exclude():
    ds = [_drink(1, "Akita Honjozo"),                                         # 'aki' must not match inside 'Akita'
          _drink(2, "Aki Kimoto", fav=True), _drink(3, "Kimoto Two"), _drink(4, "Kimoto Three"),
          _drink(5, "Kimoto Beer", cat="beer"), _drink(6, "Plain", abv=16), _drink(7, "Light", cat="wine", abv=11),
          _drink(8, "Stout", cat="beer", typ="Stout"), _drink(9, "Pale", styles=["Haru nigori"])]
    issues = Issues()
    picks = counter_mod.season_picks(ds, {}, CFG, issues)
    autumn = [p[0]["id"] for p in picks["autumn"]]
    assert "d1" not in autumn[:4] and autumn[0] == "d2"                       # the favourite match leads
    assert sum(1 for p in picks["autumn"][:5] if p[0]["category"] == "sake") <= 3    # the counter's own 5 keep the category cap
    assert [p[0]["id"] for p in picks["autumn"][:4]].count("d3") <= 1
    assert "ABV 11%" in next(p for p in picks["summer"] if p[0]["id"] == "d7")[2]     # low ABV counts as a summer match
    assert "d8" in [p[0]["id"] for p in picks["winter"]]                       # 'Stout/Porter' is two keywords
    assert all(5 <= len(picks[s]) <= counter_mod.LIMIT for s in counter_mod.SEASONS)         # 5 for the counter, the rest for the view
    cfg = {**CFG, "pins": {"autumn": ["d6", "nope"]}, "exclude": ["d2"]}
    issues = Issues()
    picks = counter_mod.season_picks(ds, {}, cfg, issues)
    ids = [p[0]["id"] for p in picks["autumn"]]
    assert ids[0] == "d6" and "d2" not in ids and any(i["code"] == "W23" for i in issues.items)


def test_plan_14_category_counters_fill_to_five_and_flag_other_categories():
    """A category with enough drinks shows only its own; one with too few is topped up from the whole-bar lists, in order,
    skipping drinks already shown, with `more` set only when a bottle comes from another category."""
    ds = [_drink(i, f"Sake {i}", visits=[{"date": f"2026-10-{i:02d}", "_row": i}]) for i in range(1, 9)]
    ds += [_drink(20, "Beer A", cat="beer", visits=[{"date": "2026-10-25", "_row": 20}]),
           _drink(21, "Beer B", cat="beer", visits=[{"date": "2026-10-26", "_row": 21}]),
           _drink(22, "Beer C", cat="beer", visits=[{"date": "2026-10-27", "_row": 22}])]
    whole, _ = counter_mod.build_counter(ds, {}, CFG, Issues())
    cc = counter_mod.category_counters(ds, {}, CFG, whole, ["sake", "beer"])
    sake, beer = cc["sake"], cc["beer"]
    assert len(sake["new"]) == 5 and sake["newMore"] is False and all(i["category"] == "sake" for i in sake["new"])
    assert [i["id"] for i in sake["new"]] == ["d8", "d7", "d6", "d5", "d4"]                       # newest first
    assert len(beer["new"]) == 5 and beer["newMore"] is True
    assert [i["id"] for i in beer["new"][:3]] == ["d22", "d21", "d20"]                              # its own first
    assert [i["id"] for i in beer["new"][3:]] == [i["id"] for i in whole["newArrivals"] if i["category"] != "beer"][:2]
    for s in counter_mod.SEASONS:
        for cat in (sake, beer):
            ids = [i["id"] for i in cat["season"][s]]
            assert len(ids) == 5 and len(set(ids)) == 5
        assert beer["seasonMore"][s] is True or all(i["category"] == "beer" for i in beer["season"][s])
    assert {i["category"] for i in beer["new"][3:]} == {"sake"}                                     # topped-up bottles keep their own category


def test_plan_14_built_shelf_json_has_five_and_five_for_every_category():
    """The shipped shelf.json: Sake needs no top-up, Umeshu (3 drinks) does."""
    shelf = json.loads((SHIP / "docs" / "data" / "shelf.json").read_text(encoding="utf-8"))
    by = {c["key"]: c for c in shelf["categories"]}
    for c in by.values():
        cc = c["counter"]
        assert len(cc["new"]) == 5 and all(len(cc["season"][s]) == 5 for s in counter_mod.SEASONS), c["key"]
    assert by["sake"]["counter"]["newMore"] is False and all(i["category"] == "sake" for i in by["sake"]["counter"]["new"])
    assert by["umeshu"]["counter"]["newMore"] is True
    assert sum(1 for i in by["umeshu"]["counter"]["new"] if i["category"] == "umeshu") == by["umeshu"]["drinkCount"]


def test_seasonal_config_is_validated():
    ok = Issues()
    cfg = json.loads((SHIP / "content" / "seasonal.json").read_text(encoding="utf-8"))
    assert counter_mod.validate_seasonal(cfg, ok) and not ok.errors
    bad = Issues()
    assert not counter_mod.validate_seasonal({"keywords": {"spring": []}, "maxPerCategory": 0}, bad)
    assert all(e["code"] == "E04" for e in bad.errors) and len(bad.errors) == 2
