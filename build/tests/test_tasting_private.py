"""The owner's Tasting Notes stay private until `publishTastingNotes` is switched on (owner, 2026-12-04: "keep my notes private for now")."""
import json
import sys
from pathlib import Path

import pytest

from fixture import make_project
from liquid import checks
from liquid.common import Issues
from liquid.pipeline import run

SHIP = Path(__file__).resolve().parents[2]
LEDGER = SHIP.parent / "Drinks Ledger.xlsx"


def build(tmp_path, public):
    ship = make_project(tmp_path)
    (ship / "content" / "settings.json").write_text(json.dumps({"publishTastingNotes": public}), encoding="utf-8")
    res = run(ship)
    assert res.exit_code == 0, res.issues.errors
    return ship, res


def data_text(ship):
    return "".join(p.read_text(encoding="utf-8") for p in sorted((ship / "docs" / "data").rglob("*.json")))


def test_with_the_setting_off_no_tasting_content_reaches_docs_data(tmp_path):
    ship, _ = build(tmp_path, False)
    text = data_text(ship)
    assert '"tasting"' not in text and "hasTasting" not in text and "pear" not in text and "melon" not in text
    b = json.loads((ship / "docs" / "data" / "drinks" / "sake-b.json").read_text(encoding="utf-8"))
    assert "tasting" not in b
    assert json.loads((ship / "docs" / "data" / "build.json").read_text(encoding="utf-8"))["tastingNotes"] is False
    assert "WSET-style tasting" not in (ship / "docs" / "data" / "glossary.json").read_text(encoding="utf-8")


def test_with_the_setting_on_the_tasting_card_comes_back(tmp_path):
    ship, _ = build(tmp_path, True)
    b = json.loads((ship / "docs" / "data" / "drinks" / "sake-b.json").read_text(encoding="utf-8"))
    assert b["tasting"]["palate"]["sweetness"] == "off-dry"
    idx = {d["id"]: d for d in json.loads((ship / "docs" / "data" / "drinks.json").read_text(encoding="utf-8"))}
    assert idx["sake-b"]["hasTasting"] is True
    assert json.loads((ship / "docs" / "data" / "build.json").read_text(encoding="utf-8"))["tastingNotes"] is True


def test_the_default_is_private(tmp_path):
    ship = make_project(tmp_path)
    (ship / "content" / "settings.json").unlink()
    assert run(ship).exit_code == 0
    assert '"tasting"' not in data_text(ship)


def test_a_bad_setting_is_an_error(tmp_path):
    ship = make_project(tmp_path)
    (ship / "content" / "settings.json").write_text('{"publishTastingNotes": "yes"}', encoding="utf-8")
    assert any(i["code"] == "E04" for i in run(ship).issues.errors)


def test_the_privacy_scan_fails_when_tasting_text_or_fields_appear_while_private():
    terms = ["strong mushroom taste", "funky"]
    issues = Issues()
    checks.check_tasting_private({"drinks/x.json": '{"id": "x", "tasting": {"nose": {}}}'}, terms, False, issues)
    assert any(i["code"] == "E02" and "'tasting'" in i["message"] for i in issues.errors)
    issues = Issues()
    checks.check_tasting_private({"drinks.json": '[{"id": "x", "hasTasting": true}]'}, terms, False, issues)
    assert issues.errors
    issues = Issues()
    checks.check_tasting_private({"drinks/x.json": '{"story": "It was Funky, they say."}'}, terms, False, issues)
    assert any("funky" in i["message"] for i in issues.errors)
    issues = Issues()
    checks.check_tasting_private({"drinks/x.json": '{"tasting": {}, "story": "Funky"}'}, terms, True, issues)      # the setting on: nothing to check
    assert not issues.errors
    issues = Issues()
    checks.check_tasting_private({"quiz.json": '{"banned": ["funky"]}', "drinks/x.json": '{"story": "A funkyard"}'}, terms, False, issues)
    assert not issues.errors                                          # a single word elsewhere, or inside another word, is not a leak


def test_the_docs_scan_reads_site_code_for_the_longer_phrases(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "a.js").write_text("const s = 'Strong  Mushroom taste';", encoding="utf-8")
    (tmp_path / "assets" / "b.js").write_text("const s = 'funky';", encoding="utf-8")
    issues = Issues()
    n = checks.scan_docs_for_tasting(tmp_path, ["strong mushroom taste", "funky"], False, issues)
    assert n == 2 and len(issues.errors) == 1 and "a.js" in issues.errors[0]["message"]


@pytest.mark.skipif(not LEDGER.exists(), reason="real ledger not available")
def test_none_of_the_owners_tasting_words_is_in_the_real_docs():
    terms = checks.load_tasting_terms(LEDGER)
    assert terms                                                     # the sheet has free-text words to look for
    issues = Issues()
    assert checks.scan_docs_for_tasting(SHIP / "docs", terms, False, issues) > 100
    assert not issues.errors, issues.errors[:3]
    settings = json.loads((SHIP / "content" / "settings.json").read_text(encoding="utf-8"))
    assert settings["publishTastingNotes"] is False
    assert json.loads((SHIP / "docs" / "data" / "build.json").read_text(encoding="utf-8"))["tastingNotes"] is False
    drinks = (SHIP / "docs" / "data" / "drinks.json").read_text(encoding="utf-8")
    assert "hasTasting" not in drinks
    for p in (SHIP / "docs" / "data" / "drinks").glob("*.json"):
        assert '"tasting"' not in p.read_text(encoding="utf-8"), p.name
