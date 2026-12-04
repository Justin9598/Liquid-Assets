"""Browser and spread checks for the flavour quiz (Plan 20 section 4).

check_quiz   plays #/quiz through to the result at the five sizes in light and dark, opens a shared result link, plays once with reduced motion,
             and visits every drink page to confirm the flavour shape: filled blocks equal the scores, and the ESTIMATED chip is there exactly where
             `profileEstimated` is set.
spread       500 random answer sets through the real scoring (Node) logging how often each drink is recommended; any drink in more than 15 percent
             of the runs is flagged as a sign the scales are lopsided.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

SIZES = [(375, 812), (390, 844), (745, 900), (1440, 900), (1920, 1080)]
RUNS = 500
LIMIT = 0.15

PLAY_JS = r"""
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const until = async (fn, ms = 6000) => { const t = Date.now(); while (Date.now() - t < ms) { const v = fn(); if (v) return v; await sleep(40); } return null; };
  const out = { notes: [] };
  const start = await until(() => document.querySelector('#quiz-go'));
  if (!start) return { notes: ['no start button'] };
  out.startH1 = document.querySelector('h1')?.textContent.trim();
  start.click();
  let backChecked = false;
  for (let i = 0; i < 8; i++) {
    const q = await until(() => { const h = document.querySelector('#quiz-q'); return h && h.textContent.includes(`${i + 1}/8`) ? h : null; });
    if (!q) { out.notes.push(`question ${i + 1} did not appear`); return out; }
    const bar = document.querySelector('.qp');
    if (bar?.getAttribute('aria-valuenow') !== String(i + 1) || bar.querySelectorAll('.qp-sq').length !== 8) out.notes.push(`progress wrong on ${i + 1}`);
    const btns = [...document.querySelectorAll('.quiz-a')];
    if (btns.length !== 4 || btns.some((b) => b.tagName !== 'BUTTON' || b.tabIndex < 0)) out.notes.push(`answers on ${i + 1} are not four focusable buttons`);
    if (document.activeElement !== q) out.notes.push(`focus did not move to the question on ${i + 1}`);
    if (i === 2 && !backChecked) {                                    // Back returns to the previous question and Next answers it again
      backChecked = true;
      document.querySelector('#quiz-back').click();
      const b2 = await until(() => document.querySelector('#quiz-q')?.textContent.includes('2/8'));
      if (!b2) { out.notes.push('Back did not return to question 2'); return out; }
      document.querySelectorAll('.quiz-a')[1].click();
      await until(() => document.querySelector('#quiz-q')?.textContent.includes('3/8'));
    }
    const wide = [...document.querySelectorAll('.quiz-a')].some((b) => b.scrollWidth > b.clientWidth + 1);
    if (wide) out.notes.push(`an answer overflows on ${i + 1}`);
    document.querySelectorAll('.quiz-a')[(i * 3 + 1) % 4].click();
  }
  const res = await until(() => location.hash.startsWith('#/quiz/r/') && document.querySelector('.match') ? true : null, 8000);
  if (!res) { out.notes.push('no result after eight answers'); return out; }
  out.hash = location.hash;
  out.arch = document.querySelector('h1')?.textContent.trim();
  out.matches = document.querySelectorAll('.matches:not(.matches--all) .match').length;
  out.wild = document.querySelectorAll('.match--wild').length;
  out.shape = document.querySelectorAll('.quiz-shape svg.rays').length;
  out.small = document.querySelectorAll('.matches:not(.matches--all) .match-rays svg.rays').length;
  out.cards = document.querySelectorAll('.matches:not(.matches--all) a.drink').length;
  out.sw = document.documentElement.scrollWidth - innerWidth;
  document.querySelector('#quiz-more').click();
  out.near = document.querySelectorAll('#quiz-near .match').length;
  out.nearShown = !document.querySelector('#quiz-near').hidden;
  return out;
})()
"""

DRINKS_JS = r"""
(async (ids) => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const bad = [];
  for (const [id, name, score, est] of ids) {
    const want = `#/drink/${encodeURIComponent(id)}`;
    for (let attempt = 0; attempt < 3; attempt++) {                   // a hash set while the browser is still busy with the last page can be dropped: set it again
      location.hash = want;
      const t = Date.now();
      while (Date.now() - t < 5000 && document.querySelector('#page h1')?.textContent.trim() !== name) await sleep(25);
      if (document.querySelector('#page h1')?.textContent.trim() === name) break;
      if (attempt) bad.push(`(note) ${id}: the address had to be set ${attempt + 1} times`);
    }
    if (document.querySelector('#page h1')?.textContent.trim() !== name) { bad.push(`${id}: the page did not open (the address is ${location.hash.slice(0, 60)}, the title is ${document.querySelector('#page h1')?.textContent.trim()})`); continue; }
    let svg = document.querySelector('.spec--flavour svg.rays');
    if (!svg) { bad.push(`${id}: no flavour shape`); continue; }
    let on = svg.querySelectorAll('.rb.on').length;
    if (on !== score) { await sleep(400); svg = document.querySelector('.spec--flavour svg.rays'); on = svg ? svg.querySelectorAll('.rb.on').length : -1; if (on === score) bad.push(`(note) ${id}: the shape was stale for a moment after the title changed`); }
    if (on !== score) bad.push(`${id}: ${on} filled blocks, scores add up to ${score} (the shape says "${svg?.querySelector('title')?.textContent}", the address is ${location.hash.slice(0, 60)}, the title is ${document.querySelector('#page h1')?.textContent.trim()})`);
    const chip = !!document.querySelector('.spec--flavour .chip--est');
    if (chip !== est) bad.push(`${id}: estimated chip ${chip}, profileEstimated ${est}`);
    if (!svg.querySelector('title')?.textContent.startsWith('Flavour: dry ')) bad.push(`${id}: no accessible name`);
  }
  return bad;
})
"""


def check_quiz(b, base, docs, quick=False):
    from smoke_brutal import wait_ready
    problems = []
    sizes = [(390, 844), (1440, 900)] if quick else SIZES
    for w, h in sizes:
        for scheme in ("light", "dark"):
            page = b.page(w, h, mobile=w < 600, scheme=scheme)
            page.logs.clear()
            page.goto(f"{base}/#/quiz", settle=True)
            wait_ready(page)
            r = page.eval(PLAY_JS, await_promise=True)
            tag = f"quiz {w}px {scheme}"
            problems += [f"{tag}: {n}" for n in r.get("notes", [])]
            if r.get("notes"):
                page.close()
                continue
            if (r["matches"], r["wild"], r["shape"], r["small"], r["cards"]) != (4, 1, 1, 4, 4):
                problems.append(f"{tag}: result has {r['matches']} matches, {r['wild']} wildcard, {r['shape']} big shape, {r['small']} small shapes")
            if r["near"] != 12 or not r["nearShown"]:
                problems.append(f"{tag}: 'See all drinks like this' shows {r['near']} drinks")
            if r["sw"] > 0:
                problems.append(f"{tag}: result scrolls sideways by {r['sw']}px")
            if page.logs:
                problems.append(f"{tag}: console errors {page.logs[:2]}")
            if (w, scheme) == (1440, "light"):                           # a shared link opens the same result
                page2 = b.page(w, h, scheme=scheme)
                page2.goto(f"{base}/{r['hash']}", settle=True)
                wait_ready(page2)
                again = page2.eval("document.querySelector('h1')?.textContent.trim()")
                if again != r["arch"]:
                    problems.append(f"{tag}: the shared link gave '{again}', not '{r['arch']}'")
                page2.goto(f"{base}/#/quiz/r/nonsense", settle=True)
                wait_ready(page2)
                if page2.eval("document.querySelector('#quiz-go') ? 'start' : 'other'") != "start":
                    problems.append(f"{tag}: a bad share code did not fall back to the start screen")
                page2.close()
            page.close()
    page = b.page(1440, 900, reduced_motion=True)
    page.goto(f"{base}/#/quiz", settle=True)
    wait_ready(page)
    r = page.eval(PLAY_JS, await_promise=True)
    problems += [f"quiz reduced motion: {n}" for n in r.get("notes", [])]
    page.close()
    # every drink page has its flavour shape, and the ESTIMATED chip is where profileEstimated says
    drinks = json.loads((Path(docs) / "data" / "drinks.json").read_text(encoding="utf-8"))
    ids = [[d["id"], d["name"], sum(d["profile"].values()), bool(d["profileEstimated"])] for d in drinks if d.get("profile")]
    if quick:
        ids = ids[::12]
    page = b.page(1440, 900)
    page.goto(f"{base}/#/about", settle=True)
    wait_ready(page)
    bad = page.eval(f"({DRINKS_JS})({json.dumps(ids)})", await_promise=True, timeout=600)
    stale = [x for x in bad if x.startswith("(note)")]
    bad = [x for x in bad if not x.startswith("(note)")]
    if stale:
        print("  note:", stale[0], f"(+{len(stale) - 1} more)" if len(stale) > 1 else "")
    problems += [f"drink page {x}" for x in bad[:10]]
    if len(bad) > 10:
        problems.append(f"drink pages: {len(bad) - 10} more problems")
    page.close()
    return problems


def spread(docs, root):
    """(problems, rows): the 500-run table, written to reports/plan20/spread.json."""
    node = shutil.which("node")
    if not node:
        return ["spread: no node"], []
    js = Path(root) / "docs" / "assets" / "js"
    script = f"""import fs from 'node:fs';
