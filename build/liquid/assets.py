"""Version-stamp the JS and CSS URLs (Plan 06 section 7).

The build rewrites the block between the `build:assets` markers in docs/index.html: an import map that gives every
module a `?v=<hash>` URL (so static and dynamic imports are stamped too), the stylesheet link and the entry script.
The hash covers docs/assets (js, css, svg), so it only changes when the site code does. No bundler is involved.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path

STYLESHEETS = ("brutal.css",)                      # each only if the file exists

BLOCK = re.compile(r"<!-- build:assets -->.*?<!-- /build:assets -->", re.S)


def asset_version(docs_dir) -> str:
    docs = Path(docs_dir)
    h = hashlib.sha1()
    for p in sorted((docs / "assets").rglob("*")):
        if p.is_file() and p.suffix in (".js", ".css", ".svg"):
            h.update(p.relative_to(docs).as_posix().encode())
            h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:10]


def _styles(docs: Path, version) -> str:
    return "".join(f'<link rel="stylesheet" href="assets/css/{n}?v={version}">\n' for n in STYLESHEETS if (docs / "assets" / "css" / n).exists())


def block_html(docs_dir, version) -> str:
    docs = Path(docs_dir)
    mods = sorted(p.relative_to(docs).as_posix() for p in (docs / "assets" / "js").glob("*.js"))
    imports = {f"./{m}": f"./{m}?v={version}" for m in mods}
    imap = json.dumps({"imports": imports}, indent=1)
    return ("<!-- build:assets -->\n"
            f'<script type="importmap">\n{imap}\n</script>\n'
            f'{_styles(docs, version)}'
            f'<script type="module" src="assets/js/main.js?v={version}"></script>\n'
            "<!-- /build:assets -->")


# ---- the Content-Security-Policy meta tag (Plan 23 section 3) ----------------------------------------------------------------------------
# GitHub Pages cannot send headers, so the policy is a <meta> tag between the build:csp markers. The one inline script of each page is allowed by
# its sha256, which the build computes from the page it has just written. verify_csp() re-reads the pages and fails the build if they disagree.
CSP_BLOCK = re.compile(r"<!-- build:csp -->.*?<!-- /build:csp -->", re.S)
INLINE_SCRIPT = re.compile(r"<script(?P<attrs>[^>]*)>(?P<body>.*?)</script>", re.S)

# index.html: the site. Measured in the browser (build/tools/smoke_csp.py --measure, and each rule taken out in turn): the MapLibre worker loads
# from assets/vendor/maplibre-gl/maplibre-gl-worker.mjs ('self'), so worker-src has no blob:; no page, CSS or the map draws a data: or blob: image,
# so img-src is 'self' only; the one outside host the page itself asks is the tile list at tiles.openfreemap.org (the tile and glyph requests run
# inside the worker, which a meta tag cannot reach). 'unsafe-inline' for styles: components write style="..." attributes (Plan 23 section 3).
INDEX_POLICY = (
    "default-src 'self'",
    "script-src 'self' {hashes}",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self'",
    "font-src 'self'",
    "connect-src 'self' https://tiles.openfreemap.org",
    "worker-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'none'",
)
# 404.html loads nothing but its own inline style and script.
NOT_FOUND_POLICY = (
    "default-src 'none'",
    "script-src {hashes}",
    "style-src 'unsafe-inline'",
    "base-uri 'none'",
    "form-action 'none'",
)


def _inline_scripts(html):
    """The text of every inline <script> (no src), newlines normalised the way the browser reads them."""
    return [m["body"].replace("\r\n", "\n").replace("\r", "\n") for m in INLINE_SCRIPT.finditer(html) if " src=" not in m["attrs"]]


def script_hash(body) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode("ascii") + "'"


def csp_policy(name, html) -> str:
    template = INDEX_POLICY if name == "index.html" else NOT_FOUND_POLICY
    hashes = " ".join(script_hash(b) for b in _inline_scripts(CSP_BLOCK.sub("", html)))
    return "; ".join(rule.format(hashes=hashes).replace("  ", " ") for rule in template) + ";"


def csp_block(name, html) -> str:
    return f'<!-- build:csp -->\n<meta http-equiv="Content-Security-Policy" content="{csp_policy(name, html)}">\n<!-- /build:csp -->'


def verify_csp(docs_dir) -> list:
    """Problems (empty when fine): a page whose CSP tag is missing or does not match its own inline scripts."""
    docs = Path(docs_dir)
    problems = []
    for name in ("index.html", "404.html"):
        path = docs / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if name == "index.html" and not BLOCK.search(text):
            continue                                            # not a site page (a test fixture)
        m = CSP_BLOCK.search(text)
        if not m:
            problems.append(f"{name} has no Content-Security-Policy tag")
        elif m.group(0) != csp_block(name, text):
            problems.append(f"{name}: the Content-Security-Policy tag does not match the page's inline scripts (rebuild)")
    return problems


def stamp(docs_dir) -> list:
    """Rewrite the marked blocks in index.html and 404.html. Returns the files that changed."""
    docs = Path(docs_dir)
    if not (docs / "assets" / "js").exists():
        return []
    version = asset_version(docs)
    changed = []
    for name in ("index.html", "404.html"):
        path = docs / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        new = BLOCK.sub(lambda m: block_html(docs, version), text) if BLOCK.search(text) else text
        if CSP_BLOCK.search(new):
            new = CSP_BLOCK.sub(lambda m: csp_block(name, new), new)
        if new != text:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(new)
            changed.append(name)
    return changed
