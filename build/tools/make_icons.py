"""Regenerate docs/assets/js/icons.js from the Phosphor SVGs in docs/assets/icons (the path data is copied unchanged)."""
import json
import re
from pathlib import Path

ICONS = Path(__file__).resolve().parents[2] / "docs" / "assets" / "icons"
JS = Path(__file__).resolve().parents[2] / "docs" / "assets" / "js" / "icons.js"
src = JS.read_text(encoding="utf-8")
head = src[:src.index("const PATHS = {")]
tail = src[src.index("\n};") + 3:]
rows = []
for f in sorted(ICONS.glob("*.svg")):
    inner = re.search(r"<svg[^>]*>(.*)</svg>", f.read_text(encoding="utf-8"), re.S).group(1).strip()
    rows.append(f" {json.dumps(f.stem)}: {json.dumps(inner)},")
JS.write_text(head + "const PATHS = {\n" + "\n".join(rows) + "\n};" + tail, encoding="utf-8", newline="\n")
print(len(rows), "icons")
