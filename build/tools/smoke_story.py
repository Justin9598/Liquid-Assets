"""Browser checks for The Story (Plan 21 section 4), and its screenshots in reports/plan21/.

The built site has no write-ups yet (or only approved ones), so this serves a test write-up in place of the built files for one drink. It is
served from memory by the test server and is never written to docs/.

  - with a write-up: a card labelled THE STORY sits under the title block and above the specs, at the five sizes in light and dark, with no
    sideways scroll and no console error; the text is the write-up and a line is no wider than about 65 characters
  - without one: no Story card
  - the site search finds the drink by a word that is only in its write-up

    python build/tools/smoke_story.py            checks and screenshots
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
SIZES = [(375, 812), (390, 844), (745, 900), (1440, 900), (1920, 1080)]
WITH = "kirei-mannen-junmai-daiginjo-nama-genshu"
FIXTURE = ("A test write-up that is never published. It tells you the drink is dry and clean, brewed with soft water and finished with a hint of "
           "cedarwood, and that it suits grilled fish.")

JS = r"""
(() => {
  const card = document.querySelector('.story-card');
  const hero = document.querySelector('.drink-hero');
  const specs = document.querySelector('.specs, #h-spec');
  const r = (e) => e && e.getBoundingClientRect();
  const label = document.querySelector('#h-story');
  const p = card && card.querySelector('.prose p');
  return {
    card: !!card, text: p ? p.textContent : '', label: label ? label.textContent.trim() : '',
    labelCaps: label ? getComputedStyle(label).textTransform : '', labelFont: label ? getComputedStyle(label).fontFamily : '',
    below: card && hero ? r(card).top >= r(hero).bottom - 1 : null, above: card && specs ? r(card).bottom <= r(specs).top + 1 : null,
    sw: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    border: card ? getComputedStyle(card).borderTopWidth : '', shadow: card ? getComputedStyle(card).boxShadow : '',
    proseW: p ? p.getBoundingClientRect().width : 0, fs: p ? parseFloat(getComputedStyle(p).fontSize) : 0,
    bg: card ? getComputedStyle(card).backgroundColor : '', fg: p ? getComputedStyle(p).color : '',
  };
})()
"""


def overrides(docs, with_id, text):
    d = json.loads((Path(docs) / "data" / "drinks" / f"{with_id}.json").read_text(encoding="utf-8"))
    d["story"] = text
    idx = json.loads((Path(docs) / "data" / "drinks.json").read_text(encoding="utf-8"))
    for x in idx:
        if x["id"] == with_id:
            x["story"] = text
    return {f"/data/drinks/{with_id}.json": json.dumps(d, ensure_ascii=False), "/data/drinks.json": json.dumps(idx, ensure_ascii=False)}


def pick_without(docs, avoid):
    """A drink to show with no write-up. Once every drink has one (Plan 21 section 3), the test server serves this drink without its story."""
    idx = json.loads((Path(docs) / "data" / "drinks.json").read_text(encoding="utf-8"))
    pool = [x for x in idx if x["id"] != avoid and x["thumb"] and x["category"] == "sake"]
    return next((x["id"] for x in pool if not x.get("story")), pool[0]["id"])


def strip_story(docs, did, over):
    """Add to the overrides a copy of drink `did` with no write-up (in the page data and in the index record)."""
    d = json.loads((Path(docs) / "data" / "drinks" / f"{did}.json").read_text(encoding="utf-8"))
    d["story"] = None
    over[f"/data/drinks/{did}.json"] = json.dumps(d, ensure_ascii=False)
    idx = json.loads(over["/data/drinks.json"])
    for x in idx:
        if x["id"] == did:
            x.pop("story", None)
    over["/data/drinks.json"] = json.dumps(idx, ensure_ascii=False)
    return over


def lum(rgb):
    def c(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)


def rgb(s):
    import re
    return [float(x) for x in re.findall(r"[\d.]+", s)[:3]]


def contrast(a, b):
    la, lb = sorted((lum(rgb(a)), lum(rgb(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check_story(b, docs, shots_dir=None, with_id=WITH, text=FIXTURE, shot_ids=()):
    problems = []
    without = pick_without(docs, with_id)
    srv, base = sb.serve(docs, strip_story(docs, without, overrides(docs, with_id, text)))
    try:
        for w, h in SIZES:
            for scheme in ("light", "dark"):
                tag = f"story {w}px {scheme}"
                page = b.page(w, h, mobile=w < 600, scheme=scheme)
                page.logs.clear()
                page.goto(f"{base}/#/drink/{with_id}", settle=True)
                sb.wait_ready(page)
                time.sleep(0.4)
                r = page.eval(JS)
                if not r["card"]:
                    problems.append(f"{tag}: no Story card on a drink with a write-up")
                else:
                    if r["text"] != text:
                        problems.append(f"{tag}: the card text is not the write-up")
                    if r["label"].upper() != "THE STORY" or r["labelCaps"] != "uppercase" or "Mono" not in r["labelFont"]:
                        problems.append(f"{tag}: the label is {r['label']!r}, {r['labelCaps']}, {r['labelFont']}")
                    if not r["below"] or not r["above"]:
                        problems.append(f"{tag}: the card is not between the title block and the specs")
                    if r["border"] != "3px" or r["shadow"] == "none":
                        problems.append(f"{tag}: the card lacks the 3px border and shadow ({r['border']}, {r['shadow'][:30]})")
                    if r["proseW"] > 0 and r["fs"] > 0 and r["proseW"] / (r["fs"] * 0.5) > 80:
                        problems.append(f"{tag}: lines run to about {r['proseW'] / (r['fs'] * 0.5):.0f} characters")
                    if contrast(r["fg"], r["bg"]) < 4.5:
                        problems.append(f"{tag}: the Story text contrast is {contrast(r['fg'], r['bg']):.1f}")
                if r["sw"] > 0:
                    problems.append(f"{tag}: scrolls sideways by {r['sw']}px")
                if page.logs:
                    problems.append(f"{tag}: console errors {page.logs[:2]}")
                if shots_dir and (w, h) in ((1440, 900), (390, 844)):
                    page.screenshot(str(Path(shots_dir) / f"with-story-{w}-{scheme}.png"), full=True)
                page.goto(f"{base}/#/drink/{without}", settle=True)
                sb.wait_ready(page)
                time.sleep(0.4)
                r2 = page.eval(JS)
                if r2["card"] or r2["label"]:
                    problems.append(f"{tag}: a drink with no write-up shows a Story card")
                if r2["sw"] > 0:
                    problems.append(f"{tag}: the drink without a write-up scrolls sideways")
                if shots_dir and (w, h) in ((1440, 900), (390, 844)):
                    page.screenshot(str(Path(shots_dir) / f"no-story-{w}-{scheme}.png"), full=True)
                page.close()
        # the search finds the drink by a word only the write-up holds
        page = b.page(1440, 900)
        page.goto(f"{base}/#/about", settle=True)
        sb.wait_ready(page)
        found = page.eval("""(async () => { const i = document.querySelector('#q-head'); i.focus(); i.value = 'cedarwood'; i.dispatchEvent(new Event('input', {bubbles: true}));
          await new Promise((r) => setTimeout(r, 800)); return [...document.querySelectorAll('[data-search] .results a')].map((a) => a.getAttribute('href')); })()""", await_promise=True)
        if f"#/drink/{with_id}" not in (found or []):
            problems.append(f"search: 'cedarwood' (only in the write-up) did not find the drink; got {found}")
        page.close()
    finally:
        srv.shutdown()
    return problems


def main():
    out = ROOT / "reports" / "plan21"
    out.mkdir(parents=True, exist_ok=True)
    with Browser() as b:
        problems = check_story(b, ROOT / "docs", out)
    for p in problems:
        print("  PROBLEM", p)
    print(f"story checks: {len(problems)} problems; screenshots in {out}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
