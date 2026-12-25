"""Browser smoke test for the whole site (Plan 18 sections 5 and 6): every route, in light and dark, at five widths.

Serves docs/ on a local port and opens each page in headless Edge through cdp.py. It checks, on every route at 375, 390, 745, 1440 and 1920 wide
and in both colour schemes:

  - no horizontal page scroll and no console error or failed request
  - the three self-hosted fonts are loaded and none failed
  - every text colour passes WCAG AA against its background (4.5 to 1, or 3 to 1 for large text)
  - square corners everywhere (a border radius of 0 outside the maps)
  - no em or en dash, middle dot or bullet, section number or version label in the visible text
  - one marquee at most on the whole site, and only on the home page

and once: the old address shapes open the right new page, the reduced-motion version stops the marquee, and the shelves bento has no empty cell
for any number of categories from 5 to 11.

    python build/tools/smoke_brutal.py                      all of it, exit 1 on any problem
    python build/tools/smoke_brutal.py --shots DIR          also save the acceptance screenshots (1440x900 and 390x844, light and dark)
    python build/tools/smoke_brutal.py --docs DIR           test a built docs/ folder somewhere else
    python build/tools/smoke_brutal.py --quick              one size per kind of screen, for a fast look
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import socketserver
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp import Browser  # noqa: E402
from smoke_news import fixed_date  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SIZES = [(375, 812), (390, 844), (745, 900), (1440, 900), (1920, 1080)]
SCHEMES = ("light", "dark")

CONTRAST_JS = r"""
(() => {
  const parse = (s) => {
    let m = s.match(/rgba?\(([^)]+)\)/);
    if (m) { const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; }
    m = s.match(/color\(srgb ([^)]+)\)/);
    if (m) { const p = m[1].split(/[ \/]+/).filter(Boolean).map(Number); return [p[0] * 255, p[1] * 255, p[2] * 255, p.length > 3 ? p[3] : 1]; }
    return null;
  };
  const lin = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
  const lum = (c) => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  const over = (f, b) => [0, 1, 2].map((i) => f[i] * f[3] + b[i] * (1 - f[3])).concat([1]);
  const bgOf = (el) => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const c = getComputedStyle(e);
      if (c.backgroundImage !== 'none') return null;                 // a picture behind the text: not judged here
      const b = parse(c.backgroundColor);
      if (b && b[3] > 0) { layers.push(b); if (b[3] >= 1) break; }
    }
    if (!layers.length) return [255, 255, 255, 1];
    let out = layers.pop();
    while (layers.length) out = over(layers.pop(), out);
    return out;
  };
  const fails = [];
  let judged = 0;
  const skip = 'svg, .mm-stage, .maplibregl-map, img, canvas, .drink-photo, .polar, .stand';
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest(skip)) continue;
    const own = [...el.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim()).map((n) => n.textContent.trim()).join(' ');
    if (!own) continue;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    if (r.width < 1 || r.height < 1 || cs.visibility === 'hidden' || cs.display === 'none' || el.disabled || el.closest('[hidden], [disabled]')) continue;
    if (el.closest('.sr-only, [aria-hidden="true"]')) continue;
    let op = 1;
    for (let e = el; e; e = e.parentElement) op *= parseFloat(getComputedStyle(e).opacity);
    if (op < 0.05) continue;
    let fg = parse(cs.color);
    const bg = bgOf(el);
    if (!fg || !bg) continue;
    fg = [fg[0], fg[1], fg[2], fg[3] * op];
    const eff = over(fg, bg);
    const ratio = (Math.max(lum(eff), lum(bg)) + 0.05) / (Math.min(lum(eff), lum(bg)) + 0.05);
    const px = parseFloat(cs.fontSize);
    const bold = parseInt(cs.fontWeight, 10) >= 700;
    const need = px >= 24 || (px >= 18.66 && bold) ? 3 : 4.5;
    judged++;
    if (ratio < need) fails.push(`${el.tagName.toLowerCase()}.${String(el.className).slice(0, 30)} "${own.slice(0, 28)}" ${ratio.toFixed(2)} < ${need}`);
  }
  return { judged, fails: [...new Set(fails)].slice(0, 8) };
})()
"""

PAGE_JS = r"""
(() => {
  const bad = [];
  for (const e of document.querySelectorAll('body *')) {
    if (e.closest('svg, .maplibregl-map, .maplibregl-canvas-container')) continue;
    const c = getComputedStyle(e);
    if (['borderTopLeftRadius', 'borderTopRightRadius', 'borderBottomLeftRadius', 'borderBottomRightRadius'].some((k) => c[k] !== '0px')) bad.push(e.tagName.toLowerCase() + '.' + String(e.className).slice(0, 24));
  }
  const text = document.body.innerText;
  const heads = [...document.querySelectorAll('h1, h2, h3')].map((h) => h.textContent.trim());
  const dash = text.match(/[–—]/g) || [];
  const dots = text.match(/[·•●]/g) || [];
  const secnum = heads.filter((h) => /^(\d{1,2}[.)]\s|section\s+\d|§)/i.test(h));
  const ver = text.match(/\b(?:v\d+(?:\.\d+)?|version\s+\d|Plan\s+\d+)\b/g) || [];
  const marquees = [...document.querySelectorAll('*')].filter((e) => getComputedStyle(e).animationName !== 'none' && getComputedStyle(e).animationIterationCount === 'infinite').map((e) => String(e.className));
  const fonts = [...document.fonts];
  const families = [...new Set(fonts.filter((f) => f.status === 'loaded').map((f) => f.family.replace(/"/g, '')))];
  const failedFonts = fonts.filter((f) => f.status === 'error').map((f) => f.family);
  return {
    sw: document.documentElement.scrollWidth, iw: innerWidth, radius: [...new Set(bad)].slice(0, 6), dash: dash.length, dots: dots.length, secnum, ver: [...new Set(ver)],
    marquees, families, failedFonts, page: document.body.dataset.page || '', h1: (document.querySelector('h1') || {}).textContent || '',
    imgBroken: [...document.images].filter((i) => i.complete && i.naturalWidth === 0 && i.currentSrc).map((i) => i.currentSrc.slice(-50)).slice(0, 3),
  };
})()
"""

BENTO_JS = r"""
(async () => {
  const { bentoPlan } = await import('./assets/js/home.js');
  const out = [];
  for (let n = 5; n <= 11; n++) {
    const p = bentoPlan(n, 5);
    // cells: the big block 2x2, wide blocks 1x2 (columns x rows 1 x 1, span 2 columns), the rest 1x1; pack them with dense auto-flow
    const cols = 5, grid = Array.from({ length: p.rows }, () => Array(cols).fill(false));
    const items = [{ w: 2, h: 2 }, ...Array.from({ length: n - 1 }, (_, i) => ({ w: p.wide.includes(i + 1) ? 2 : 1, h: 1 }))];
    const fits = (r, c, w, h) => { for (let y = r; y < r + h; y++) for (let x = c; x < c + w; x++) if (y >= p.rows || x >= cols || grid[y][x]) return false; return true; };
    let placedAll = true;
    for (const it of items) {
      let done = false;
      for (let r = 0; r < p.rows && !done; r++) for (let c = 0; c < cols && !done; c++) if (fits(r, c, it.w, it.h)) { for (let y = r; y < r + it.h; y++) for (let x = c; x < c + it.w; x++) grid[y][x] = true; done = true; }
      if (!done) placedAll = false;
    }
    const empty = grid.flat().filter((v) => !v).length;
    out.push({ n, rows: p.rows, empty, placedAll });
  }
  return out;
})()
"""


class Q(http.server.SimpleHTTPRequestHandler):
    overrides: dict = {}                   # {"/data/places.json": text}: files the test serves in place of the built ones (fixtures, never published)

    def log_message(self, *a):
        pass

    def handle(self):
        try:
            super().handle()
        except OSError:
            pass

    def do_GET(self):
        body = self.overrides.get(self.path.split("?", 1)[0])
        if body is None:
            return super().do_GET()
        raw = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8" if self.path.split("?", 1)[0].endswith((".html", "/")) else "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class Quick(socketserver.ThreadingTCPServer):
    request_queue_size = 256            # the default backlog of 5 refuses connections when a page fetches a dozen files at once
    allow_reuse_address = True
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass


def serve(docs, overrides=None):
    handler = type("QO", (Q,), {"overrides": dict(overrides or {})})
    srv = Quick(("127.0.0.1", 0), functools.partial(handler, directory=str(docs)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def pick_routes(docs):
    """The routes to test, taken from the built data so the run follows the ledger: real ids for a drink with photo and specs, one with no
    photo, a wine, a maker."""
    drinks = json.loads((docs / "data" / "drinks.json").read_text(encoding="utf-8"))
    by_cat = lambda c, photo: next((d["id"] for d in drinks if d["category"] == c and bool(d["thumb"]) == photo), None)  # noqa: E731
    full = next((d["id"] for d in drinks if d["thumb"] and d["category"] == "sake"), None)
    routes = {"home": "", "sake": "sake", "sake-sub": "sake/junmai", "new": "new", "season": "season?season=autumn", "about": "about",
              "makers-world": "makers", "makers-japan": "makers?at=asia/east-asia/japan", "makers-iwate": "makers?at=asia/east-asia/japan/tohoku/iwate",
              "notfound": "nowhere/at/all"}
    for name, did in (("drink-full", "kirei-mannen-junmai-daiginjo-nama-genshu"), ("drink-nophoto", by_cat("sake", False)), ("drink-wine", by_cat("wine", True))):
        routes[name] = f"drink/{did or full}"
    routes["maker"] = "producer/akabu-shuzo"
    places = json.loads((docs / "data" / "places.json").read_text(encoding="utf-8"))
    routes["shops"] = "shops"
    routes["quiz"] = "quiz"                                              # the start screen; the play-through is in smoke_quiz.py
    routes["quiz-result"] = "quiz/r/61ofCLiG"                            # a fixed set of answers, so the result page is judged at every size
    routes["events"] = "events"                                          # the real list is empty until the owner approves a refresh
    routes["shop"] = f"shop/{places[0]['key']}"                     # the busiest place: a draft, with ledger facts only
    return routes


def fixture_routes(docs):
    """The Shops pages again, with the approved-place fixture served in place of data/places.json (never published)."""
    places = json.loads((docs / "data" / "places.json").read_text(encoding="utf-8"))
    return {"shops-approved": "shops", "shops-bars": "shops?kind=bar", "shop-approved": f"shop/{places[0]['key']}",
            "shop-event": f"shop/{places[2]['key']}", "shop-online": f"shop/{places[4]['key']}", "events-filled": "events"}


def fixture_overrides(docs):
    from smoke_fixtures import approved_places
    real = json.loads((docs / "data" / "places.json").read_text(encoding="utf-8"))
    from smoke_fixtures import news_fixture_json
    return {"/data/places.json": json.dumps(approved_places(real), ensure_ascii=False), "/data/news.json": news_fixture_json()}


def draft_overrides(docs):
    """The built site with every place a draft and the news empty: the state before the owner approved the write-ups (the empty and draft rules)."""
    from smoke_fixtures import as_drafts, empty_news
    real = json.loads((docs / "data" / "places.json").read_text(encoding="utf-8"))
    return {"/data/places.json": json.dumps(as_drafts(real), ensure_ascii=False), "/data/news.json": json.dumps(empty_news())}


def wait_ready(page, secs=12):
    page.eval(f"new Promise((r) => {{ const t = Date.now(); const f = () => (document.body.dataset.ready || Date.now() - t > {secs * 1000}) ? r() : setTimeout(f, 100); f(); }})", await_promise=True)


def check_route(page, base, name, route, w, scheme, problems, shots=None):
    page.logs.clear()
    page.goto(f"{base}/#/{route}", settle=True)
    wait_ready(page)
    time.sleep(0.7 if "makers" in name or name == "maker" else 0.3)
    d = page.eval(PAGE_JS)
    tag = f"{name} {w}px {scheme}"
    if d["sw"] > d["iw"]:
        problems.append(f"{tag}: sideways scroll ({d['sw']} > {d['iw']})")
    if page.logs:
        problems.append(f"{tag}: console errors {page.logs[:2]}")
    if d["radius"]:
        problems.append(f"{tag}: rounded corners on {d['radius']}")
    if d["dash"] or d["dots"]:
        problems.append(f"{tag}: {d['dash']} dashes and {d['dots']} decorative dots in the text")
    if d["secnum"] or d["ver"]:
        problems.append(f"{tag}: section numbers {d['secnum']} or version labels {d['ver']}")
    if d["failedFonts"]:
        problems.append(f"{tag}: fonts failed {d['failedFonts']}")
    if d["imgBroken"]:
        problems.append(f"{tag}: broken images {d['imgBroken']}")
    for fam in ("Bricolage Grotesque", "Archivo", "Space Mono"):
        if name == "home" and fam not in d["families"]:
            problems.append(f"{tag}: font {fam} did not load")
    if d["marquees"] and name != "home":
        problems.append(f"{tag}: a marquee outside the home page {d['marquees']}")
    if len(d["marquees"]) > 1:
        problems.append(f"{tag}: more than one marquee {d['marquees']}")
    c = page.eval(CONTRAST_JS)
    if c["fails"]:
        problems.append(f"{tag}: contrast {c['fails']}")
    if shots:
        page.screenshot(str(shots / f"{name}-{w}-{scheme}.png"), full=False)
    return d


def real_map_shots(base, routes, shots):
    """The maps again with the real map (software WebGL), which is what visitors see; the main run uses the SVG map."""
    with Browser(webgl=True) as bw:
        for (w, h) in ((1440, 900), (390, 844)):
            for scheme in SCHEMES:
                page = bw.page(w, h, mobile=w < 600, scheme=scheme)
                for name in ("makers-world", "makers-japan", "makers-iwate", "maker"):
                    page.goto(f"{base}/#/{routes[name]}", settle=True)
                    wait_ready(page)
                    time.sleep(4.0)
                    page.screenshot(str(shots / f"{name}-{w}-{scheme}.png"), full=False)
                page.close()


def run(docs, shots=None, quick=False):
    docs = Path(docs)
    problems: list[str] = []
    routes = pick_routes(docs)
    froutes = fixture_routes(docs)
    srv, base = serve(docs)
    fsrv, fbase = serve(docs, fixture_overrides(docs))
    dsrv, dbase = serve(docs, draft_overrides(docs))
    sizes = [(390, 844), (1440, 900)] if quick else SIZES
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    count = 0
    with Browser() as b:
        for (w, h) in sizes:
            for scheme in SCHEMES:
                page = b.page(w, h, mobile=w < 600, scheme=scheme)
                fpage = b.page(w, h, mobile=w < 600, scheme=scheme)          # the fixture pages run on a fixed day (see smoke_news.py)
                fixed_date(fpage)
                for name, route in {**routes, **froutes}.items():
                    shot = shots if shots and (w, h) in ((1440, 900), (390, 844)) else None
                    try:
                        check_route(fpage if name in froutes else page, fbase if name in froutes else base, name, route, w, scheme, problems, shot)
                        count += 1
                    except Exception as exc:  # noqa: BLE001
                        problems.append(f"{name} {w}px {scheme}: the check itself failed: {exc}")
                page.close()
                fpage.close()
        from smoke_news import check_header, check_news
        from smoke_shops import check_shops
        from smoke_real import check_real
        problems += check_shops(b, dbase, fbase, docs)
        problems += check_news(b, dbase, fbase, docs)
        problems += check_real(b, base, docs)
        problems += check_header(b, base)
        from smoke_quiz import check_quiz, spread
        problems += check_quiz(b, base, docs, quick)
        from smoke_story import check_story
        problems += check_story(b, docs)                                 # Plan 21: The Story card, with and without a write-up, and the search
        from smoke_notes import check_notes, check_serve
        problems += check_notes(b, base, docs)
        problems += check_serve(b, base)                                 # Plan 25: the serving temperature zone blocks
        from smoke_specfit import check_specfit
        problems += check_specfit(b, base, docs, quick)                 # Plan 22: spec values and The Tab fit, no split words
        from smoke_csp import check_csp, check_fallback, check_live_map
        problems += check_csp(b, base, fbase, dbase, docs)              # Plan 23: no Content-Security-Policy violation on any page, in light and dark, and the quiz
        flagged, rows = spread(docs, ROOT)                               # Plan 20 section 4: how often each drink is recommended in 500 random runs
        problems += flagged
        print(f"quiz spread: {len(rows)} drinks recommended in 500 runs; the most often: " + ", ".join(f"{k} {v / 5:.1f}%" for k, v in rows[:3]))
        # old addresses open the right new page (Plan 18 section 6)
        page = b.page(1440, 900)
        expect = {"sake": ("list", "Sake"), "sake/junmai": ("list", "Junmai"), "drink/kirei-mannen-junmai-daiginjo-nama-genshu": ("drink", "Kirei Mannen"),
                  "producer/akabu-shuzo": ("producer", "Akabu Shuzo"), "makers?at=asia/east-asia/japan": ("makers", "The Makers"),
                  "makgeolli": ("list", "Makgeolli"), "beer": ("list", "Fermented"), "about": ("about", "About"), "new": ("list", "New arrivals"), "season": ("list", "In season"), "news": ("events", "Events")}
        for route, (pg, h1) in expect.items():
            page.goto(f"{base}/#/{route}", settle=True)
            wait_ready(page)
            got = page.eval("({ page: document.body.dataset.page, h1: (document.querySelector('h1') || {}).textContent || '' })")
            if got["page"] != pg or h1 not in got["h1"]:
                problems.append(f"old link #/{route} opened {got} (wanted {pg} and {h1})")
        page.close()
        # reduced motion: the marquee stands still and the whole list shows
        page = b.page(1440, 900, reduced_motion=True)
        page.goto(f"{base}/#/", settle=True)
        wait_ready(page)
        mq = page.eval(PAGE_JS)["marquees"]
        if mq:
            problems.append(f"reduced motion: still animating {mq}")
        page.close()
        # the bento fills any number of shelves
        page = b.page(1440, 900)
        page.goto(f"{base}/", settle=True)
        for row in page.eval(BENTO_JS, await_promise=True):
            if row["empty"] or not row["placedAll"]:
                problems.append(f"bento with {row['n']} shelves leaves {row['empty']} empty cells ({row})")
        page.close()
    problems += check_live_map(base, False, [])                         # Plan 23: the real map under the policy (software WebGL, needs the network)
    problems += check_fallback(base)                                     # and the three ways it falls back to the SVG map
    if shots:
        real_map_shots(base, routes, shots)
    srv.shutdown()
    fsrv.shutdown()
    dsrv.shutdown()
    return problems, count


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", default=str(ROOT / "docs"))
    ap.add_argument("--shots")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    problems, count = run(a.docs, Path(a.shots) if a.shots else None, a.quick)
    print(f"{count} page checks")
    for p in problems:
        print("  PROBLEM", p)
    print("all clear" if not problems else f"{len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
