"""Browser checks for the pin maps (Plan 14 sections 5 and 6, Plan 17 sections 8 to 10), and the screenshots into reports/plan17/.

    python build/tools/smoke_map.py                 every size, real map and ?map=svg, then the fallbacks; exit 1 on any problem
    python build/tools/smoke_map.py --shots [DIR]   also save the screenshots (default Ship/reports/plan17)
    python build/tools/smoke_map.py --only real|svg|fallback     one part only

The run is in three parts (Plan 17 section 9):
  real      headless Edge with software WebGL (SwiftShader), the real MapLibre map at every size, with the same walk as before plus
            the real-map checks (frames, attribution, hatch layer, cooperative gestures, the reset button);
  svg       the same walk with ?map=svg in the address: today's SVG map, unchanged;
  fallback  no WebGL at all, and tiles that cannot be reached (?maptest=tiles-down): the page must fall back to the SVG map by itself.
If a machine cannot run WebGL even with the flags, the real part notices (the page falls back) and fails with that said plainly.

"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from smoke_common import SIZES as _SIZES, load, settle, wait_for, wait_ready, go as _go  # noqa: E402

SHIP = Path(__file__).resolve().parents[2]
QUERY = ""            # "?map=svg" while the svg part runs: it stays in the address, the route changes are in the hash
SIZES = _SIZES + [(745, 527)]          # and the narrow desktop pane the designer previews in (Plan 14 section 13.4)

MAP_STATE = r"""(() => {
  const host = document.querySelector('#mapbox');
  if (!host) return null;
  const hr = host.getBoundingClientRect();
  const pins = [...host.querySelectorAll('.mm-pin')].map((p) => {
    const h = p.querySelector('.pin-head').getBoundingClientRect();
    const b = p.getBoundingClientRect();
    return { id: p.dataset.id, kind: p.className.replace('mm-pin', '').trim(), head: [h.left, h.top, h.right, h.bottom], w: b.width, h: b.height, tag: p.tagName, label: p.getAttribute('aria-label') };
  });
  const overlaps = [];
  for (let i = 0; i < pins.length; i++) for (let j = i + 1; j < pins.length; j++) {
    const a = pins[i].head, b = pins[j].head;
    if (a[0] < b[2] - 0.5 && a[2] > b[0] + 0.5 && a[1] < b[3] - 0.5 && a[3] > b[1] + 0.5) overlaps.push(pins[i].id + ' / ' + pins[j].id);
  }
  // name tags that are always showing must keep clear of each other and of every other pin's head (Plan 14 section 11.4)
  const tags = [...host.querySelectorAll('.pin-tag.always')].map((t) => ({ id: t.closest('.mm-pin').dataset.id, r: t.getBoundingClientRect() }));
  for (let i = 0; i < tags.length; i++) {
    for (let j = i + 1; j < tags.length; j++) {
      const a = tags[i].r, b = tags[j].r;
      if (a.left < b.right - 0.5 && a.right > b.left + 0.5 && a.top < b.bottom - 0.5 && a.bottom > b.top + 0.5) overlaps.push('tag ' + tags[i].id + ' / tag ' + tags[j].id);
    }
    for (const p of pins) {
      if (p.id === tags[i].id) continue;
      const a = tags[i].r, h = p.head;
      if (a.left < h[2] - 0.5 && a.right > h[0] + 0.5 && a.top < h[3] - 0.5 && a.bottom > h[1] + 0.5) overlaps.push('tag ' + tags[i].id + ' / head ' + p.id);
    }
    const hr2 = host.getBoundingClientRect(), a = tags[i].r;
    if (a.left < hr2.left - 0.5 || a.right > hr2.right + 0.5) overlaps.push('tag ' + tags[i].id + ' leaves the map');
  }
  // every group pin keeps a visible name tag, inside the map (Plan 17 review); the overlaps above already keep it clear of other tags and heads
  for (const g of host.querySelectorAll('.mm-pin.group')) {
    const t = g.querySelector('.pin-tag');
    const r = t && t.getBoundingClientRect();
    if (!t || !t.classList.contains('always') || getComputedStyle(t).opacity !== '1' || r.width < 10 || r.left < hr.left - 0.5 || r.right > hr.right + 0.5 || r.top < hr.top - 0.5 || r.bottom > hr.bottom + 0.5) overlaps.push('group pin ' + g.dataset.id + ' has no visible tag');
  }
  // the real map's credit (a line, or a small button) is never under a pin head or a name tag
  const cr = host.querySelector('.mm-attrib');
  if (cr) { const a = cr.getBoundingClientRect(); const hit = (q) => a.left < q.right - 0.5 && a.right > q.left + 0.5 && a.top < q.bottom - 0.5 && a.bottom > q.top + 0.5;
    for (const p of pins) if (hit({ left: p.head[0], top: p.head[1], right: p.head[2], bottom: p.head[3] })) overlaps.push('credit / head ' + p.id);
    for (const t of tags) if (hit(t.r)) overlaps.push('credit / tag ' + t.id); }
  const small = pins.filter((p) => p.w < 43.5 || p.h < 43.5 || p.tag !== 'BUTTON').map((p) => p.id);
  const outside = pins.filter((p) => p.head[0] < hr.left - 0.5 || p.head[2] > hr.right + 0.5 || p.head[1] < hr.top - 0.5 || p.head[3] > hr.bottom + 0.5).map((p) => p.id);
  const mb = document.querySelector('.map-board').getBoundingClientRect();
  return {
    pins, overlaps, small, outside, at: host.dataset.at, level: host.dataset.level, kind: host.dataset.kind,
    info: document.querySelector('#map-info').textContent, crumbs: [...document.querySelectorAll('#mm-crumbs li')].map((l) => l.textContent.trim()),
    count: document.querySelector('#mcount').textContent, tiles: document.querySelectorAll('#mlist .maker-row').length, hash: location.hash,
    chip: document.querySelector('#region-chip')?.textContent.trim() || '', back: !document.querySelector('#mm-back').disabled,
    sign: (() => { const g = document.querySelector('.mm-sign'); if (!g) return null; g.getAnimations().forEach((x) => x.finish()); const r = g.getBoundingClientRect(); const pin = [...host.querySelectorAll('.pin-head, .pin-tag.always')].some((e) => { const q = e.getBoundingClientRect(); return q.left < r.right && q.right > r.left && q.top < r.bottom && q.bottom > r.top; });
      return { shown: !g.hidden, words: [...g.querySelectorAll('small, b')].map((e) => e.textContent), hitsPin: pin, right: g.classList.contains('right'), inside: r.left >= hr.left - 1 && r.right <= hr.right + 1 && r.top >= hr.top - 1, font: Math.min(...[...g.querySelectorAll('small, b')].map((e) => parseFloat(getComputedStyle(e).fontSize))), width: r.width }; })(),
    engine: host.dataset.engine || '',
    shape: (() => { if (host._stage && host._stage.gl) return host._stage.shapeInfo(); const all = [...host.querySelectorAll('.g-country path')]; if (!all.length) return null; const sel = all.filter((p) => p.classList.contains('sel')); const use = sel.length ? sel : all.filter((p) => !['okinawa', 'alaska', 'hawaii'].includes(p.dataset.id));
      let l = 1e9, t = 1e9, r = -1e9, b = -1e9; for (const p of use) { const q = p.getBoundingClientRect(); l = Math.min(l, q.left); t = Math.min(t, q.top); r = Math.max(r, q.right); b = Math.max(b, q.bottom); }
      const strokes = all.map((p) => { const cs = getComputedStyle(p); return [parseFloat(cs.strokeWidth), parseFloat((cs.stroke.match(/[\d.]+\)$/) || ['1)'])[0])]; });
      return { paths: all.length, selN: sel.length, padL: (l - hr.left) / hr.width, padR: (hr.right - r) / hr.width, padT: (t - hr.top) / hr.height, padB: (hr.bottom - b) / hr.height, minStroke: Math.min(...strokes.map((s) => s[0])), minAlpha: Math.min(...strokes.map((s) => s[1])), hatched: all.filter((p) => /url/.test(p.style.fill)).length }; })(),
    crumbRight: document.querySelector('#mm-crumbs').getBoundingClientRect().right, crumbClipped: (() => { const o = document.querySelector('#mm-crumbs'); return o.scrollWidth > o.clientWidth + 1; })(), menuLeft: document.querySelector('.mm-bar').getBoundingClientRect().right, crumbText: document.querySelector('#mm-crumbs').textContent,
    crumbH: document.querySelector('.mm-bar').getBoundingClientRect().height, more: !!document.querySelector('#mm-more'),
    boardVh: mb.height / innerHeight, sideways: document.documentElement.scrollWidth > innerWidth + 1,
    card: !document.querySelector('#mm-card').hidden, legend: [...document.querySelectorAll('.mm-key')].map((k) => k.textContent.trim()),
    country: document.querySelector('#mcountry').value, q: document.querySelector('#mq').value,
  };
})()"""

CAPITALS = set()          # maker keys whose province has a capital in the map data, filled by run()


def go(page, route):
    """smoke_common.go, with one retry: a headless tab now and then goes a few seconds without an animation frame."""
    try:
        _go(page, route)
    except RuntimeError as e:
        if "animation frames" not in str(e):
            raise
        page.send("Page.bringToFront")
        _go(page, route)


READY = "(() => { const h = document.querySelector('#mapbox'); return !!h && h.dataset.ready === '1' && h.dataset.moving !== '1'; })()"


def state(page):
    wait_for(page, READY, 20)
    return page.eval(MAP_STATE)


def open_at(page, at, extra=""):
    go(page, f"#/makers?at={at}{extra}" if at else f"#/makers{('?' + extra.lstrip('&')) if extra else ''}")
    wait_for(page, READY, 20)
    return page.eval(MAP_STATE)


def click(page, sel):
    ok = page.eval(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return false; e.click(); return true; }})()")
    if not ok:
        raise RuntimeError(f"nothing to press: {sel}")
    wait_for(page, "document.querySelector('#mapbox').dataset.ready === '0' || true", 1)
    page.eval("new Promise(r => setTimeout(r, 40))", await_promise=True)
    wait_for(page, READY, 20)


def esc(page):
    page.eval("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true, cancelable: true}))")
    page.eval("new Promise(r => setTimeout(r, 40))", await_promise=True)
    wait_for(page, READY, 20)


TREE_JS = r"""(async () => {
  const t = await import('./assets/js/maptree.js');
  const prods = await (await fetch('data/producers.json')).json();
  const root = t.buildTree(prods);
  const out = { problems: [], states: [], world: root.children.map((c) => [c.name, c.producers.length]) };
  const seen = new Set();
  for (const { node, view } of t.walk(root)) {
    const n = node.producers.length;
    const label = node.path || 'world';
    seen.add(label);
    if (n < t.MIN_GROUP && view.kind !== 'makers') out.problems.push(label + ': fewer than 10 makers but it breaks down');
    if (view.kind === 'groups') {
      if (view.groups.length < 2) out.problems.push(label + ': one child was not skipped');
      const sum = view.groups.reduce((a, g) => a + g.producers.length, 0) + view.makers.length;
      if (sum !== view.node.producers.length) out.problems.push(label + ': the groups add up to ' + sum + ', not ' + view.node.producers.length);
      if (view.node.producers.length < t.MIN_GROUP) out.problems.push(label + ': groups for fewer than 10 makers');
    } else {
      if (view.makers.length !== view.node.producers.length) out.problems.push(label + ': makers view misses makers');
    }
    out.states.push({ path: node.path, name: node.name, n, kind: view.kind, groups: view.kind === 'groups' ? view.groups.map((g) => [g.name, g.producers.length]) : [] });
  }
  const pins = prods.filter((p) => p.lat != null).length;
  if (root.producers.length !== pins) out.problems.push('the tree holds ' + root.producers.length + ' makers, ' + pins + ' have pins');
  out.total = prods.length;
  return out;
})()"""


def tree_checks(page, tag):
    r = page.eval(TREE_JS, await_promise=True)
    return [f"{tag}: tree: {m}" for m in r["problems"]], r


FRAMED = [("asia/east-asia/japan", "Japan", ["Japan"]), ("asia/east-asia/japan/tohoku", "Tohoku", ["Japan", "Tohoku"]), ("asia/east-asia/japan/kanto", "Kanto", ["Japan", "Kanto"]),
          ("asia/east-asia/japan/tohoku/iwate", "Iwate", ["Japan", "Iwate"]), ("asia/east-asia/japan/kanto/tokyo", "Tokyo", ["Japan", "Tokyo"]),
          ("asia/east-asia/south-korea", "South Korea", ["South Korea"]), ("europe/europe/france", "France", ["France"]), ("asia/southeast-asia/singapore", "Singapore", ["Singapore"])]


def frame_checks(page, tag):
    """Plan 14 section 13.4: the chosen shape is whole, centred and padded; every province outline is drawn and visible from the
    country level down; the place sign says the right words and never covers a pin; no sign above the country level."""
    probs = []
    for at, name, words in FRAMED:
        s = open_at(page, at)
        sh = s["shape"]
        if not sh:
            probs.append(f"{tag} {name}: no province outlines drawn")
            continue
        pads = [sh["padL"], sh["padR"], sh["padT"], sh["padB"]]
        if min(pads) < 0.05 - 1e-3:
            probs.append(f"{tag} {name}: the shape has {min(pads) * 100:.1f}% padding on its tightest side (at least 5%): {[round(p, 3) for p in pads]}")
        if abs(sh["padL"] - sh["padR"]) > 0.03 and abs(sh["padT"] - sh["padB"]) > 0.03:
            probs.append(f"{tag} {name}: the shape is off-centre both ways: {[round(p, 3) for p in pads]}")
        if sh["paths"] < 1 or sh["minStroke"] < 1 or sh["minAlpha"] < 0.35:
            probs.append(f"{tag} {name}: province outlines are too faint (width {sh['minStroke']}, alpha {sh['minAlpha']})")
        if name not in ("Singapore", "Tokyo") and sh["hatched"] < 1:
            probs.append(f"{tag} {name}: no province with makers is hatched")
        sg = s["sign"]
        if not sg or not sg["shown"] or [w.lower() for w in sg["words"]] != [w.lower() for w in words]:
            probs.append(f"{tag} {name}: the place sign reads {sg and sg['words']}, expected {words}")
        elif sg["hitsPin"] or not sg["inside"]:
            probs.append(f"{tag} {name}: the place sign covers a pin (hit {sg['hitsPin']}) or leaves the map (inside {sg['inside']}, right {sg['right']}, width {sg['width']:.0f})")
        elif sg["font"] < 13 - 1e-6:
            probs.append(f"{tag} {name}: the place sign lettering is {sg['font']}px (13px at least)")
    for at in ("", "asia", "asia/east-asia", "europe"):
        s = open_at(page, at)
        if s["sign"] and s["sign"]["shown"]:
            probs.append(f"{tag}: a place sign shows at '{at or 'World'}'")
    return probs


def pin_problems(s, label):
    out = []
    if s["overlaps"]:
        out.append(f"{label}: pin heads overlap: {s['overlaps'][:3]}")
    if s["small"]:
        out.append(f"{label}: pins under 44px or not buttons: {s['small'][:3]}")
    if s["outside"]:
        out.append(f"{label}: pin heads outside the map: {s['outside'][:3]}")
    if s["sideways"]:
        out.append(f"{label}: sideways scroll")
    return out


WHOLE_JS = r"""(async () => {
  // Plan 14 section 13.2: a continent or region that opens straight to maker pins frames the whole outline of each pinned country
  // (far outliers left out, as makemaps and the country level do): every province box lies inside the map, every pin too.
  const host = document.querySelector('#mapbox');
  const st = host._stage;                                       // the same for both maps: stage.toPx gives a point's place in the stage
  if (!st) return { problems: ['no stage'] };
  const hr = host.getBoundingClientRect();
  const prods = await (await fetch('data/producers.json')).json();
  // the makers of the place shown (group pins or maker pins alike): their countries are framed whole
  const sl = (t) => String(t || '').toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const [c0, r0] = (host.dataset.at || '').split('/');
  const held = prods.filter((p) => p.lat != null && p.cid && (!c0 || sl(p.cont) === c0) && (!r0 || sl(p.reg) === r0));
  const SKIP = { usa: ['alaska', 'hawaii'], japan: ['okinawa'] };
  const problems = [];
  for (const cid of new Set(held.map((p) => p.cid).filter(Boolean))) {
    let doc;
    try { doc = await (await fetch(`assets/maps/${cid}.json`)).json(); } catch { continue; }
    const have = new Set(held.filter((p) => p.cid === cid).map((p) => p.prov));
    for (const pv of doc.provinces) {
      if ((SKIP[cid] || []).includes(pv.id) && !have.has(pv.id)) continue;
      const [x0, y0, x1, y1] = pv.bb;
      const [ax, ay] = st.toPx([x0, y0]), [bx, by] = st.toPx([x1, y1]);
      const l = Math.min(ax, bx) + hr.left, r = Math.max(ax, bx) + hr.left, t = Math.min(ay, by) + hr.top, b = Math.max(ay, by) + hr.top;
      if (l < hr.left - 1 || r > hr.right + 1 || t < hr.top - 1 || b > hr.bottom + 1) problems.push(`${cid}/${pv.id} is cut off by the frame`);
    }
  }
  for (const p of host.querySelectorAll('.mm-pin')) {
    const q = p.querySelector('.pin-head').getBoundingClientRect();
    if (q.left < hr.left - 1 || q.right > hr.right + 1 || q.top < hr.top - 1 || q.bottom > hr.bottom + 1) problems.push(`pin ${p.dataset.id} leaves the frame`);
  }
  return { problems, countries: [...new Set(held.map((p) => p.cid))] };
})()"""

WHOLE_LEVELS = ["oceania", "europe", "asia", "asia/southeast-asia", "asia/east-asia", "north-america", "south-america"]


def whole_country_checks(page, tag):
    """At every continent or region that opens straight to maker pins, each pinned country is framed whole."""
    probs = []
    for at in WHOLE_LEVELS:
        s = open_at(page, at)
        if s is None or s["level"] not in ("continent", "region"):
            continue                                       # group pins too (Plan 17 review): every country that holds one is whole
        r = page.eval(WHOLE_JS, await_promise=True)
        probs += [f"{tag} {at}: {m}" for m in r["problems"]]
    return probs


def map_checks(page, base, tag, full=True):
    """The Makers map: World to a prefecture and back up, the two rules, no overlaps at any level, map and list together."""
    probs = []
    w, h = page.w, page.h
    phone = w < 768
    load(page, base, f"{QUERY}#/makers")
    s = state(page)
    if s is None:
        return [f"{tag}: the Makers page has no map"]
    probs += pin_problems(s, f"{tag} World")
    ids = sorted(p["id"] for p in s["pins"])
    if ids != ["g:asia", "g:europe", "g:north-america", "g:oceania", "g:south-america"]:
        probs.append(f"{tag} World shows pins {ids}")
    if s["crumbs"] != ["World"] or not s["info"].startswith("Everywhere: "):
        probs.append(f"{tag} World: crumbs {s['crumbs']}, info '{s['info']}'")
    if phone and s["boardVh"] > 0.55 + 1e-3:
        probs.append(f"{tag}: the map board is {s['boardVh'] * 100:.0f}% of the screen height (at most 55%)")
    # down: Asia, East Asia, Japan, Tohoku, Iwate
    steps = [("g:asia", "asia", ["g:asia/east-asia", "g:asia/southeast-asia"], "Asia"),
             ("g:asia/east-asia", "asia/east-asia", ["g:asia/east-asia/japan", "g:asia/east-asia/south-korea", "g:asia/east-asia/taiwan"], "East Asia"),
             ("g:asia/east-asia/japan", "asia/east-asia/japan", None, "Japan"),
             ("g:asia/east-asia/japan/tohoku", "asia/east-asia/japan/tohoku", None, "Tohoku")]
    for pid, at, want, name in steps:
        click(page, f'.mm-pin[data-id="{pid}"]')
        s = state(page)
        if s["at"] != at:
            probs.append(f"{tag}: pressing {pid} gave place '{s['at']}'")
            break
        probs += pin_problems(s, f"{tag} {name}")
        got = sorted(p["id"] for p in s["pins"])
        if want and got != sorted(want):
            probs.append(f"{tag} {name}: pins {got}, expected {sorted(want)}")
        if f"at={at}" not in s["hash"]:
            probs.append(f"{tag} {name}: the address is {s['hash']}")
        if s["tiles"] != int(s["count"].split()[0]) or not s["info"].split(": ")[1].startswith(s["count"]):
            probs.append(f"{tag} {name}: list shows {s['tiles']} tiles, count '{s['count']}', info '{s['info']}'")
        if name == "Japan":
            names = sorted(p["label"].split(",")[0] for p in s["pins"])
            if names != sorted(["Hokkaido", "Tohoku", "Kanto", "Chubu", "Kansai", "Chugoku", "Shikoku", "Kyushu"]):
                probs.append(f"{tag} Japan: pins {names}")
        if name == "Tohoku":
            if not all(p["id"].startswith("g:") for p in s["pins"]) or len(s["pins"]) != 6:
                probs.append(f"{tag} Tohoku: {len(s['pins'])} pins, expected 6 prefecture pins")
            if "Tohoku" not in s["chip"] or not s["info"].startswith("Tohoku: "):
                probs.append(f"{tag} Tohoku: chip '{s['chip']}', info '{s['info']}'")
    click(page, '.mm-pin[data-id="g:asia/east-asia/japan/tohoku/iwate"]')
    s = state(page)
    probs += pin_problems(s, f"{tag} Iwate")
    if s["kind"] != "makers" or not s["pins"] or not all(p["id"].startswith(("m:", "stack:")) for p in s["pins"]):
        probs.append(f"{tag} Iwate: expected maker pins, got {[p['id'] for p in s['pins']][:4]}")
    # a maker card
    mk = next((p for p in s["pins"] if p["id"].startswith("m:")), None)
    if mk is None:                                          # a stack: spread it, then pick one
        stack = s["pins"][0]["id"]
        click(page, f'.mm-pin[data-id="{stack}"]')
        s2 = state(page)
        probs += pin_problems(s2, f"{tag} fanned stack")
        mk = next((p for p in s2["pins"] if p["id"].startswith("m:")), None)
    if mk:
        click(page, f'.mm-pin[data-id="{mk["id"]}"]')
        s3 = state(page)
        card = page.eval("(() => { const c = document.querySelector('#mm-card'); const a = c.querySelector('a'); const r = c.getBoundingClientRect(); const h = document.querySelector('#mapbox').getBoundingClientRect(); return { hidden: c.hidden, text: c.textContent, href: a && a.getAttribute('href'), inside: r.left >= h.left - 1 && r.right <= h.right + 1 && r.top >= h.top - 1 && r.bottom <= h.bottom + 1 }; })()")
        if card["hidden"] or not card["href"] or not card["href"].startswith("#/producer/") or "Open maker" not in card["text"] or not card["inside"]:
            probs.append(f"{tag}: maker card {card}")
        if s3["info"] != s["info"]:
            probs.append(f"{tag}: the info line changed on a maker card")
        esc(page)
        if state(page)["card"]:
            probs.append(f"{tag}: Esc did not close the maker card")
    if w < 500:                                             # one line: Back, then "... > Japan > Tohoku" (Plan 14 section 11.3)
        s5 = open_at(page, "asia/east-asia/japan/tohoku/iwate")
        if s5["crumbH"] > 56 or not s5["more"]:
            probs.append(f"{tag}: the phone breadcrumb is {s5['crumbH']:.0f}px tall (more button: {s5['more']})")
        page.eval("document.querySelector('#mm-more').click()")
        menu = page.eval("[...document.querySelectorAll('#mm-menu li')].map(l => l.textContent.trim())")
        if menu != ["World", "Asia", "East Asia", "Japan", "Tohoku", "Iwate"]:
            probs.append(f"{tag}: the breadcrumb menu lists {menu}")
        page.eval("document.querySelector('#mm-menu .mm-crumb[data-at=\"asia\"]').click()")
        wait_for(page, READY, 20)
        if state(page)["at"] != "asia":
            probs.append(f"{tag}: the breadcrumb menu did not go to Asia")
        open_at(page, "asia/east-asia/japan/tohoku/iwate")
    # up: Esc goes up a level, Back too, the breadcrumb jumps
    esc(page)
    s = state(page)
    if s["at"] != "asia/east-asia/japan/tohoku":
        probs.append(f"{tag}: Esc from Iwate gave '{s['at']}'")
    click(page, "#mm-back")
    s = state(page)
    if s["at"] != "asia/east-asia/japan":
        probs.append(f"{tag}: Back from Tohoku gave '{s['at']}'")
    click(page, '.mm-crumb[data-at="asia"]')
    s = state(page)
    if s["at"] != "asia" or s["crumbs"] != ["World", "Asia"]:
        probs.append(f"{tag}: the breadcrumb jump gave '{s['at']}' {s['crumbs']}")
    click(page, '.mm-crumb[data-at=""]')
    s = state(page)
    if s["at"] != "" or s["back"]:
        probs.append(f"{tag}: back to the World gave '{s['at']}'")
    probs += whole_country_checks(page, tag)
    if not full:
        return probs
    probs += frame_checks(page, tag)
    # the whole tree: the two rules, and no pin heads overlapping anywhere
    p2, tree = tree_checks(page, tag)
    probs += p2
    for st in tree["states"]:
        s = open_at(page, st["path"])
        probs += pin_problems(s, f"{tag} {st['path'] or 'World'}")
        if phone and (s['crumbClipped'] or s['crumbRight'] > s['menuLeft'] + 1):
            probs.append(f"{tag} {st['path'] or 'World'}: the breadcrumb '{s['crumbText']}' runs under the Menu button (ends {s['crumbRight']:.0f}, Menu starts {s['menuLeft']:.0f}) or is clipped")
        if st["kind"] == "groups" and not all(p["id"].startswith("g:") or p["id"].startswith("m:") for p in s["pins"]):
            probs.append(f"{tag} {st['path']}: group view shows {[p['id'] for p in s['pins']][:3]}")
        if st["kind"] == "makers" and s["pins"] and any(p["id"].startswith("g:") for p in s["pins"]):
            probs.append(f"{tag} {st['path']}: makers view shows group pins")
        if st["kind"] == "groups" and sorted(p["label"].split(",")[0] for p in s["pins"] if p["id"].startswith("g:")) != sorted(g[0] for g in st["groups"]):
            probs.append(f"{tag} {st['path']}: pins do not match the groups {st['groups']}")
    # map and list together
    s = open_at(page, "asia/east-asia/japan/tohoku")
    if s["count"] != "37 makers" and not s["count"].endswith(" makers"):
        probs.append(f"{tag}: count '{s['count']}'")
    page.eval("(() => { const q = document.querySelector('#mq'); q.value = 'akabu'; q.dispatchEvent(new Event('input', { bubbles: true })); })()")
    page.eval("new Promise(r => setTimeout(r, 400))", await_promise=True)
    s = state(page)
    if s["tiles"] != 1 or s["count"] != "1 maker" or not s["info"].split(": ")[1].startswith("1 maker") or s["crumbs"][-1] != "Iwate":
        probs.append(f"{tag}: search 'akabu': tiles {s['tiles']}, count '{s['count']}', info '{s['info']}', crumbs {s['crumbs']}")
    probs += pin_problems(s, f"{tag} search")
    page.eval("(() => { const q = document.querySelector('#mq'); q.value = ''; q.dispatchEvent(new Event('input', { bubbles: true })); })()")
    page.eval("new Promise(r => setTimeout(r, 400))", await_promise=True)
    s = state(page)
    if s["at"] != "asia/east-asia/japan/tohoku" or s["crumbs"][-1] != "Tohoku":
        probs.append(f"{tag}: clearing the search left place '{s['at']}' {s['crumbs']}")
    page.eval("(() => { const c = document.querySelector('#mcountry'); c.value = 'south-korea'; c.dispatchEvent(new Event('change', { bubbles: true })); })()")
    s = state(page)
    if s["at"] != "asia/east-asia/south-korea" or s["country"] != "south-korea" or s["tiles"] != 9:
        probs.append(f"{tag}: choosing South Korea: place '{s['at']}', {s['tiles']} makers")
    for old, want_at, want_n in (("country=japan", "asia/east-asia/japan", None), ("region=iwate", "asia/east-asia/japan/tohoku/iwate", None), ("country=south-korea", "asia/east-asia/south-korea", 9)):
        go(page, f"#/makers?{old}")
        s = state(page)
        if s["at"] != want_at or (want_n and s["tiles"] != want_n):
            probs.append(f"{tag}: old link ?{old} gave place '{s['at']}' with {s['tiles']} makers")
    return probs


MARKS_JS = r"""(async () => {
  const M = await import('./assets/js/map.js');
  const prods = (await (await fetch('data/producers.json')).json()).filter((p) => p.cid && p.lat != null && p.prov);
  const loc = document.querySelector('#locator');
  const parent = loc.parentElement;
  const calls = [];
  const orig = M.MapStage.prototype.toPx;
  M.MapStage.prototype.toPx = function (pt) { const r = orig.call(this, pt); calls.push([pt[0], pt[1], r[0], r[1]]); return r; };
  const out = [];
  let drawn = prods.length;
  const maxCap = { d: 0, key: '' };
  const cache = {};
  for (const p of prods) {
    const div = document.createElement('div');
    div.className = loc.className; div.id = 'tmp-loc';
    parent.appendChild(div);
    calls.length = 0;
    let ok = false;
    try { ok = await M.drawProvinceMap(div, { p }); } catch (e) { ok = false; }
    if (!ok) { div.remove(); drawn--; continue; }
    const data = cache[p.cid] || (cache[p.cid] = await M.loadCountry(p.cid));
    const places = (data.places || []).filter((x) => x.p === p.prov);
    const svg = div.querySelector('.mm-labels');
    const pinG = div.querySelector('.mm-maker-pin');
    const pinHead = pinG.querySelector('.pin-head') ? pinG.querySelector('.pin-head').getBoundingClientRect() : pinG.getBoundingClientRect();
    const sr = svg.getBoundingClientRect();
    const pin = calls[0];                                   // the pin's own place
    const marks = [];
    const kids = [...svg.children].filter((e) => e.classList && (e.classList.contains('mm-star') || e.classList.contains('mm-town') || e.classList.contains('mm-name')));
    for (let i = 0; i < kids.length; i++) {
      const k = kids[i];
      if (k.classList.contains('mm-name')) continue;
      const name = kids[i + 1] && kids[i + 1].classList.contains('mm-name') ? kids[i + 1] : null;
      const nm = name ? name.textContent : '';
      const pl = places.find((x) => x.n === nm);
      const proj = pl ? calls.find((c) => c[0] === pl.x && c[1] === pl.y) : null;
      let mx, my, box;
      if (k.classList.contains('mm-town')) { mx = +k.getAttribute('cx'); my = +k.getAttribute('cy'); box = [mx - 3.2, my - 3.2, mx + 3.2, my + 3.2]; }
      else { mx = +k.getAttribute('x'); my = +k.getAttribute('y') - 5; const b = k.getBBox(); box = [b.x, b.y, b.x + b.width, b.y + b.height]; }
      const nb = name ? name.getBBox() : null;
      marks.push({ kind: k.classList.contains('mm-star') ? 'cap' : 'town', nm, mx, my, box, nbox: nb ? [nb.x, nb.y, nb.x + nb.width, nb.y + nb.height] : null, proj: proj ? [proj[2], proj[3]] : null });
    }
    const ph = [pinHead.left - sr.left, pinHead.top - sr.top, pinHead.right - sr.left, pinHead.bottom - sr.top];
    const under = (m) => { const r = m.kind === 'cap' ? 8.5 : 3.5; return m.proj && m.proj[0] + r > ph[0] - 3 && m.proj[0] - r < ph[2] + 3 && m.proj[1] + r > ph[1] - 3 && m.proj[1] - r < ph[3] + 3; };   // a mark the pin's head would hide is marked beside the pin too
    const near = (m) => m.proj && pin && (Math.hypot(m.proj[0] - pin[2], m.proj[1] - pin[3]) < 16 || under(m));
    const hit = (a, b) => a && b && a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];
    let moved = 0, worstMove = 0, covers = 0, nameOverlap = 0, nameOnPin = 0, worstName = '';
    const detail = [];
    marks.forEach((m, i) => {
      if (m.proj) {                                       // a town never leaves its place; only a capital under the pin moves, by the smallest step that clears it
        const d = Math.hypot(m.mx - m.proj[0], m.my - m.proj[1]);
        const free = m.kind === 'cap' && near(m);
        if (free && d > maxCap.d) { maxCap.d = d; maxCap.key = p.key; }
        if (d > 1 && (!free || d > 32)) { moved++; if (d > worstMove) { worstMove = d; worstName = m.nm; } detail.push(`${m.nm} moved ${d.toFixed(0)}px`); }
      }
      marks.forEach((o, j) => { if (m.nbox && hit(m.nbox, o.box)) { covers++; detail.push(`${m.nm} ${m.kind} name covers ${j === i ? 'its own' : o.nm} mark box ${o.box.map(v=>v.toFixed(0))} name ${m.nbox.map(v=>v.toFixed(0))}`); } });
      marks.forEach((o, j) => { if (j > i && hit(m.nbox, o.nbox)) nameOverlap++; });
      if (hit(m.nbox, ph)) nameOnPin++;
    });
    if (moved || covers || nameOverlap || nameOnPin) out.push({ key: p.key, moved, worstMove: Math.round(worstMove), worstName, covers, nameOverlap, nameOnPin, detail: detail.slice(0, 3) });
    div.remove();
  }
  M.MapStage.prototype.toPx = orig;
  return { out, drawn, maxCap };
})()"""


MAX_CAP_MOVE = {}          # the biggest step a capital's star took to clear its maker's pin, by size (reported, and limited to 32 px by the check)


def mark_sweep(page, base, tag):
    """Plan 14 addendum 2026-12-26: on every maker page's drawn map, each town dot and capital star sits on its projected place (a
    place within 16 px of the maker's pin is the one exception), no name covers any mark, and no name overlaps another name or the
    pin. The drawn map is called for every maker in one page load: the placement is the same code as on the page itself."""
    probs = []
    go(page, "#/producer/akabu-shuzo")
    wait_for(page, "!!document.querySelector('#locator .mm-labels')", 30)
    r = page.eval(MARKS_JS, await_promise=True)
    MAX_CAP_MOVE[tag] = (round(r["maxCap"]["d"], 1), r["maxCap"]["key"])
    if r["drawn"] < 150:
        probs.append(f"{tag}: only {r['drawn']} maker maps could be drawn for the mark check")
    for x in r["out"][:6]:
        probs.append(f"{tag} {x['key']}: marks moved {x['moved']} (worst {x['worstMove']} px, {x['worstName']}), names over marks {x['covers']}, name/name {x['nameOverlap']}, name on pin {x['nameOnPin']}: {x['detail']}")
    if len(r["out"]) > 6:
        probs.append(f"{tag}: and {len(r['out']) - 6} more maker maps with moved marks or covered marks")
    return probs



CAP_OFF_JS = r"""(async () => {
  const key = %s;
  const loc = document.querySelector('#locator');
  const st = loc && loc._stage;
  const star = loc && loc.querySelector('.mm-star');
  if (!st || !star) return null;
  const prods = await (await fetch('data/producers.json')).json();
  const p = prods.find((q) => q.key === key);
  const doc = await (await fetch(`assets/maps/${p.cid}.json`)).json();
  const cap = (doc.places || []).find((x) => x.p === p.prov && x.cap);
  if (!cap) return null;
  const M = await import('./assets/js/map.js');
  const [px, py] = st.toPx([cap.x, cap.y]);
  const [tx, ty] = st.toPx(M.project(p.lon, p.lat));
  const sr = loc.querySelector('.mm-labels').getBoundingClientRect();
  const hd = loc.querySelector('.mm-maker-pin .pin-head').getBoundingClientRect();
  const hidden = px + 8.5 > hd.left - sr.left - 3 && px - 8.5 < hd.right - sr.left + 3 && py + 8.5 > hd.top - sr.top - 3 && py - 8.5 < hd.bottom - sr.top + 3;
  if (Math.hypot(px - tx, py - ty) < 16 || hidden) return null;        // the one exception: a place under the pin (or its head) is marked beside it
  const sx = +star.getAttribute('x'), sy = +star.getAttribute('y') - 5;
  return Math.hypot(sx - px, sy - py);
})()"""

def maker_map_checks(page, base, tag, keys, want_capital=True):
    """A maker page: the province hatched, the pin, the capital, towns and no overlapping labels."""
    probs = []
    for key in keys:
        go(page, f"#/producer/{key}")
        if not wait_for(page, "!!document.querySelector('#locator .mm-labels') || !document.querySelector('#locator')", 30):
            probs.append(f"{tag} {key}: the map had not finished drawing after 30 s")      # said plainly, not as a half-drawn map
            continue
        r = page.eval(r"""(() => {
          const loc = document.querySelector('#locator');
          if (!loc) return { none: true };
          const lr = loc.getBoundingClientRect();
          const names = [...loc.querySelectorAll('.mm-name')].map((t) => ({ t: t.textContent, cap: t.classList.contains('cap'), r: t.getBoundingClientRect() }));
          const head = loc.querySelector('.mm-maker-pin .pin-head')?.getBoundingClientRect();
          const tip = loc.querySelector('.mm-maker-pin')?.getBoundingClientRect();
          const bad = [];
          for (let i = 0; i < names.length; i++) {
            const a = names[i].r;
            if (a.left < lr.left - 1 || a.right > lr.right + 1 || a.top < lr.top - 1 || a.bottom > lr.bottom + 1) bad.push(names[i].t + ' leaves the map');
            for (let j = i + 1; j < names.length; j++) { const b = names[j].r; if (a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top) bad.push(names[i].t + ' / ' + names[j].t + ' overlap'); }
            if (head && a.left < head.right && a.right > head.left && a.top < head.bottom && a.bottom > head.top) bad.push(names[i].t + ' covers the pin');
          }
          const inset = loc.querySelector('.mm-inset');
          const caps = [...loc.querySelectorAll('.mm-name.cap')].map((t) => t.textContent);
          const gl = !!loc._stage && !!loc._stage.gl;
          return { gl, svg: gl ? !!loc.querySelector('canvas.maplibregl-canvas') : !!loc.querySelector('.mm-svg'), sel: gl ? loc._stage.marks.provSel.length : loc.querySelectorAll('.g-country path.sel').length,
            shape: gl ? loc._stage.shapeInfo() : null, hatch: gl ? !!loc._stage.map.getLayer('ours-prov-sel-hatch') : null, attrib: gl ? (loc.querySelector('.mm-attrib')?.textContent || '') : null, pin: !!head, headIn: !!head && head.left >= lr.left && head.right <= lr.right && head.top >= lr.top, names: names.map((n) => n.t), stars: loc.querySelectorAll('.mm-star').length,
            towns: loc.querySelectorAll('.mm-town').length, inset: !!inset, insetSel: inset ? inset.querySelectorAll('path.sel').length : 0, label: loc.getAttribute('aria-label'), bad,
            caps, w: lr.width, sideways: document.documentElement.scrollWidth > innerWidth + 1 };
        })()""")
        if r.get("none"):
            probs.append(f"{tag} {key}: no map on the maker page")
            continue
        label = f"{tag} {key}"
        if want_capital and key in CAPITALS and not r["caps"]:
            probs.append(f"{label}: the capital of its province is not labelled")
        if key == "akabu-shuzo" and ("Morioka" not in r["caps"] or (not r["gl"] and (r["towns"] < 2 or len(r["names"]) < 3))):
            probs.append(f"{label}: expected Morioka plus at least 2 towns, got {r['names']}")
        if r["gl"]:                                          # the real map: the province frame, the hatch layer, the credit line, no town dots of ours
            sh = r["shape"] or {}
            pads = [sh.get("padL", 0), sh.get("padR", 0), sh.get("padB", 0)]
            if min(pads) < 0.04 - 1e-3:
                probs.append(f"{label}: the province is cut close to the edge: {[round(p, 3) for p in pads]}")
            if not r["hatch"] or r["sel"] != 1:
                probs.append(f"{label}: the province hatch layer is missing")
            if not all(w in (r["attrib"] or "") for w in ("OpenStreetMap", "OpenFreeMap", "OpenMapTiles", "MapLibre")):
                probs.append(f"{label}: the credit line reads '{r['attrib']}'")
            if r["towns"]:
                probs.append(f"{label}: the real map draws its own towns, not {r['towns']} dots of ours")
        if not (r["svg"] and r["sel"] == 1 and r["pin"] and r["headIn"] and r["inset"] and r["insetSel"] == 1):
            probs.append(f"{label}: map incomplete {{svg {r['svg']}, province paths {r['sel']}, pin {r['pin']}, pin in view {r['headIn']}, inset {r['inset']}/{r['insetSel']}}}")
        if r["gl"] and r["stars"] == 1:                     # the star stays on the capital's own place on the real map too (Plan 14 addendum 2026-12-26)
            off = page.eval(CAP_OFF_JS % json.dumps(key), await_promise=True)
            if off is not None and off > 1:
                probs.append(f"{label}: the capital's star is {off:.1f} px from its place")
        if r["bad"]:
            probs.append(f"{label}: labels {r['bad'][:3]}")
        if r["stars"] != len(r["caps"]) or r["stars"] > 1:
            probs.append(f"{label}: capital stars {r['stars']} and capital labels {r['caps']}")
        if r["stars"] > 1 or r["towns"] > 4:
            probs.append(f"{label}: {r['stars']} capital stars, {r['towns']} towns")
        if not r["label"] or not r["label"].startswith("Map of ") or "showing" not in r["label"]:
            probs.append(f"{label}: screen-reader words '{r['label']}'")
        if r["sideways"]:
            probs.append(f"{label}: sideways scroll")
    return probs


def shoot(page, base, tag, out):
    """The screenshots Plan 14 section 9 asks for, one pass after the checks (a scroll and a capture in the middle of a walk
    can stall the next route change in headless Edge)."""
    Path(out).mkdir(parents=True, exist_ok=True)

    def board():
        page.scroll_to(int(page.eval("(document.querySelector('.map-board').getBoundingClientRect().top + scrollY) - 8")))
        page.eval("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))", await_promise=True)

    for name, at in (("world", ""), ("asia", "asia"), ("japan", "asia/east-asia/japan"), ("tohoku", "asia/east-asia/japan/tohoku")):
        open_at(page, at)
        board()
        page.screenshot(f"{out}/map-{name}-{tag}.png")
    open_at(page, "asia/east-asia/japan/tohoku/iwate")
    s = state(page)
    pin = next((p for p in s["pins"] if p["id"].startswith("stack:")), None)
    if pin:
        click(page, f'.mm-pin[data-id="{pin["id"]}"]')
        s = state(page)
    mk = next((p for p in s["pins"] if p["id"].startswith("m:")), None)
    if mk:
        click(page, f'.mm-pin[data-id="{mk["id"]}"]')
    board()
    page.screenshot(f"{out}/map-card-{tag}.png")
    for name, at in (("kanto", "asia/east-asia/japan/kanto"), ("iwate", "asia/east-asia/japan/tohoku/iwate")):
        open_at(page, at)
        board()
        page.screenshot(f"{out}/map-{name}-{tag}.png")
    for name, route in (("counter-topup", "#/wine"), ("sake-shelves", "#/sake")):
        load(page, base, route)
        page.eval("new Promise(r => setTimeout(r, 700))", await_promise=True)
        page.screenshot(f"{out}/{name}-{tag}.png")
    for name, key in (("daejeon", "daejeon-blues-brewery"), ("yamaguchi", "asahi-shuzo-yamaguchi"), ("iwate-labels", "akabu-shuzo"), ("japan", "akabu-shuzo"), ("korea", "daejeon-blues-brewery"), ("france", "kronenbourg"), ("singapore", "orchid-sake-brewery")):
        go(page, f"#/producer/{key}")
        wait_for(page, "!!document.querySelector('#locator .mm-labels')", 15)
        page.scroll_to(int(page.eval("(document.querySelector('.facts').getBoundingClientRect().top + scrollY) - 8")))
        page.eval("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))", await_promise=True)
        page.screenshot(f"{out}/maker-{name}-{tag}.png")


def weight(page, base, docs):
    """Bytes the Makers page needs at the World level (Plan 14 section 9: under 300 KB): the data, script, style and map files it
    loads, as gzip would send them (GitHub Pages compresses text). Returns (kilobytes, [(file, bytes)])."""
    import gzip
    load(page, base, "#/makers")
    state(page)
    names = page.eval("performance.getEntriesByType('resource').map((e) => e.name)")
    seen, rows = set(), []
    for n in names:
        path = n.split(base, 1)[-1].split("?")[0].lstrip("/")
        if path in seen or not path.startswith(("data/", "assets/js/", "assets/css/", "assets/maps/")):
            continue
        seen.add(path)
        f = Path(docs) / path
        if f.exists():
            rows.append((path, len(gzip.compress(f.read_bytes(), 6))))
    return sum(r[1] for r in rows) / 1024, sorted(rows, key=lambda r: -r[1])


def fill_capitals(page, prods):
    """Makers whose province has a flagged capital in its country file: their map must label it."""
    CAPITALS.clear()
    for cid in sorted({p["cid"] for p in prods if p.get("cid")}):
        d = page.eval(f"fetch('assets/maps/{cid}.json').then(r => r.json())", await_promise=True)
        have = {x["p"] for x in d["places"] if x.get("cap")}
        CAPITALS.update(p["key"] for p in prods if p.get("cid") == cid and p.get("prov") in have)


def pick(page, base):
    """One maker per country (the first with a capital shown), plus Akabu Shuzo, from producers.json."""
    prods = page.eval("fetch('data/producers.json').then(r => r.json())", await_promise=True)
    by_country = {}
    for p in prods:
        if p.get("cid") and p.get("prov"):
            by_country.setdefault(p["cid"], p["key"])
    return prods, by_country


STAGE = "document.querySelector('#mapbox')._stage"


def settle_map(page):
    """Real map: wait until its tiles are drawn and nothing moves (screenshots, the interaction checks)."""
    page.eval(f"{STAGE}.idle ? {STAGE}.idle() : 1", await_promise=True)
    page.eval("new Promise(r => setTimeout(r, 700))", await_promise=True)


def drag(page, dx, dy):
    """A real mouse drag from the middle of the map, as a visitor would do it."""
    c = page.eval("(() => { const r = document.querySelector('#mapbox').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    x, y = c
    page.send("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
    page.send("Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", buttons=1, clickCount=1)
    for i in range(1, 7):
        page.send("Input.dispatchMouseEvent", type="mouseMoved", x=x + dx * i / 6, y=y + dy * i / 6, button="left", buttons=1)
    page.send("Input.dispatchMouseEvent", type="mouseReleased", x=x + dx, y=y + dy, button="left", buttons=0, clickCount=1)
    # the map glides on after the release and only then reports that it has been moved (pins laid out again, reset button shown):
    # wait for that, not for a fixed time
    if not wait_for(page, f"!{STAGE}.map.isMoving() && !document.querySelector('.mm-reset').hidden", 20):
        raise RuntimeError("the map did not come to rest after the drag, or the reset button did not appear")


def wheel(page, delta, ctrl):
    c = page.eval("(() => { const r = document.querySelector('#mapbox').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    page.send("Input.dispatchMouseEvent", type="mouseMoved", x=c[0], y=c[1])
    z0 = page.eval(f"{STAGE}.map.getZoom()")
    page.send("Input.dispatchMouseEvent", type="mouseWheel", x=c[0], y=c[1], deltaX=0, deltaY=delta, modifiers=2 if ctrl else 0)
    if ctrl:                                                # a zoom is wanted: wait until it has begun (the map takes the wheel on its next frame)
        wait_for(page, f"Math.abs({STAGE}.map.getZoom() - {z0}) > 1e-3", 5)
    else:                                                   # no zoom is wanted: a short time for one to show up if it were going to
        page.eval("new Promise(r => setTimeout(r, 600))", await_promise=True)
    wait_for(page, f"!{STAGE}.map.isMoving()", 10)


GL_INFO = """(() => { const st = %(S)s; const h = document.querySelector('#mapbox'); const hr = h.getBoundingClientRect();
  const a = h.querySelector('.mm-attrib'); const ar = a ? a.getBoundingClientRect() : null;
  return { gl: !!st && st.gl === true, engine: h.dataset.engine, canvas: !!h.querySelector('canvas.maplibregl-canvas'), grain: !!h.querySelector('.mm-grain'),
    layers: ['ours-prov-hatch', 'ours-prov-sel-hatch', 'ours-prov-line', 'ours-prov-sel-line', 'ours-world-hatch'].filter((l) => !st.map.getLayer(l)),
    attrib: a ? a.textContent : '', attribShown: !!ar && ar.width > 20 && ar.height > 5 && ar.left >= hr.left - 1 && ar.right <= hr.right + 1 && ar.bottom <= hr.bottom + 1 && getComputedStyle(a).visibility !== 'hidden',
    coop: !!(st.map.cooperativeGestures && st.map.cooperativeGestures.isEnabled()), minZoom: st.map.getMinZoom(), maxZoom: st.map.getMaxZoom(), copies: st.map.getRenderWorldCopies(),
    zoom: st.map.getZoom(), center: st.map.getCenter().toArray() }; })()"""


def gl_checks(page, base, tag):
    """The real map only (Plan 17 sections 5, 6 and 9): it really is the real map, its credit line, the hatch layers, cooperative
    gestures, free panning with the reset button and no change to the drill-down level when the visitor moves the map, the world
    level, and Fiji across 180 degrees."""
    probs = []
    s = open_at(page, "asia/east-asia/japan/tohoku")
    info = page.eval(GL_INFO % {"S": STAGE})
    if not (info["gl"] and info["engine"] == "gl" and info["canvas"]):
        return [f"{tag}: is not the real map (engine '{info['engine']}'): WebGL or the tiles did not work in this browser"]
    if info["layers"]:
        probs.append(f"{tag}: layers missing: {info['layers']}")
    if not info["attribShown"] or not all(w in info["attrib"] for w in ("OpenStreetMap", "OpenFreeMap", "OpenMapTiles", "MapLibre")):
        probs.append(f"{tag}: the credit line is not visible or incomplete: '{info['attrib']}' (shown {info['attribShown']})")
    if not info["coop"]:
        probs.append(f"{tag}: cooperative gestures are off")
    if info["maxZoom"] > 14.001 or info["minZoom"] > 1.001 or info["copies"]:
        probs.append(f"{tag}: zoom limits {info['minZoom']}..{info['maxZoom']}, world copies {info['copies']} at Tohoku")
    if s["shape"] is None or s["shape"]["hatched"] < 1:
        probs.append(f"{tag}: no hatched province at Tohoku")
    settle_map(page)
    if not page.eval(f"{STAGE}.map.areTilesLoaded()"):
        probs.append(f"{tag}: the tiles did not finish loading")
    # free movement: a plain scroll does not zoom, Ctrl and scroll does; the drag moves the map, the level in the breadcrumb does not
    # change and nothing is written to the address; the reset button appears and returns the level's frame
    if page.w >= 768:
        z0 = page.eval(f"{STAGE}.map.getZoom()")
        wheel(page, -400, ctrl=False)
        z1 = page.eval(f"{STAGE}.map.getZoom()")
        if abs(z1 - z0) > 1e-3:
            probs.append(f"{tag}: a plain scroll over the map zoomed it ({z0:.2f} to {z1:.2f}): the page should scroll instead")
        wheel(page, -400, ctrl=True)
        z2 = page.eval(f"{STAGE}.map.getZoom()")
        if z2 <= z0 + 1e-3:
            probs.append(f"{tag}: Ctrl and scroll did not zoom the map ({z0:.2f} to {z2:.2f})")
        c0 = page.eval(f"{STAGE}.map.getCenter().toArray()")
        drag(page, 140, 60)
        s2 = page.eval(MAP_STATE)
        c1 = page.eval(f"{STAGE}.map.getCenter().toArray()")
        shown = page.eval("!document.querySelector('.mm-reset').hidden")
        if c0 == c1:
            probs.append(f"{tag}: dragging did not move the map")
        if not shown:
            probs.append(f"{tag}: the reset button did not appear after the map was moved")
        if s2["at"] != "asia/east-asia/japan/tohoku" or s2["crumbs"][-1] != "Tohoku":
            probs.append(f"{tag}: moving the map changed the level to '{s2['at']}' {s2['crumbs']}")
        if "at=asia/east-asia/japan/tohoku" not in s2["hash"] or "zoom" in s2["hash"] or "center" in s2["hash"]:
            probs.append(f"{tag}: moving the map wrote to the address: {s2['hash']}")
        if len(s2["pins"]) < 1 or s2["overlaps"]:
            probs.append(f"{tag}: after moving, {len(s2['pins'])} pins, overlaps {s2['overlaps'][:2]}")
        page.eval("document.querySelector('.mm-reset').click()")
        # the return ease has ended and the map is still: the real signal, not a fixed 1.6 s
        wait_for(page, f"document.querySelector('#mapbox').dataset.moving === '0' && !{STAGE}.map.isMoving()", 20)
        page.eval("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))", await_promise=True)
        c2 = page.eval(f"{STAGE}.map.getCenter().toArray()")
        z3 = page.eval(f"{STAGE}.map.getZoom()")
        if abs(c2[0] - info["center"][0]) > 0.02 or abs(c2[1] - info["center"][1]) > 0.02 or abs(z3 - info["zoom"]) > 0.02 or not page.eval("document.querySelector('.mm-reset').hidden"):
            probs.append(f"{tag}: the reset button did not return to the level's frame: {c2} zoom {z3:.2f} (was {info['center']} zoom {info['zoom']:.2f})")
    # the world level: nothing repeats and the zoom limit holds
    open_at(page, "")
    w = page.eval(f"({{ copies: {STAGE}.map.getRenderWorldCopies(), z: {STAGE}.map.getZoom(), min: {STAGE}.map.getMinZoom() }})")
    if w["copies"] or w["z"] < w["min"] - 1e-6:
        probs.append(f"{tag}: the world level repeats the world or is below the zoom limit: {w}")
    # Fiji lies across 180 degrees: the copies of the world are on there, and only there
    open_at(page, "oceania")
    if not page.eval(f"{STAGE}.map.getRenderWorldCopies()"):
        probs.append(f"{tag}: Oceania (Fiji across 180 degrees) has the copies of the world off")
    return probs


def fallback_checks(base, log=print):
    """Plan 17 section 8, acceptance in section 10: ?map=svg, no WebGL, and unreachable tiles each give the SVG map by themselves."""
    from cdp import Browser
    probs = []
    cases = [("?map=svg", True, "?map=svg"), ("", False, "WebGL off"), ("?maptest=tiles-down", True, "tiles unreachable")]
    for q, webgl, name in cases:
        with Browser(webgl=webgl) as b:
            page = b.page(1440, 900)
            load(page, base, f"{q}#/makers")
            ok = wait_for(page, "(() => { const h = document.querySelector('#mapbox'); return !!h && h.dataset.ready === '1' && h.dataset.moving !== '1'; })()", 30)
            if not ok:
                probs.append(f"fallback ({name}): the Makers map never became ready")
                continue
            r = page.eval("(() => { const h = document.querySelector('#mapbox'); return h ? { engine: h.dataset.engine, svg: !!h.querySelector('.mm-svg'), canvas: !!h.querySelector('canvas'), pins: h.querySelectorAll('.mm-pin').length } : null; })()")
            if not r or r["engine"] != "svg" or not r["svg"] or r["canvas"] or r["pins"] < 3:
                probs.append(f"fallback ({name}): expected the SVG map with pins, got {r}")
            log(f"fallback ({name}): {r}")
            load(page, base, f"{q}#/producer/akabu-shuzo")
            if not wait_for(page, "!!document.querySelector('#locator .mm-labels')", 30):
                probs.append(f"fallback ({name}): the maker page map did not appear")
            else:
                m = page.eval("(() => { const l = document.querySelector('#locator'); return { svg: !!l.querySelector('.mm-svg'), canvas: !!l.querySelector('canvas') }; })()")
                if not m["svg"] or m["canvas"]:
                    probs.append(f"fallback ({name}): the maker page map is not the SVG map: {m}")
            page.close()
    return probs


def shoot_real(page, base, tag, out):
    """The screenshots Plan 17 section 10 asks for, one pass after the checks: nine map levels and three maker pages."""
    Path(out).mkdir(parents=True, exist_ok=True)

    def board():
        page.scroll_to(int(page.eval("(document.querySelector('.map-board').getBoundingClientRect().top + scrollY) - 8")))
        page.eval("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))", await_promise=True)

    for name, at in (("world", ""), ("asia", "asia"), ("east-asia", "asia/east-asia"), ("japan", "asia/east-asia/japan"), ("tohoku", "asia/east-asia/japan/tohoku"),
                     ("iwate", "asia/east-asia/japan/tohoku/iwate"), ("oceania", "oceania"), ("malaysia", "asia/southeast-asia/malaysia"), ("europe", "europe")):
        open_at(page, at)
        settle_map(page)
        board()
        page.screenshot(f"{out}/map-{name}-{tag}.png")
    for name, key in (("japan", "akabu-shuzo"), ("france", "kronenbourg"), ("fiji", "vodco-pacific")):
        go(page, f"#/producer/{key}")
        wait_for(page, "!!document.querySelector('#locator .mm-labels')", 30)
        page.eval("document.querySelector('#locator')._stage?.idle?.() || 1", await_promise=True)
        page.eval("new Promise(r => setTimeout(r, 900))", await_promise=True)
        page.scroll_to(int(page.eval("(document.querySelector('.facts').getBoundingClientRect().top + scrollY) - 8")))
        page.eval("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))", await_promise=True)
        page.screenshot(f"{out}/maker-{name}-{tag}.png")


def shoot_fallback(page, base, tag, out):
    Path(out).mkdir(parents=True, exist_ok=True)
    open_at(page, "asia/east-asia/japan")
    page.scroll_to(int(page.eval("(document.querySelector('.map-board').getBoundingClientRect().top + scrollY) - 8")))
    page.eval("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))", await_promise=True)
    page.screenshot(f"{out}/map-fallback-{tag}.png")


def run_part(base, part, shots_dir, sizes, log):
    """`part` is 'real' or 'svg': the same walk in a browser with software WebGL, with ?map=svg in the address for the svg part."""
    global QUERY
    from cdp import Browser
    problems = []
    QUERY = "?map=svg" if part == "svg" else ""
    try:
        with Browser(webgl=True) as b:
            for w, h in sizes:
                page = b.page(w, h, mobile=w < 500)
                tag = f"{w}x{h}"
                load(page, base, f"{QUERY}#/makers")
                prods, by_country = pick(page, base)
                fill_capitals(page, prods)
                log(f"{part} {tag}: Makers map")
                if part == "real":
                    probs = gl_checks(page, base, f"{part} {tag}")
                    problems += probs
                    if probs and "is not the real map" in probs[0]:
                        page.close()
                        break                                       # no WebGL here: one clear message, not a thousand
                problems += map_checks(page, base, f"{part} {tag}")
                if (w, h) == sizes[0]:                          # every maker page at the first size, one per country at the others
                    keys = [p["key"] for p in prods if p.get("cid") and p.get("prov")]
                else:
                    keys = list(by_country.values()) + ["akabu-shuzo"]
                log(f"{part} {tag}: {len(keys)} maker page maps")
                problems += maker_map_checks(page, base, f"{part} {tag}", keys)
                if part == "svg":
                    problems += mark_sweep(page, base, f"{part} {tag}")
                if shots_dir:
                    (shoot_real if part == "real" else shoot_fallback)(page, base, tag, shots_dir)
                logs = [m for m in page.logs if "net::ERR" not in m]
                if logs:
                    problems += [f"{part} {tag}: console: {m}" for m in logs[:3]]
                page.logs.clear()
                page.close()
    finally:
        QUERY = ""
    return problems


def run(base, shots_dir=None, sizes=SIZES, log=print, only=None):
    problems = []
    for part in ("real", "svg"):
        if only in (None, part):
            problems += run_part(base, part, shots_dir, sizes, log)
    if only in (None, "fallback"):
        problems += fallback_checks(base, log)
    return problems


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", nargs="?", const=str(SHIP / "reports" / "plan17"), default=None)
    ap.add_argument("--docs", default=str(SHIP / "docs"))
    ap.add_argument("--only", choices=["real", "svg", "fallback"], default=None)
    ap.add_argument("--sizes", default=None, help="for example 1440x900,375x812")
    a = ap.parse_args()
    import smoke_common as smoke
    smoke.DOCS = Path(a.docs)
    sizes = [tuple(int(v) for v in z.split("x")) for z in a.sizes.split(",")] if a.sizes else SIZES
    with smoke.Server() as srv:
        probs = run(f"http://127.0.0.1:{srv.port}", a.shots, sizes, only=a.only)
    for p in probs:
        print("PROBLEM:", p)
    print("OK" if not probs else f"{len(probs)} problems")
    sys.exit(1 if probs else 0)


if __name__ == "__main__":
    main()
