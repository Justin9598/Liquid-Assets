"""Version-stamp the JS and CSS URLs (Plan 06 section 7).

The build rewrites the block between the `build:assets` markers in docs/index.html: an import map that gives every
module a `?v=<hash>` URL (so static and dynamic imports are stamped too), the stylesheet link and the entry script.
The hash covers docs/assets (js, css, svg), so it only changes when the site code does. No bundler is involved.
"""
from __future__ import annotations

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


def stamp(docs_dir) -> list:
    """Rewrite the marked block in index.html and 404.html. Returns the files that changed."""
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
        if not BLOCK.search(text):
            continue
        new = BLOCK.sub(lambda m: block_html(docs, version), text)
        if new != text:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(new)
            changed.append(name)
    return changed
