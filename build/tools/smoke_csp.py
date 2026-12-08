"""Browser check for the Content-Security-Policy (Plan 23 section 3), also run from smoke_brutal.py.

    python build/tools/smoke_csp.py             run every part; exit 1 on any violation
    python build/tools/smoke_csp.py --measure   also print what each page asked for (hosts by kind, workers), to work out the policy

Every page of the site is opened in light and dark with a recorder that collects `securitypolicyviolation` events, and the console is read for
"Refused to ..." errors. Parts:
  pages     every page type (the real data, the approved-place and news fixtures, the draft pages) and the 404 page, in light and dark;
  quiz      the quiz played through to its result, light and dark;
  live map  the real MapLibre map (software WebGL) on the Makers and maker pages: it must really run (engine gl) and draw tiles and labels;
  fallback  ?map=svg, no WebGL and unreachable tiles each give the SVG map without a violation (the unreachable-tiles address is the test's own
            127.0.0.1:9, which the policy rightly refuses, so that one refusal is expected there);
  detector  an inline script added to a page, and a changed 404 script, are each refused: the check can see a violation.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

RECORD_JS = r"""
window.__csp = [];
document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(`${e.effectiveDirective}: blocked ${String(e.blockedURI).slice(0, 80)} (${String(e.sourceFile || '').split('/').pop()}:${e.lineNumber})`), true);
window.__workers = [];
(() => { const W = window.Worker; window.Worker = function (u, o) { window.__workers.push(String(u).slice(0, 40)); return new W(u, o); }; window.Worker.prototype = W.prototype; })();
"""
SCHEMES = ("light", "dark")
CSP_WORDS = re.compile(r"Content Security Policy|Refused to|violates the following", re.I)
EXPECTED = "http://127.0.0.1:9/planet"          # the tiles-unreachable test address (mapgl.js, maptest=tiles-down)


def _record(page):
    page.send("Page.addScriptToEvaluateOnNewDocument", source=RECORD_JS)


def found(page, allow=()):
    """Every policy violation on the page so far: the recorder's events and the console's refusals."""
    seen = list(page.eval("window.__csp || []") or []) + [m for m in page.logs if CSP_WORDS.search(m)]
    return [v for v in dict.fromkeys(seen) if not any(a in v for a in allow)]


def _ready(page, secs=12):
    from smoke_brutal import wait_ready
    wait_ready(page, secs)


def measure_report(b, label, out):
    """Hosts requested by kind since the last call (for --measure)."""
    kinds = {}
    for _sid, method, params in b._events:
        if method == "Network.requestWillBeSent":
            url = params["request"]["url"]
            m = re.match(r"(https?://[^/]+|blob:[^/]*|data:)", url)
            kinds.setdefault(params.get("type", "?"), set()).add(m.group(1) if m else url[:40])
    b._events.clear()
    out.append(f"-- {label}: " + "; ".join(f"{k}: {', '.join(sorted(v))}" for k, v in sorted(kinds.items())))


def check_pages(b, base, fbase, dbase, docs, measure, out):
    from smoke_brutal import fixture_routes, pick_routes
    problems = []
    routes = pick_routes(docs)
    froutes = fixture_routes(docs)
    for scheme in SCHEMES:
        page = b.page(1440, 900, scheme=scheme)
        _record(page)
        for name, route in {**routes, **{k: v for k, v in froutes.items()}}.items():
            host = fbase if name in froutes else base
            page.logs.clear()
            page.goto(f"{host}/#/{route}", settle=True)
            _ready(page)
            time.sleep(0.4)
            problems += [f"{name} {scheme}: {v}" for v in found(page)]
        page.logs.clear()
        page.goto(f"{dbase}/#/shops", settle=True)               # the draft pages
        _ready(page)
        problems += [f"shops (drafts) {scheme}: {v}" for v in found(page)]
        page.logs.clear()
        page.goto(f"{base}/404.html", settle=True)
        time.sleep(0.4)
        problems += [f"404 page {scheme}: {v}" for v in found(page)]
        if page.eval("document.querySelector('meta[http-equiv=\"Content-Security-Policy\"]') ? 1 : 0") != 1:
            problems.append(f"404 page {scheme}: no Content-Security-Policy tag")
        page.close()
        if measure:
            measure_report(b, f"pages {scheme}", out)
    return problems


def check_quiz_csp(b, base):
    from smoke_quiz import PLAY_JS
    problems = []
    for scheme in SCHEMES:
        for w, h in ((1440, 900), (390, 844)):
            page = b.page(w, h, mobile=w < 600, scheme=scheme)
            _record(page)
            page.logs.clear()
            page.goto(f"{base}/#/quiz", settle=True)
            _ready(page)
            r = page.eval(PLAY_JS, await_promise=True)
            if not r.get("hash"):
                problems.append(f"quiz {w}px {scheme}: the quiz did not reach a result ({r.get('notes')})")
            problems += [f"quiz {w}px {scheme}: {v}" for v in found(page)]
            page.close()
    return problems


def check_live_map(base, measure, out):
    """The real map needs WebGL (software here) and the OpenFreeMap tiles and fonts, so it needs the network: with no network it says so."""
    from cdp import Browser
    from smoke_common import wait_for
    problems = []
    with Browser(webgl=True) as bw:
        for scheme, (w, h) in [(sc, wh) for sc in SCHEMES for wh in ((1440, 900), (390, 844))]:      # the narrow map shows the attribution as an icon
            page = bw.page(w, h, mobile=w < 600, scheme=scheme)
            _record(page)
            for route, host in (("makers", "#mapbox"), ("makers?at=asia/east-asia/japan", "#mapbox"), ("producer/akabu-shuzo", "#locator")):
                page.logs.clear()
                page.goto(f"{base}/#/{route}", settle=True)
                _ready(page, 20)
                wait_for(page, f"(() => {{ const h = document.querySelector('{host}'); return !!h && (h.dataset.engine === 'svg' || !!h.querySelector('canvas')); }})()", 30)
                time.sleep(4.0)                                   # tiles, then the labels (glyphs) are fetched after the first draw
                state = page.eval(f"(() => {{ const h = document.querySelector('{host}');"
                                  " return { engine: h && h.dataset.engine, canvas: !!(h && h.querySelector('canvas')), svg: !!(h && h.querySelector('.mm-svg')) }; })()")
                tag = f"live map {route} {w}px {scheme}"
                if state["svg"] and not state["canvas"]:
                    problems.append(f"{tag}: the page fell back to the SVG map, so the real map was not tested (no network or no WebGL, or the policy blocked it): {found(page)}")
                problems += [f"{tag}: {v}" for v in found(page)]
                if measure:
                    out.append(f"   {tag}: workers {page.eval('window.__workers')}, state {state}")
            page.close()
            if measure:
                measure_report(bw, f"live map {scheme}", out)
    return problems


def check_fallback(base):
    from cdp import Browser
    from smoke_common import wait_for
    problems = []
    cases = [("?map=svg", True, "?map=svg", ()), ("", False, "WebGL off", ()), ("?maptest=tiles-down", True, "tiles unreachable", (EXPECTED,))]
    for q, webgl, name, allow in cases:
        with Browser(webgl=webgl) as b:
            for scheme in SCHEMES:
                page = b.page(1440, 900, scheme=scheme)
                _record(page)
                for route in ("makers", "producer/akabu-shuzo"):
                    page.logs.clear()
                    page.goto(f"{base}/{q}#/{route}", settle=True)
                    host = "#mapbox" if route == "makers" else "#locator"
                    ok = wait_for(page, f"(() => {{ const h = document.querySelector('{host}'); return !!h && !!h.querySelector('.mm-svg'); }})()", 30)
                    time.sleep(0.5)
                    if not ok:
                        problems.append(f"fallback ({name}) {route} {scheme}: the SVG map never appeared")
                    problems += [f"fallback ({name}) {route} {scheme}: {v}" for v in found(page, allow)]
                page.close()
    return problems


def check_detector(b, docs):
    """The check must be able to see a violation: a page with an extra inline script, and a 404 page whose script was changed, are refused."""
    from smoke_brutal import serve
    problems = []
    index = (docs / "index.html").read_text(encoding="utf-8")
    nf = (docs / "404.html").read_text(encoding="utf-8")
    bad_index = index.replace("</body>", "<script>window.__pwned = 1;</script></body>", 1)
    bad_404 = nf.replace("var first =", "var first0 = 0; var first =", 1)
    if bad_index == index or bad_404 == nf:
        return ["detector: could not build the tampered pages"]
    srv, base = serve(docs, {"/index.html": bad_index, "/404.html": bad_404})
    try:
        for path, label in (("index.html", "an inline script added to index.html"), ("404.html", "a changed 404.html script")):
            page = b.page(1440, 900)
            _record(page)
            page.logs.clear()
            page.goto(f"{base}/{path}", settle=True)
            time.sleep(0.8)
            if not found(page) and path == "index.html":
                problems.append(f"detector: {label} was not refused")
            if path == "index.html" and page.eval("window.__pwned") == 1:
                problems.append("detector: the added inline script ran")
            if path == "404.html" and not found(page):
                problems.append(f"detector: {label} was not refused")
            page.close()
    finally:
        srv.shutdown()
    return problems


def check_csp(b, base, fbase, dbase, docs, measure=False, out=None):
    """Everything except the live map and the fallbacks (they need browsers of their own)."""
    out = out if out is not None else []
    problems = check_pages(b, base, fbase, dbase, docs, measure, out)
    problems += check_quiz_csp(b, base)
    problems += check_detector(b, docs)
    return problems


def main():
    from cdp import Browser
    from smoke_brutal import draft_overrides, fixture_overrides, serve
    docs = Path(__file__).resolve().parents[2] / "docs"
    measure = "--measure" in sys.argv
    out: list = []
    srv, base = serve(docs)
    fsrv, fbase = serve(docs, fixture_overrides(docs))
    dsrv, dbase = serve(docs, draft_overrides(docs))
    problems: list = []
    with Browser() as b:
        problems += check_csp(b, base, fbase, dbase, docs, measure, out)
    problems += check_live_map(base, measure, out)
    problems += check_fallback(base)
    for line in out:
        print(line)
    for p in problems:
        print("PROBLEM:", p)
    print("CSP check:", "FAILED" if problems else "ok")
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    sys.exit(main())
