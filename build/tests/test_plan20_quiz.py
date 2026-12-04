"""Plan 20 sections 2 and 3: the quiz content and lint (E14), the scoring, the share code and the block-ray shape."""
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SHIP = Path(__file__).resolve().parents[2]
DOCS = SHIP / "docs"
JS = DOCS / "assets" / "js"
sys.path.insert(0, str(SHIP / "build" / "tools"))

from liquid import quiz as quiz_mod       # noqa: E402
from liquid.common import Issues           # noqa: E402

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="no node")


def node(script: str) -> str:
    head = (f"import fs from 'node:fs';\nconst J = (n) => import('file:///' + {json.dumps(JS.as_posix())} + '/' + n);\n"
            f"const QUIZ = JSON.parse(fs.readFileSync({json.dumps((DOCS / 'data' / 'quiz.json').as_posix())}, 'utf8'));\n"
            f"const DRINKS = JSON.parse(fs.readFileSync({json.dumps((DOCS / 'data' / 'drinks.json').as_posix())}, 'utf8'));\n"
            "let seed = 7; const rand = () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; };\n")
    r = subprocess.run([NODE, "--input-type=module", "-e", head + script], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


# ---- the content and E14 --------------------------------------------------------------------------------------------------------------

def test_the_real_quiz_has_12_questions_of_4_answers_and_10_archetypes_and_no_banned_word():
    issues = Issues()
    q = quiz_mod.load_quiz(SHIP / "content", issues, DOCS / "assets" / "icons")
    assert not issues.items
    assert len(q["questions"]) == 12 and all(len(x["answers"]) == 4 for x in q["questions"]) and len(q["archetypes"]) == 10
    banned = set(q["banned"])
    for x in q["questions"]:
        for text in [x["text"]] + [a["text"] for a in x["answers"]]:
            assert not set(quiz_mod.words(text)) & banned, text
    assert {"sake", "wine", "beer", "whisky", "alcohol", "drink", "sweet", "dry", "sour", "acid", "fizzy", "bubbly", "fruity", "flavour", "taste"} <= banned


def test_e14_for_a_banned_word_and_e04_for_a_bad_nudge(tmp_path):
    q = json.loads((SHIP / "content" / "quiz.json").read_text(encoding="utf-8"))
    q["questions"][0]["answers"][0]["text"] = "A very SWEET croissant"
    q["questions"][1]["answers"][0]["nudge"] = {"zing": 3}
    (tmp_path / "quiz.json").write_text(json.dumps(q), encoding="utf-8")
    issues = Issues()
    quiz_mod.load_quiz(tmp_path, issues)
    codes = [i["code"] for i in issues.errors]
    assert "E14" in codes and "E04" in codes
    assert "sweet" in next(i["message"] for i in issues.errors if i["code"] == "E14")


def test_a_word_inside_another_word_is_not_banned(tmp_path):
    q = json.loads((SHIP / "content" / "quiz.json").read_text(encoding="utf-8"))
    q["questions"][0]["answers"][0]["text"] = "A sweetheart's laundry"
    (tmp_path / "quiz.json").write_text(json.dumps(q), encoding="utf-8")
    issues = Issues()
    quiz_mod.load_quiz(tmp_path, issues)
    assert not any(i["code"] == "E14" for i in issues.errors)


# ---- the draw, the scoring and the share code -------------------------------------------------------------------------------------------

def test_every_draw_is_8_distinct_questions_that_cover_every_scale_twice():
    out = json.loads(node("""const Q = await J('quizcore.js'); const res = [];
for (let n = 0; n < 300; n++) { const idx = Q.draw(QUIZ.questions, rand); res.push({ n: new Set(idx).size, len: idx.length, ok: Q.covers(QUIZ.questions, idx) }); }
console.log(JSON.stringify(res));"""))
    assert all(r["n"] == 8 and r["len"] == 8 and r["ok"] for r in out)


def test_the_share_code_round_trips_and_rejects_nonsense():
    out = json.loads(node("""const Q = await J('quizcore.js'); let ok = 0;
for (let n = 0; n < 200; n++) { const idx = Q.draw(QUIZ.questions, rand); const picks = idx.map((q) => ({ q, a: Math.floor(rand() * 4) }));
  const code = Q.encode(picks); const back = Q.decode(QUIZ.questions, code); if (JSON.stringify(back) === JSON.stringify(picks) && code.length === 8) ok++; }
console.log(JSON.stringify({ ok, bad: [Q.decode(QUIZ.questions, 'short'), Q.decode(QUIZ.questions, '00000000'), Q.decode(QUIZ.questions, '!!!!!!!!'), Q.decode(QUIZ.questions, 'ZZZZZZZZ')] }));"""))
    assert out["ok"] == 200 and out["bad"] == [None, None, None, None]


def test_a_fixed_set_of_answers_gives_a_fixed_result():
    run = """const Q = await J('quizcore.js');
const picks = [{ q: 1, a: 2 }, { q: 0, a: 1 }, { q: 6, a: 0 }, { q: 3, a: 3 }, { q: 9, a: 2 }, { q: 11, a: 3 }, { q: 4, a: 2 }, { q: 10, a: 2 }];
const r = Q.result(QUIZ, DRINKS, picks);
console.log(JSON.stringify({ point: r.t.point, arch: r.archetype.id, top: r.top.map((x) => x.d.id), wild: r.wild.d.id, near: r.nearest.length }));"""
    a, b = node(run), node(run)
    assert a == b
    d = json.loads(a)
    assert d["arch"] and len(d["top"]) == 3 and d["wild"] not in d["top"] and d["near"] == 12


def test_every_archetype_can_be_reached_by_some_answers():
    out = json.loads(node("""const Q = await J('quizcore.js'); const seen = {};
for (let n = 0; n < 20000; n++) { const idx = Q.draw(QUIZ.questions, rand); const picks = idx.map((q) => ({ q, a: Math.floor(rand() * 4) }));
  const a = Q.archetype(QUIZ.archetypes, Q.taste(QUIZ.questions, picks).point); seen[a.id] = (seen[a.id] || 0) + 1; }
console.log(JSON.stringify({ seen, all: QUIZ.archetypes.map((a) => a.id) }));"""))
    assert set(out["seen"]) == set(out["all"]), sorted(set(out["all"]) - set(out["seen"]))


def test_every_possible_run_gives_three_matches_and_a_wildcard():
    out = json.loads(node("""const Q = await J('quizcore.js'); let bad = 0;
for (let n = 0; n < 2000; n++) { const idx = Q.draw(QUIZ.questions, rand); const picks = idx.map((q) => ({ q, a: Math.floor(rand() * 4) }));
  const r = Q.result(QUIZ, DRINKS, picks); const ids = new Set(r.top.map((x) => x.d.id));
  if (r.top.length !== 3 || !r.wild || ids.has(r.wild.d.id) || r.nearest.length !== 12) bad++; }
// the extremes too: every answer that pushes a scale one way
for (const dir of [1, -1]) { const picks = QUIZ.questions.slice(0, 8).map((q, i) => ({ q: i, a: dir > 0 ? 1 : 0 })); const r = Q.result(QUIZ, DRINKS, picks); if (r.top.length !== 3 || !r.wild) bad++; }
console.log(bad);"""))
    assert out == 0


def test_any_drink_may_be_recommended_with_or_without_a_photo():
    out = json.loads(node("""const Q = await J('quizcore.js'); let photo = 0, none = 0;
for (let n = 0; n < 500; n++) { const idx = Q.draw(QUIZ.questions, rand); const picks = idx.map((q) => ({ q, a: Math.floor(rand() * 4) }));
  for (const x of Q.result(QUIZ, DRINKS, picks).top) { if (x.d.thumb) photo++; else none++; } }
console.log(JSON.stringify({ photo, none }));"""))
    assert out["photo"] > 0 and out["none"] > 0


def test_no_drink_is_recommended_in_more_than_15_percent_of_500_random_runs():
    out = json.loads(node("""const Q = await J('quizcore.js'); const rec = {};
for (let n = 0; n < 500; n++) { const idx = Q.draw(QUIZ.questions, rand); const picks = idx.map((q) => ({ q, a: Math.floor(rand() * 4) }));
  for (const x of Q.result(QUIZ, DRINKS, picks).top) rec[x.d.id] = (rec[x.d.id] || 0) + 1; }
console.log(JSON.stringify(Object.entries(rec).sort((a, b) => b[1] - a[1]).slice(0, 3)));"""))
    assert out[0][1] / 500 <= 0.15, out


# ---- the block-ray shape ------------------------------------------------------------------------------------------------------------------

def rays(profile, opts="{}"):
    return node(f"const R = await J('rays.js'); console.log(R.raysSVG({json.dumps(profile)}, {opts}));")


def test_the_filled_block_count_on_each_ray_equals_the_score():
    for profile in ({"sweet": 1, "body": 2, "zing": 3, "aroma": 4, "fizz": 5, "funk": 1}, {"sweet": 5, "body": 5, "zing": 1, "aroma": 2, "fizz": 3, "funk": 4}):
        for size in (280, 160, 64):
            svg = rays(profile, f"{{ size: {size} }}")
            for key, score in profile.items():
                on = len(re.findall(rf'class="rb on[^"]*" data-ray="{key}"', svg))
                assert on == score, (size, key, on, score)
            assert svg.count("<rect class=\"rb-hub\"") == 1


def test_big_shapes_have_five_blocks_a_ray_and_labels_in_order_clockwise_from_the_top():
    svg = rays({"sweet": 3, "body": 3, "zing": 3, "aroma": 3, "fizz": 3, "funk": 3}, "{ size: 280 }")
    assert len(re.findall(r'class="rb (on|off)', svg)) == 30
    assert re.findall(r'class="rb-label"[^>]*>([A-Z]+)<', svg) == ["DRY", "RICH", "ZING", "SAVOURY", "FIZZ", "FUNK"]
    assert re.findall(r'data-ray="(\w+)"', svg)[::5] == ["sweet", "body", "zing", "aroma", "fizz", "funk"]


def test_estimated_blocks_are_dashed_and_the_title_reads_the_scores():
    p = {"sweet": 4, "body": 3, "zing": 4, "aroma": 2, "fizz": 2, "funk": 1}
    est = rays(p, "{ size: 160, estimated: true }")
    assert "rb on est" in est and "rb off est" not in est
    assert "rb on est" not in rays(p, "{ size: 160 }")
    assert "<title>Flavour: dry 4, rich 3, zing 4, savoury 2, fizz 2, funk 1</title>" in est


def test_the_small_shape_keeps_blocks_at_5_px_and_below_that_shows_filled_blocks_only():
    p = {"sweet": 2, "body": 2, "zing": 2, "aroma": 2, "fizz": 2, "funk": 2}
    out = json.loads(node(f"""const R = await J('rays.js'); const g = R.geometry(64);
console.log(JSON.stringify({{ px: 64 * g.b / g.vb, full: (R.raysSVG({json.dumps(p)}, {{ size: 64 }}).match(/class="rb /g) || []).length,
  tiny: (R.raysSVG({json.dumps(p)}, {{ size: 40 }}).match(/class="rb /g) || []).length, tinyOff: (R.raysSVG({json.dumps(p)}, {{ size: 40 }}).match(/rb off/g) || []).length }}));"""))
    assert out["px"] >= 5 and out["full"] == 30
    assert out["tiny"] == 12 and out["tinyOff"] == 0


def test_a_result_card_marks_the_drinks_score_on_each_ray():
    svg = rays({"sweet": 3, "body": 3, "zing": 3, "aroma": 3, "fizz": 3, "funk": 3}, "{ size: 64, mark: { sweet: 5, body: 1, zing: 2, aroma: 3, fizz: 4, funk: 5 } }")
    marks = re.findall(r'class="rb mark" data-ray="(\w+)" data-mark="(\d)"', svg)
    assert marks == [("sweet", "5"), ("body", "1"), ("zing", "2"), ("aroma", "3"), ("fizz", "4"), ("funk", "5")]


def test_the_wildcard_line_names_the_scale_with_much_for_two_and_far_for_three():
    out = json.loads(node("""const Q = await J('quizcore.js');
const t = { point: { sweet: 3, body: 3, zing: 3, aroma: 2, fizz: 1, funk: 3 } };
const d = (k, v) => ({ profile: { sweet: 3, body: 3, zing: 3, aroma: 2, fizz: 1, funk: 3, [k]: v } });
console.log(JSON.stringify([Q.wildcardWhy(t, d('fizz', 3), 'fizz'), Q.wildcardWhy(t, d('aroma', 5), 'aroma'), Q.wildcardWhy(t, d('body', 5), 'body'), Q.wildcardWhy(t, d('sweet', 1), 'sweet'), Q.wildcardWhy(t, d('funk', 5), 'funk')]));"""))
    assert out == ["Close to your shape, but much fizzier", "Close to your shape, but far more savoury", "Close to your shape, but much richer",
                   "Close to your shape, but much sweeter", "Close to your shape, but much funkier"]
