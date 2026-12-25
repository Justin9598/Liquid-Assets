"""Spec values and The Tab fit on every drink page (Plan 22), at the five sizes in light and dark.

For every drink page:
  - no spec value is wider than its card's content (scrollWidth is not more than clientWidth), and no spec label or line of small print is
  - no word in a spec value is split across lines (each word is measured with a Range; a word on two lines has line boxes at two heights)
  - The Tab does not scroll sideways: the list fits its width and no chip reaches past the right edge of the page
  - the page does not scroll sideways
and the screenshots in reports/plan22/ (Defialy, Ardbeg Smoketrails and a sake with a long rice name, at 390 dark and 1440 light).

    python build/tools/smoke_specfit.py           checks and screenshots
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp import Browser  # noqa: E402
import smoke_brutal as sb  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SIZES = [(320, 640), (375, 812), (390, 844), (745, 900), (1440, 900), (1920, 1080)]
SHOT_IDS = ["defialy-candlebark-hill-pinot-noir-2023", "ardbeg-smoketrails-cote-rotie-edition", "mikotsuru-junmai-muroka-nama-genshu-origarami"]

LOOP_JS = r"""
(async (ids) => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const bad = [];
  const splitWords = (el) => {
    const out = []; const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let n;
    while ((n = walker.nextNode())) {
      const re = /\S+/g; let m;
      while ((m = re.exec(n.data))) {
        const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length);
        if (new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size > 1) out.push(m[0]);
      }
    }
    return out;
  };
  for (const [id, name] of ids) {
    const want = `#/drink/${encodeURIComponent(id)}`;
    for (let attempt = 0; attempt < 3; attempt++) {
      location.hash = want;
      const t = Date.now();
      while (Date.now() - t < 5000 && document.querySelector('#page h1')?.textContent.trim() !== name) await sleep(25);
      if (document.querySelector('#page h1')?.textContent.trim() === name) break;
    }
    if (document.querySelector('#page h1')?.textContent.trim() !== name) { bad.push(`${id}: the page did not open`); continue; }
    await document.fonts.ready;
    await sleep(110);
    const iw = document.documentElement.clientWidth;
    if (document.documentElement.scrollWidth > iw) bad.push(`${id}: the page scrolls sideways (${document.documentElement.scrollWidth} > ${iw})`);
    for (const el of document.querySelectorAll('.spec .spec-value, .spec .spec-label, .spec .spec-why')) {
      if (el.scrollWidth > el.clientWidth + 1) bad.push(`${id}: '${el.textContent.trim().slice(0, 40)}' is wider than its card (${el.scrollWidth} > ${el.clientWidth})`);
    }
    // The text's own right edge against the card's content edge. scrollWidth is no use here: in a grid cell with min-width:auto the box grows with
    // its longest word, so scrollWidth always equals clientWidth while the word runs out of the card.
    for (const el of document.querySelectorAll('.spec .spec-value, .spec .spec-label, .spec .spec-why')) {
      const card = el.closest('.spec'); const cs = getComputedStyle(card);
      const edge = card.getBoundingClientRect().right - parseFloat(cs.borderRightWidth) - parseFloat(cs.paddingRight);
      const rg = document.createRange(); rg.selectNodeContents(el);
      const right = Math.max(0, ...[...rg.getClientRects()].map((x) => x.right));
      if (right > edge + 0.5) bad.push(`${id}: '${el.textContent.trim().slice(0, 40)}' runs ${(right - edge).toFixed(1)}px past its card's content edge`);
    }
    for (const el of document.querySelectorAll('.spec .spec-value')) {
      const w = splitWords(el);
      if (w.length) bad.push(`${id}: split word(s) ${w.join(', ')} in '${el.textContent.trim().slice(0, 40)}'`);
    }
    // Plan 22 addendum: on a two-column grid no half-width card is left alone in its row
    for (const grid of document.querySelectorAll('.specs')) {
      if (getComputedStyle(grid).gridTemplateColumns.trim().split(/\s+/).length !== 2) continue;
      const full = grid.getBoundingClientRect().width; const rows = new Map();
      for (const c of grid.children) { if (!c.classList.contains('spec')) continue; const r = c.getBoundingClientRect(); const k = Math.round(r.top); rows.set(k, [...(rows.get(k) || []), r.width]); }
      for (const ws of rows.values()) if (ws.length === 1 && ws[0] < full * 0.75) { bad.push(`${id}: a half-width spec card is alone in its row (${Math.round(ws[0])} of ${Math.round(full)}px)`); break; }
    }
    const tl = document.querySelector('.tab-list');
    if (tl) {
      if (tl.scrollWidth > tl.clientWidth + 1) bad.push(`${id}: The Tab scrolls sideways (${tl.scrollWidth} > ${tl.clientWidth})`);
      for (const c of tl.querySelectorAll('.tag')) if (c.getBoundingClientRect().right > iw + 0.5) { bad.push(`${id}: a Tab chip runs past the right edge`); break; }
    }
  }
  return bad;
})
"""


def check_specfit(b, base, docs, quick=False, shots_dir=None):
    problems = []
    drinks = json.loads((Path(docs) / "data" / "drinks.json").read_text(encoding="utf-8"))
    ids = [[d["id"], d["name"]] for d in drinks]
    if quick:
        ids = ids[::8]
    for w, h in ([(390, 844), (1440, 900)] if quick else SIZES):
        for scheme in ("light", "dark"):
            page = b.page(w, h, mobile=w < 600, scheme=scheme)
            page.goto(f"{base}/#/about", settle=True)
            sb.wait_ready(page)
            bad = page.eval(f"({LOOP_JS})({json.dumps(ids)})", await_promise=True, timeout=900)
            problems += [f"spec fit {w}px {scheme}: {x}" for x in bad[:8]]
            if len(bad) > 8:
                problems.append(f"spec fit {w}px {scheme}: {len(bad) - 8} more problems")
            page.close()
    if shots_dir:
        Path(shots_dir).mkdir(parents=True, exist_ok=True)
        for did in SHOT_IDS:
            for w, h, mob, scheme in ((1440, 900, False, "light"), (390, 844, True, "dark")):
                page = b.page(w, h, mobile=mob, scheme=scheme)
                page.goto(f"{base}/#/drink/{did}", settle=True)
                sb.wait_ready(page)
                time.sleep(1.0)
                page.screenshot(str(Path(shots_dir) / f"{did}-{w}-{scheme}.png"), full=True)
                page.close()
    return problems


def main():
    srv, base = sb.serve(ROOT / "docs")
    quick = "--quick" in sys.argv
    with Browser() as b:
        problems = check_specfit(b, base, ROOT / "docs", quick, ROOT / "reports" / "plan22")
    srv.shutdown()
    for p in problems:
        print("  PROBLEM", p)
    print(f"spec fit: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
