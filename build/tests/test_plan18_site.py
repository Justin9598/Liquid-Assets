"""Plan 18: the whole site in the Neo-Brutalist style. Static checks of the files, then the browser smoke over every route."""
import re
import sys
from pathlib import Path

import pytest

SHIP = Path(__file__).resolve().parents[2]
DOCS = SHIP / "docs"
JS = DOCS / "assets" / "js"
CSS = (DOCS / "assets" / "css" / "brutal.css").read_text(encoding="utf-8")
sys.path.insert(0, str(SHIP / "build" / "tools"))


def test_the_token_sheet_has_the_plan_values_in_both_themes():
    root = CSS.split(":root {", 1)[1].split("}", 1)[0]
    for token, value in (("--paper", "#e9ecef"), ("--card", "#fafbfc"), ("--ink", "#15171a"), ("--muted", "#4b5058"), ("--shadow", "#15171a"), ("--accent", "#ff5a4e"),
                         ("--sake", "#ff6b5b"), ("--fermented", "#f7c948"), ("--umeshu", "#ff9ec7"), ("--liqueur", "#ff9f43"), ("--wine", "#b49cff"),
                         ("--spirits", "#64adff"), ("--cocktails", "#4fd48c"), ("--on-cat", "#15171a")):
        assert f"{token}: {value}" in root, token
    assert "--b: 3px" in root and "--off: 6px" in root
    dark = CSS.split(':root[data-theme="dark"] {', 1)[1].split("}", 1)[0]
    for token, value in (("--paper", "#141619"), ("--card", "#1e2125"), ("--ink", "#eef0f2"), ("--muted", "#a9afb7"), ("--shadow", "#000000"), ("--accent", "#ff6e63")):
        assert f"{token}: {value}" in dark, token
    assert "@media (prefers-color-scheme: dark)" in CSS
    assert "@media (max-width: 700px) { :root { --off: 4px; } }" in CSS          # 4 px shadows on phones


def test_corners_are_square_and_motion_respects_the_device():
    radii = re.findall(r"border-radius:\s*([^;}]+)", CSS)
    assert all(r.strip() in ("0", "0px") for r in radii), radii
    assert "prefers-reduced-motion: reduce" in CSS and "prefers-reduced-motion: no-preference" in CSS


def test_the_retired_files_are_gone():
    for rel in ("assets/css/app.css", "assets/js/welcome.js", "assets/js/scene3.js", "assets/js/clock.js", "assets/js/burger.js", "assets/js/backdrop.js",
                "assets/js/counter.js", "assets/js/selfcheck.js", "assets/js/shelf.js", "assets/maps/chalk-style.json"):
        assert not (DOCS / rel).exists(), rel
    assert not list((DOCS / "assets" / "fonts").glob("Kalam*"))
    scene = {p.name for p in (DOCS / "img" / "scene").iterdir()}
    assert scene and all(n.startswith("shell-") for n in scene), sorted(scene)[:5]          # only the bottle shells stay
    assert (DOCS / "data" / "scene.json").exists()


def test_every_script_import_resolves_and_every_module_is_used():
    names = {p.name for p in JS.glob("*.js")}
    used = {"main.js"}
    for p in JS.glob("*.js"):
        for target in re.findall(r"""(?:from\s+|import\(\s*)['"]\./([\w-]+\.js)['"]""", p.read_text(encoding="utf-8")):
            assert target in names, f"{p.name} imports ./{target}"
            used.add(target)
    assert names <= used, sorted(names - used)


def test_the_page_loads_only_its_own_files():
    index = (DOCS / "index.html").read_text(encoding="utf-8")
    assert "app.css" not in index and "brutal.css?v=" in index
    assert not re.search(r"(?:src|href)=[\"']https?://(?!justin9598)", index.replace("og:url", ""))      # no CDN, no font service
    assert index.count('rel="preload"') >= 3 and "BricolageGrotesque-var-latin.woff2" in index
    assert '"imports"' in index and "Kalam" not in index


def test_the_home_page_markup_follows_the_plan():
    js = (JS / "home.js").read_text(encoding="utf-8")
    assert "Every bottle, <mark>logged.</mark>" in js and "Browse the shelf" in js and "Pick a shelf." in js and "On the counter" in js
    assert "In season: " in js and "See all new arrivals" in js
    assert js.count("tally") >= 3                                                  # the marquee
    hero_text = re.search(r"<p>(The only portfolio[^<]+)</p>", js).group(1)
    assert "Singapore" not in js
    assert len(hero_text.split()) <= 20


def test_the_routes_the_router_knows():
    main = (JS / "main.js").read_text(encoding="utf-8")
    for fragment in ("a === 'about'", "a === 'new' || a === 'season'", "a === 'makers'", "a === 'producer'", "a === 'drink'", "ix.cats.has(a)", "ix.subs.has(`${a}/${b}`)"):
        assert fragment in main, fragment
    assert "applyAliases" in main                                                  # the old addresses


@pytest.mark.skipif(not (DOCS / "data" / "drinks.json").exists(), reason="no built site")
def test_the_browser_smoke_passes_on_every_route_in_both_themes():
    import smoke_brutal
    from cdp import browser_path
    if not browser_path():
        pytest.skip("no Edge or Chrome")
    problems, count = smoke_brutal.run(DOCS)
    assert count >= 13 * 5 * 2
    assert problems == [], problems[:10]
