"""Plan 19: the rice grain (section 1), the Shops tab (section 2) and the News tab (section 3)."""
import json
import math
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

NODE = shutil.which("node")


def node(script: str) -> str:
    """Run a little ES module script in Node with the site's own modules importable, and return its stdout."""
    head = f"const J = (n) => import('file:///' + {json.dumps(JS.as_posix())} + '/' + n);\n"
    r = subprocess.run([NODE, "--input-type=module", "-e", head + script], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


# ---- section 1: the rice grain ---------------------------------------------------------------------------------------

@pytest.mark.skipif(not NODE, reason="no node")
@pytest.mark.parametrize("ratio", [35, 50, 60, 70])
def test_the_grain_core_is_scaled_by_the_square_root_of_the_ratio(ratio):
    out = node(f"""const m = await J('specs.js');
const svg = m.grainSVG({ratio});
const t = svg.match(/class="core"[^>]*transform="([^"]+)"/)[1];
console.log(JSON.stringify({{ t, k: m.grainScale({ratio}), path: m.GRAIN_PATH, husk: svg.match(/class="husk" d="([^"]+)"/)[1], core: svg.match(/class="core" d="([^"]+)"/)[1] }}));""")
    d = json.loads(out)
    nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", d["t"])]
    assert d["t"].startswith("translate(60 60) scale(") and d["t"].endswith("translate(-60 -60)")       # about the centre
    assert nums[2] == pytest.approx(math.sqrt(ratio / 100), abs=1e-4)
    assert d["k"] == pytest.approx(math.sqrt(ratio / 100), abs=1e-9)
    assert d["husk"] == d["core"] == d["path"]                                                  # the same path, used twice


def test_the_grain_is_a_hand_drawn_path_about_1_7_to_1_with_a_notch():
    src = (JS / "specs.js").read_text(encoding="utf-8")
    assert "<ellipse" not in src
    path = re.search(r"GRAIN_PATH = '([^']+)'", src).group(1)
    assert path.startswith("M") and path.endswith("Z") and path.count("Q") == 1                  # one quadratic: the germ notch
    css = (DOCS / "assets" / "css" / "brutal.css").read_text(encoding="utf-8")
    assert "vector-effect: non-scaling-stroke" in css.split(".grain .core", 1)[1].split("}", 1)[0]   # the core keeps a 3 px outline


@pytest.mark.skipif(not (DOCS / "data" / "drinks.json").exists(), reason="no built site")
def test_the_grain_measures_about_1_7_to_1_and_is_centred_in_a_real_browser():
    import smoke_brutal
    from cdp import Browser, browser_path
    if not browser_path():
        pytest.skip("no Edge or Chrome")
    srv, base = smoke_brutal.serve(DOCS)
    try:
        with Browser() as b:
            page = b.page(900, 700)
            page.goto(f"{base}/#/about", settle=True)
            smoke_brutal.wait_ready(page)
            box = json.loads(page.eval("""(async () => { const m = await import('./assets/js/specs.js');
              const d = document.createElement('div'); d.innerHTML = m.grainSVG(70); document.body.appendChild(d);
              const b = d.querySelector('.husk').getBBox(); const hr = d.querySelector('.husk').getBoundingClientRect(); const cr = d.querySelector('.core').getBoundingClientRect();
              return JSON.stringify({ w: b.width, h: b.height, cx: b.x + b.width / 2, cy: b.y + b.height / 2, cw: cr.width, hw: hr.width }); })()""", await_promise=True))
            page.close()
    finally:
        srv.shutdown()
    assert 1.6 <= box["h"] / box["w"] <= 1.8, box
    assert abs(box["cx"] - 60) < 1 and abs(box["cy"] - 60) < 1.5, box
    assert box["cw"] / box["hw"] == pytest.approx(math.sqrt(0.7), abs=0.01)           # measured, not only read from the markup
