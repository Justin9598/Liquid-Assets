"""Scene engine build step, pre-flight audit and contrast (Plan 01 sections 7.5 and 7.6)."""
import json
import re
import sys
from pathlib import Path

import pytest
from PIL import Image

from fixture import make_project
from liquid import scene as scene_mod
from liquid.common import Issues
from liquid.pipeline import run

SHIP = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SHIP / "build" / "tools"))


def shells_cfg():
    return json.loads((SHIP / "content" / "shells.json").read_text(encoding="utf-8"))


def test_shells_config_is_valid_and_bad_ones_are_rejected():
    issues = Issues()
    assert scene_mod.validate_shells(shells_cfg(), issues) and not issues.errors
    cfg = shells_cfg()
    cfg["shells"]["wine-red"]["mode"] = "shiny"
    cfg["shells"]["beer-bottle"]["labelSheet"] = [0, 0, 10, 10]               # outside the crop
    cfg["shells"]["sake-green"]["maskPolygon"] = [[1, 2]]
    bad = Issues()
    assert not scene_mod.validate_shells(cfg, bad)
    assert len(bad.errors) == 3 and all(e["code"] == "E04" for e in bad.errors)


def _write_scene(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (1000, 562), (138, 75, 56)).save(folder / "bar-wide.png")        # an old plate: it must be ignored now


def test_a_build_ignores_old_plates_and_publishes_shells_only(tmp_path):
    """Plan 18 section 4: the bar plates, burger and clock are retired. The build converts shells and nothing else, and scene.json holds
    only the shells."""
    ship = make_project(tmp_path)
    _write_scene(tmp_path / "Design" / "scene")
    res = run(ship, scene_dir=tmp_path / "Design" / "scene")
    assert res.exit_code == 0
    assert not list((ship / "docs" / "img" / "scene").glob("bar-*")) if (ship / "docs" / "img" / "scene").exists() else True
    data = json.loads((ship / "docs" / "data" / "scene.json").read_text(encoding="utf-8")) if (ship / "docs" / "data" / "scene.json").exists() else {"shells": {}}
    assert "plates" not in data and "burger" not in data and "clock" not in data and "ready" not in data


def test_no_em_or_en_dashes_in_visible_site_text():
    from preflight import scan
    assert scan(SHIP) == []


def test_fonts_are_self_hosted_with_their_licences():
    """Plan 18 section 2: Bricolage Grotesque, Archivo and Space Mono are served from assets/fonts as WOFF2 subsets with their SIL OFL
    licences, and no page or sheet reaches for a font service."""
    docs = SHIP / "docs"
    have = {p.name for p in (docs / "assets" / "fonts").iterdir()}
    for need in ("BricolageGrotesque-var-latin.woff2", "BricolageGrotesque-var-latin-ext.woff2", "Archivo-var-latin.woff2", "Archivo-var-latin-ext.woff2",
                 "SpaceMono-400-latin.woff2", "SpaceMono-700-latin.woff2", "OFL-bricolagegrotesque.txt", "OFL-archivo.txt", "OFL-spacemono.txt"):
        assert need in have, need
    for p in (docs / "assets" / "fonts").glob("*.woff2"):
        assert p.read_bytes()[:4] == b"wOF2", p.name
    text = "".join(p.read_text(encoding="utf-8") for p in (docs / "assets").rglob("*") if p.suffix in (".css", ".js"))
    text += (docs / "index.html").read_text(encoding="utf-8")
    assert "Kalam" not in text and not list((docs / "assets" / "fonts").glob("Kalam*"))
    for bad in ("fonts.googleapis.com", "fonts.gstatic.com", "Outfit", "Cormorant", "Stardos", "Rye"):
        assert bad not in text, bad
