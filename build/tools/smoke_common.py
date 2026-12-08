"""Shared pieces for the browser checks (smoke_brutal.py and smoke_map.py): a static server for docs/, and the page-ready helpers.

`wait_ready` waits on real signals (the router's body[data-ready] flag, fonts.ready, image decode(), running animations finishing), never on a
fixed time. `go` changes the route inside the page and waits for it; `load` opens a route in a fresh page load.
"""
from __future__ import annotations

import functools
import http.server
import json
import socketserver
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
SIZES = [(1440, 900), (1920, 1080), (375, 812), (390, 844)]


class Server:
    """docs/ on a local port, as GitHub Pages serves it. Uses the module's DOCS at the time it is entered."""

    def __enter__(self):
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def handle(self):
                try:
                    super().handle()
                except OSError:
                    pass

        class Quick(socketserver.ThreadingTCPServer):
            # The default listen backlog is 5; a page asking for dozens of images at once overflows it, at random.
            request_queue_size = 256
            allow_reuse_address = True
            daemon_threads = True

            def handle_error(self, request, client_address):
                pass

        self.httpd = Quick(("127.0.0.1", 0), functools.partial(Handler, directory=str(DOCS)))
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *a):
        self.httpd.shutdown()
        self.httpd.server_close()


WIDTH_WATCH = "window.__maxw = 0; addEventListener('DOMContentLoaded', () => { const t = () => { window.__maxw = Math.max(window.__maxw, innerWidth); requestAnimationFrame(t); }; t(); addEventListener('resize', () => { window.__maxw = Math.max(window.__maxw, innerWidth); }); });"

READY_JS = """(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  // every step has its own time limit and a name, so a hang is a clear failure within about 30s, never a transport timeout
  const step = async (name, ms, fn) => {
    const r = await Promise.race([Promise.resolve().then(fn).then(() => 'ok', (e) => 'threw ' + e), sleep(ms).then(() => 'timed out after ' + ms + 'ms')]);
    return r === 'ok' ? null : `step "${name}" ${r} (route ${location.hash}, ready=${document.body.dataset.ready || 'no'}, ${document.visibilityState}, ${document.querySelectorAll('.page').length} page(s) mounted)`;
  };
  const steps = [
    // 1. the app's own "route ready" flag: mounted, data and map in, fonts loaded, the move between pages finished
    ['route ready flag (body[data-ready])', 12000, async () => { while (document.body.dataset.ready !== '1') await sleep(25); }],
    // 2. fonts
    ['document.fonts.ready', 5000, () => document.fonts.ready],
    // 3. every image in or near the view decoded (lazy images far below the fold are not waited for)
    ['image decode()', 8000, () => Promise.all([...document.images].filter((i) => i.loading !== 'lazy' || i.getBoundingClientRect().top < innerHeight * 1.2).map((i) => i.decode().catch(() => {})))],
    // 4. only animations that are running: a paused or idle one never finishes
    ['running animations finishing', 4000, () => Promise.all(document.getAnimations().filter((a) => a.playState === 'running').map((a) => a.finished.catch(() => {})))],
    // 5. two drawn frames
    ['two animation frames', 2000, () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))],
  ];
  for (const [name, ms, fn] of steps) { const bad = await step(name, ms, fn); if (bad) return bad; }
  return 'ok';
})()"""

GO_JS = """(async (hash) => {
  const done = new Promise((resolve) => addEventListener('hashchange', resolve, { once: true }));
  location.hash = hash;
  await Promise.race([done, new Promise((r) => setTimeout(r, 4000))]);
})"""

def wait_ready(page):
    """Wait on real signals (route ready flag, fonts.ready, image decode(), finished animations), never on a fixed time."""
    r = page.eval(READY_JS, await_promise=True)
    if r != "ok":
        raise RuntimeError(r)


def go(page, hash_):
    """Change the route inside the page and wait until it is ready. The router clears the flag in its hashchange handler,
    which runs before ours, so the wait cannot see the old page's flag."""
    page.eval(f"{GO_JS}({json.dumps(hash_)})", await_promise=True)
    wait_ready(page)


def wait_for(page, js, timeout=15.0):
    """Wait for a condition inside the page (it is evaluated in the page, polling every animation frame)."""
    # the condition is written into the source (not eval()ed in the page), because the page's Content-Security-Policy refuses eval (Plan 23)
    return bool(page.eval("""(async (ms) => { const t0 = performance.now();
      while (performance.now() - t0 < ms) { if (%s) return true; await new Promise((r) => setTimeout(r, 20)); } return false; })(%d)""" % (js, int(timeout * 1000)), await_promise=True))


def load(page, base, route):
    if not getattr(page, "_watching", False):
        page.send("Page.addScriptToEvaluateOnNewDocument", source=WIDTH_WATCH)
        page._watching = True
    page.goto(f"{base}/{route}")
    wait_ready(page)

SETTLE_JS = """(async () => {
  const t0 = performance.now();
  while (performance.now() - t0 < 4000 && document.getAnimations().some((a) => a.playState === 'running')) await new Promise((r) => setTimeout(r, 30));
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  return true;
})()"""

def settle(page):
    page.eval(SETTLE_JS, await_promise=True)


def vclick(page, sel):
    ok = page.eval(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return false; e.click(); return true; }})()")
    if not ok:
        raise RuntimeError(f"nothing to press: {sel}")
    settle(page)

def wait_for(page, js, timeout=15.0):
    """Wait for a condition inside the page (it is evaluated in the page, polling every animation frame)."""
    # the condition is written into the source (not eval()ed in the page), because the page's Content-Security-Policy refuses eval (Plan 23)
    return bool(page.eval("""(async (ms) => { const t0 = performance.now();
      while (performance.now() - t0 < ms) { if (%s) return true; await new Promise((r) => setTimeout(r, 20)); } return false; })(%d)""" % (js, int(timeout * 1000)), await_promise=True))


def load(page, base, route):
    if not getattr(page, "_watching", False):
        page.send("Page.addScriptToEvaluateOnNewDocument", source=WIDTH_WATCH)
        page._watching = True
    page.goto(f"{base}/{route}")
    wait_ready(page)


def vclick(page, sel):
    ok = page.eval(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return false; e.click(); return true; }})()")
    if not ok:
        raise RuntimeError(f"nothing to press: {sel}")
    settle(page)