const Q = await import('file:///' + {json.dumps(js.as_posix())} + '/quizcore.js');
const quiz = JSON.parse(fs.readFileSync({json.dumps((Path(docs) / 'data' / 'quiz.json').as_posix())}, 'utf8'));
const drinks = JSON.parse(fs.readFileSync({json.dumps((Path(docs) / 'data' / 'drinks.json').as_posix())}, 'utf8'));
let seed = 20261204; const rand = () => {{ seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; }};
const rec = {{}}; const arch = {{}};
for (let n = 0; n < {RUNS}; n++) {{
  const idx = Q.draw(quiz.questions, rand); const picks = idx.map((q) => ({{ q, a: Math.floor(rand() * 4) }}));
  const r = Q.result(quiz, drinks, picks); arch[r.archetype.name] = (arch[r.archetype.name] || 0) + 1;
  for (const x of r.top) rec[x.d.id] = (rec[x.d.id] || 0) + 1;
}}
console.log(JSON.stringify({{ rec, arch }}));"""
    r = subprocess.run([node, "--input-type=module", "-e", script], capture_output=True, text=True, encoding="utf-8", timeout=120)
    if r.returncode:
        return [f"spread: {r.stderr[:200]}"], []
    data = json.loads(r.stdout)
    rows = sorted(data["rec"].items(), key=lambda kv: -kv[1])
    out = Path(root) / "reports" / "plan20"
    out.mkdir(parents=True, exist_ok=True)
    (out / "spread.json").write_text(json.dumps({"runs": RUNS, "limit": LIMIT, "distinctDrinks": len(rows), "top": [{"id": k, "runs": v, "share": round(v / RUNS, 3)} for k, v in rows[:20]],
                                                 "archetypes": data["arch"]}, indent=1), encoding="utf-8")
    flagged = [f"spread: {k} is recommended in {v / RUNS:.1%} of {RUNS} runs (limit {LIMIT:.0%})" for k, v in rows if v / RUNS > LIMIT]
    return flagged, rows
