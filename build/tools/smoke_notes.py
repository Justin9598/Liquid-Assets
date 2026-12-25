"""Browser checks for the Tasting Notes card (Plan 24 section 3.3), and its screenshots.

It uses the real built site: the ten trial drinks have approved entries in content/palate.json.

  - a drink with all five rows (Kagura Hae), one with two rows (Akishika, whose entry also describes a sibling) and one with no entry:
    the card is labelled TASTING NOTES (uppercase mono), sits under The Story and above the Specs, shows only the rows that have a value
    in the order Aroma, Palate, Finish, Serve, Goes with, and ends with a source line that starts "From"
  - an other-year or sibling entry says so in that line; nothing in the card reads as the owner's own opinion
  - five sizes, light and dark: no sideways scroll, no console error, readable contrast
  - the site search finds a drink by a word that is only in its tasting notes

    python build/tools/smoke_notes.py [screenshot folder]
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp import Browser  # noqa: E402
import smoke_brutal as sb  # noqa: E402
from smoke_story import contrast  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SIZES = [(375, 812), (390, 844), (745, 900), (1440, 900), (1920, 1080)]
CASES = {
    # Serve is drawn as the zone blocks (Plan 25) when an entry has `temp`, so it is not a text row here; check_serve covers it
    "kagura-hae": ["Aroma", "Palate", "Finish", "Goes with"],                               # another release
    "akishika-moto-plus-one-junmai-muroka-nam": ["Palate"],                                 # a sibling
    "sugata-omachi": ["Aroma", "Palate", "Goes with"],                                      # no Finish row: a row without a value is left out
}
OPINION = re.compile(r"\b(I|my|me|mine|we|our)\b|\bowner\b|\bi (think|liked|loved)\b", re.I)

JS = r"""
(() => {
  const card = document.querySelector('.notes-card');
  const story = document.querySelector('.story-card');
  const specs = document.querySelector('.specs, #h-spec');
  const r = (e) => e && e.getBoundingClientRect();
  const label = document.querySelector('#h-notes');
  const src = card && card.querySelector('.notes-source');
  const dd = card && card.querySelector('.notes-row dd');
  return {
    card: !!card, label: label ? label.textContent.trim() : '', labelCaps: label ? getComputedStyle(label).textTransform : '',
    labelFont: label ? getComputedStyle(label).fontFamily : '',
    rows: card ? [...card.querySelectorAll('.notes-row dt')].map((e) => e.textContent.trim()) : [],
    values: card ? [...card.querySelectorAll('.notes-row dd')].map((e) => e.textContent.trim()) : [],
    source: src ? src.textContent.trim() : '', text: card ? card.textContent : '',
    belowStory: card && story ? r(card).top >= r(story).bottom - 1 : null, aboveSpecs: card && specs ? r(card).bottom <= r(specs).top + 1 : null,
    sw: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    border: card ? getComputedStyle(card).borderTopWidth : '', shadow: card ? getComputedStyle(card).boxShadow : '',
    bg: card ? getComputedStyle(card).backgroundColor : '', fg: dd ? getComputedStyle(dd).color : '',
    h2count: document.querySelectorAll('#h-notes').length, storyCard: !!story,
  };
})()
"""


def pick_without(docs):
    """A sake with a photo and no tasting notes."""
    idx = json.loads((Path(docs) / "data" / "drinks.json").read_text(encoding="utf-8"))
    return next(x["id"] for x in idx if x["category"] == "sake" and x["thumb"] and not x.get("palate"))


def check_notes(b, base, docs, shots_dir=None):
    problems = []
    without = pick_without(docs)
    docs = Path(docs)
    for w, h in SIZES:
        for scheme in ("light", "dark"):
            page = b.page(w, h, mobile=w < 600, scheme=scheme)
            for did, rows in CASES.items():
                tag = f"notes {did} {w}px {scheme}"
                page.logs.clear()
                page.goto(f"{base}/#/drink/{did}", settle=True)
                sb.wait_ready(page)
                time.sleep(0.4)
                r = page.eval(JS)
                if not r["card"]:
                    problems.append(f"{tag}: no Tasting Notes card")
                    continue
                if r["label"].upper() != "TASTING NOTES" or r["labelCaps"] != "uppercase" or "Mono" not in r["labelFont"]:
                    problems.append(f"{tag}: the label is {r['label']!r}, {r['labelCaps']}, {r['labelFont']}")
                if r["rows"] != rows:
                    problems.append(f"{tag}: rows are {r['rows']}, wanted {rows}")
                if any(not v for v in r["values"]):
                    problems.append(f"{tag}: a row has no value")
                if not r["source"].startswith("From "):
                    problems.append(f"{tag}: the source line is {r['source']!r}")
                if did != "sugata-omachi" and len(r["source"]) < 40:
                    problems.append(f"{tag}: an other-year or sibling entry does not say what it describes ({r['source']!r})")
                if OPINION.search(r["text"]):
                    problems.append(f"{tag}: the card reads like a personal opinion: {OPINION.search(r['text']).group(0)!r}")
                if r["storyCard"] and not r["belowStory"]:
                    problems.append(f"{tag}: the card is not under The Story")
                if not r["aboveSpecs"]:
                    problems.append(f"{tag}: the card is not above the Specs")
                if r["border"] != "3px" or r["shadow"] == "none":
                    problems.append(f"{tag}: the card lacks the 3px border and shadow ({r['border']}, {r['shadow'][:30]})")
                if r["h2count"] != 1:
                    problems.append(f"{tag}: {r['h2count']} Tasting Notes headings")
                if contrast(r["fg"], r["bg"]) < 4.5:
                    problems.append(f"{tag}: the text contrast is {contrast(r['fg'], r['bg']):.1f}")
                if r["sw"] > 0:
                    problems.append(f"{tag}: scrolls sideways by {r['sw']}px")
                if page.logs:
                    problems.append(f"{tag}: console errors {page.logs[:2]}")
                if shots_dir and (w, h) in ((1440, 900), (390, 844)):
                    page.screenshot(str(Path(shots_dir) / f"notes-{did}-{w}-{scheme}.png"), full=True)
            tag = f"notes (none) {w}px {scheme}"
            page.logs.clear()
            page.goto(f"{base}/#/drink/{without}", settle=True)
            sb.wait_ready(page)
            time.sleep(0.4)
            r = page.eval(JS)
            if r["card"] or r["label"]:
                problems.append(f"{tag}: a drink with no entry shows a Tasting Notes card")
            if r["sw"] > 0 or page.logs:
                problems.append(f"{tag}: sideways scroll {r['sw']}px or console errors {page.logs[:2]}")
            if shots_dir and (w, h) in ((1440, 900), (390, 844)):
                page.screenshot(str(Path(shots_dir) / f"notes-none-{w}-{scheme}.png"), full=True)
            page.close()
    # the search finds a drink by a word only its tasting notes hold
    page = b.page(1440, 900)
    page.goto(f"{base}/#/about", settle=True)
    sb.wait_ready(page)
    found = page.eval("""(async () => { const i = document.querySelector('#q-head'); i.focus(); i.value = 'burrata'; i.dispatchEvent(new Event('input', {bubbles: true}));
      await new Promise((r) => setTimeout(r, 800)); return [...document.querySelectorAll('[data-search] .results a')].map((a) => a.getAttribute('href')); })()""",
                      await_promise=True)
    if "#/drink/kagura-hae" not in (found or []):
        problems.append(f"search: 'burrata' (only in the tasting notes) did not find Kagura Hae; got {found}")
    page.close()
    return problems


SERVE_CASES = {                                   # Plan 25: id -> (best, ok) zones that must be lit; None means a text row and no bar
    "shichifukujin-super-dry-junmai": (["room", "hot"], ["cold", "warm"]),
    "kagura-hae": (["cold", "cool"], []),
    "komesou-brocken-splash-junmai-muroka-genshu": (["cold", "cool", "room", "warm"], []),
    "tenmei-junmai-ginjo-hiire-black-label": (["cold", "room", "warm"], []),
    "odayaka-sparkling": None,
}
SERVE_JS = r"""
(() => {
  const bar = document.querySelector('.serve-bar');
  const zones = bar ? [...bar.querySelectorAll('.serve-zone')] : [];
  const edge = (el) => { const cs = getComputedStyle(el); return el.getBoundingClientRect().right - parseFloat(cs.borderRightWidth) - parseFloat(cs.paddingRight); };
  const cut = [];
  for (const z of zones) for (const t of z.querySelectorAll('.serve-name, .serve-range')) {
    const rg = document.createRange(); rg.selectNodeContents(t);
    const rs = [...rg.getClientRects()];
    if (Math.max(0, ...rs.map((x) => x.right)) > edge(z) + 0.5 || new Set(rs.map((x) => Math.round(x.top))).size > 1) cut.push(t.textContent);
  }
  const head = document.querySelector('.serve-head');
  const hr = head && document.createRange(); if (hr) hr.selectNodeContents(head);
  const serveRow = [...document.querySelectorAll('.notes-row dt')].some((e) => e.textContent.trim() === 'Serve');
  const label = document.querySelector('.serve-label');
  return {
    bar: !!bar, serveRow, n: zones.length, tops: [...new Set(zones.map((z) => Math.round(z.getBoundingClientRect().top)))].length,
    cls: zones.map((z) => (z.classList.contains('serve-zone--best') ? 'best' : z.classList.contains('serve-zone--ok') ? 'ok' : 'off')),
    names: zones.map((z) => z.querySelector('.serve-name').textContent), cut, role: bar ? bar.getAttribute('role') : '', aria: bar ? bar.getAttribute('aria-label') : '',
    headRight: head ? Math.max(...[...hr.getClientRects()].map((x) => x.right)) : 0, cardEdge: head ? edge(head.closest('.notes-card')) : 0,
    border: bar ? getComputedStyle(bar).borderTopWidth : '', labelText: label ? label.textContent.trim() : '',
    sw: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
})()
"""


def check_serve(b, base):
    problems = []
    order = ["cold", "cool", "room", "warm", "hot"]
    for w, h in [(320, 640)] + SIZES:
        for scheme in ("light", "dark"):
            page = b.page(w, h, mobile=w < 600, scheme=scheme)
            for did, want in SERVE_CASES.items():
                tag = f"serve {did} {w}px {scheme}"
                page.logs.clear()
                page.goto(f"{base}/#/drink/{did}", settle=True)
                sb.wait_ready(page)
                time.sleep(0.4)
                r = page.eval(SERVE_JS)
                if want is None:
                    if r["bar"] or not r["serveRow"]:
                        problems.append(f"{tag}: a drink with no temp must keep its text Serve row and show no bar (bar {r['bar']}, row {r['serveRow']})")
                else:
                    if not r["bar"] or r["serveRow"]:
                        problems.append(f"{tag}: bar {r['bar']}, text row still shown {r['serveRow']}")
                        continue
                    if r["n"] != 5 or r["tops"] != 1:
                        problems.append(f"{tag}: {r['n']} boxes on {r['tops']} rows (wanted 5 on one)")
                    wanted = ["best" if z in want[0] else "ok" if z in want[1] else "off" for z in order]
                    if r["cls"] != wanted:
                        problems.append(f"{tag}: lit {r['cls']}, wanted {wanted}")
                    if r["cut"]:
                        problems.append(f"{tag}: text cut off or split in {r['cut']}")
                    if r["role"] != "img" or not r["aria"].startswith("Serving temperature. Best:"):
                        problems.append(f"{tag}: the bar's role/label is {r['role']!r} {r['aria']!r}")
                    if r["border"] != "3px" or r["labelText"].upper() != "SERVE":
                        problems.append(f"{tag}: frame {r['border']}, label {r['labelText']!r}")
                    if r["headRight"] > r["cardEdge"] + 0.5:
                        problems.append(f"{tag}: the heading runs past the card edge")
                if r["sw"] > 0 or page.logs:
                    problems.append(f"{tag}: sideways scroll {r['sw']}px or console errors {page.logs[:2]}")
            page.close()
    return problems


def main(argv):
    out = Path(argv[1]) if len(argv) > 1 else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    docs = ROOT / "docs"
    srv, base = sb.serve(docs)
    try:
        with Browser() as b:
            problems = check_notes(b, base, docs, out) + check_serve(b, base)
    finally:
        srv.shutdown()
    for p in problems:
        print("  PROBLEM", p)
    print(f"tasting notes checks: {len(problems)} problems" + (f"; screenshots in {out}" if out else ""))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
