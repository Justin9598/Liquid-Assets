"""Plan 19 section 3: the News data (content/news.json), its checks E12 and W34, and the page's wiring and browser behaviour."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

SHIP = Path(__file__).resolve().parents[2]
DOCS = SHIP / "docs"
JS = DOCS / "assets" / "js"
sys.path.insert(0, str(SHIP / "build" / "tools"))

from fixture import make_project                      # noqa: E402
from liquid import news as news_mod                   # noqa: E402
from liquid.common import Issues                      # noqa: E402
from liquid.pipeline import run                       # noqa: E402

TODAY = dt.date(2026, 11, 30)


def item(**kw):
    d = {"id": "x", "type": "festival", "title": "A fair", "start": "2026-12-01", "end": "2026-12-02", "city": "Tokyo", "country": "Japan",
         "summary": "S.", "url": "https://example.com/x", "source": "Organiser"}
    d.update(kw)
    return d


def load(tmp_path, doc, today=TODAY):
    (tmp_path / "news.json").write_text(json.dumps(doc), encoding="utf-8")
    issues = Issues()
    return news_mod.load_news(tmp_path, issues, today), issues


def test_the_real_news_file_holds_the_approved_list_and_raises_nothing(tmp_path):
    import re
    doc = json.loads((SHIP / "content" / "news.json").read_text(encoding="utf-8"))
    assert doc["checked"] == "2026-11-30"
    assert [i["id"] for i in doc["singapore"]] == ["sake-inn-warehouse-sale-2026"] and len(doc["asia"]) == 5
    assert not any("orchid" in i["title"].lower() for i in doc["singapore"] + doc["asia"])          # Orchid's open bar was removed
    prowine = next(i for i in doc["asia"] if "ProWine" in i["title"])
    assert prowine["tags"] == ["Trade only"] and prowine["type"] == "trade fair"
    assert len(doc["horizon"]["singapore"]) == 11 and len(doc["horizon"]["asia"]) == 18
    assert not any(i["country"] == "Malaysia" for i in doc["singapore"])                            # Malaysia belongs inside Asia
    issues = Issues()
    out = news_mod.load_news(SHIP / "content", issues, dt.date(2026, 11, 30))
    assert not issues.items and len(out["asia"]) == 5
    assert json.loads((DOCS / "data" / "news.json").read_text(encoding="utf-8")) == out
    text = json.dumps(doc, ensure_ascii=False)
    assert "%" not in text and not re.search(r"S[$]\s*\d", text)                                       # no prices or deals (Plan 19 D5)
    assert all(u.startswith("https://") for u in re.findall(r'"url": "([^"]+)"', text))
    _, issues = load(tmp_path, doc, dt.date(2027, 1, 15))
    assert issues.counts("warning") == {"W34": 1}                                                    # 46 days on, the refresh reminder shows


def test_a_good_document_is_normalised(tmp_path):
    out, issues = load(tmp_path, {"checked": "2026-11-20", "singapore": [item(id="a", region="singapore", tags=["Ticketed"]), item(id="n", type="news", start=None, end=None, published="2026-11-01")],
                                  "asia": [item(id="b", end=None)], "horizon": {"asia": [{"name": "Fair", "month": "March", "url": "https://example.com/h"}]}})
    assert not issues.items
    assert out["singapore"][0]["tags"] == ["Ticketed"] and out["asia"][0]["end"] == "2026-12-01"             # end defaults to start
    n = out["singapore"][1]
    assert n["published"] == "2026-11-01" and n["start"] is None
    assert out["horizon"]["asia"] == [{"name": "Fair", "month": "March", "url": "https://example.com/h"}]


@pytest.mark.parametrize("change", [{"url": None}, {"url": "http://example.com"}, {"source": None}, {"start": None}, {"start": "2026-13-01"}, {"end": "2026-11-01"}])
def test_an_item_without_a_link_a_source_or_sound_dates_is_e12(tmp_path, change):
    _, issues = load(tmp_path, {"checked": None, "singapore": [item(**change)], "asia": []})
    assert [i["code"] for i in issues.errors] == ["E12"], issues.errors


def test_a_news_item_needs_a_published_date_and_bad_shapes_are_e04(tmp_path):
    _, issues = load(tmp_path, {"singapore": [item(type="news", start=None, end=None)], "asia": []})
    assert [i["code"] for i in issues.errors] == ["E12"]
    _, issues = load(tmp_path, {"singapore": [item(id="a", type="party"), item(id="b", region="asia"), item(id="c", tags=["Free"])], "asia": [item(id="d"), item(id="d")]})
    assert {i["code"] for i in issues.errors} == {"E04"} and len(issues.errors) == 4                      # type, region, tag, duplicate id


def test_w34_is_raised_only_when_checked_is_more_than_45_days_old(tmp_path):
    for checked, expect in (("2026-10-16", False), ("2026-10-15", True), (None, False)):
        _, issues = load(tmp_path, {"checked": checked, "singapore": [], "asia": []})
        assert bool(issues.counts("warning").get("W34")) is expect, checked
    _, issues = load(tmp_path, {"checked": "2026-10-15", "singapore": [], "asia": []})
    assert not issues.errors


def test_the_pipeline_publishes_news_and_warns_when_it_is_stale(tmp_path):
    ship = make_project(tmp_path)
    (ship / "content" / "news.json").write_text(json.dumps({"checked": "2026-01-01", "singapore": [item(region="singapore")], "asia": []}), encoding="utf-8")
    res = run(ship, today=TODAY)
    assert res.exit_code == 0 and res.issues.counts("warning").get("W34") == 1
    assert json.loads((ship / "docs" / "data" / "news.json").read_text(encoding="utf-8"))["singapore"][0]["id"] == "x"
    (ship / "content" / "news.json").write_text(json.dumps({"singapore": [item(url=None)]}), encoding="utf-8")
    assert run(ship, today=TODAY).exit_code == 1                                                   # E12 stops the build


def test_the_missing_news_file_warns_and_publishes_an_empty_list(tmp_path):
    res = run(make_project(tmp_path))
    assert res.exit_code == 0 and any(w["code"] == "W20" and "news.json" in w["message"] for w in res.issues.warnings)


def test_the_fixture_is_never_published():
    assert "example.com" not in (DOCS / "data" / "news.json").read_text(encoding="utf-8")
    assert "example.com" not in (DOCS / "data" / "places.json").read_text(encoding="utf-8")


def test_the_news_page_and_header_are_wired():
    main = (JS / "main.js").read_text(encoding="utf-8")
    assert "a === 'events'" in main and "events: () => import('./news.js')" in main
    import re
    shell = (JS / "shell.js").read_text(encoding="utf-8")
    labels = re.findall(r"label: '([^']+)'", shell.split("export const NAV", 1)[1].split("];", 1)[0])
    assert labels == ["Events", "Shelves", "New arrivals", "Makers", "Shops", "About"]
    src = (JS / "news.js").read_text(encoding="utf-8")
    assert "setTitle('Events')" in src and "Sake and drinks events and news." in src
    from liquid.taxonomy import ROUTE_ALIASES
    assert {"from": "news", "to": "events"} in ROUTE_ALIASES                                          # old #/news links still work
    assert "No upcoming items yet." in src and "Dates come from the organisers and can change." in src and "On the horizon" in src


@pytest.mark.skipif(not (DOCS / "data" / "drinks.json").exists(), reason="no built site")
def test_the_news_page_and_the_header_in_a_browser():
    import smoke_brutal
    import smoke_news
    from cdp import Browser, browser_path
    if not browser_path():
        pytest.skip("no Edge or Chrome")
    srv, base = smoke_brutal.serve(DOCS, smoke_brutal.draft_overrides(DOCS))          # the draft and empty state the checks expect
    fsrv, fbase = smoke_brutal.serve(DOCS, smoke_brutal.fixture_overrides(DOCS))
    try:
        with Browser() as b:
            problems = smoke_news.check_news(b, base, fbase, DOCS) + smoke_news.check_header(b, base)
    finally:
        srv.shutdown()
        fsrv.shutdown()
    assert problems == [], problems


@pytest.mark.skipif(not (DOCS / "data" / "drinks.json").exists(), reason="no built site")
def test_the_shops_pages_in_a_browser():
    import smoke_brutal
    import smoke_shops
    from cdp import Browser, browser_path
    if not browser_path():
        pytest.skip("no Edge or Chrome")
    srv, base = smoke_brutal.serve(DOCS, smoke_brutal.draft_overrides(DOCS))          # the draft and empty state the checks expect
    fsrv, fbase = smoke_brutal.serve(DOCS, smoke_brutal.fixture_overrides(DOCS))
    try:
        with Browser() as b:
            problems = smoke_shops.check_shops(b, base, fbase, DOCS)
    finally:
        srv.shutdown()
        fsrv.shutdown()
    assert problems == [], problems
