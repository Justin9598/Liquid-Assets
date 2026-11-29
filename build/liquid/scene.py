"""Bottle shells (Plan 15, kept by Plan 18): convert the owner's Gemini shell sheets from Design/scene/ into docs/img/scene/.

Each shell becomes WebP at 1x and 2x with metadata stripped (Plan 05 S8). The originals are only read: nothing is copied into Ship/
except the converted outputs, and `Design/` is never written. The result is data/scene.json: the shells with their label rectangles
and files, which the drink cards and the drink page use to stand a bottle on a flat category-colour panel when a drink has no photo.
The bar plates, the burger and the clock of the earlier illustrated site are retired (Plan 18 section 4).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image

from . import shells as shells_mod

SHELLS_SUBDIR = "shells"                 # Design/scene/shells/ holds the Gemini sheets (Plan 15 section 2)
EXTENSIONS = (".png", ".webp")          # the owner may deliver either, for every file (Plan 01 section 15.2)
SETTINGS_VERSION = 3
SHEET_SCALES = ("1x", "2x")            # 2x is the cell's own size, 1x is half of it (Plan 07 section 2.2)


def find_source(src_dir: Path, stem: str):
    """The file for a scene image, accepting .png or .webp."""
    for ext in EXTENSIONS:
        p = Path(src_dir) / (stem + ext)
        if p.exists():
            return p
    return None


def _hash(path: Path) -> str:
    h = hashlib.sha1()
    h.update(path.read_bytes())
    return h.hexdigest()


def _clean(im: Image.Image, alpha: bool) -> Image.Image:
    """Fresh pixels only: no EXIF, XMP or ICC can survive."""
    im = im.convert("RGBA" if alpha else "RGB")
    return Image.frombytes(im.mode, im.size, im.tobytes())


def _load_cache(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def shell_sheet_paths(src_dir, cfg):
    """{source key: path} for every sheet that exists in Design/scene/shells/ (a missing sheet just leaves its shells out)."""
    out = {}
    for name, meta in (cfg.get("sources") or {}).items():
        p = Path(src_dir) / SHELLS_SUBDIR / meta["file"]
        if p.exists():
            out[name] = p
    return out


def check_shell_sources(cfg, src_dir, issues):
    """W29: a sheet has changed size since its crops were measured, or a crop falls outside its sheet."""
    paths = shell_sheet_paths(src_dir, cfg)
    sizes = {}
    for name, meta in (cfg.get("sources") or {}).items():
        if name not in paths:
            continue
        with Image.open(paths[name]) as im:
            sizes[name] = list(im.size)
        if sizes[name] != list(meta["size"]):
            issues.warn("W29", f"A shell sheet changed size ({meta['file']}: {meta['size'][0]}x{meta['size'][1]} when measured, "
                               f"{sizes[name][0]}x{sizes[name][1]} now). Measure its crop boxes and polygons again "
                               "(build/tools/measure_shell_cells.py, then derive_shell_masks.py --force)")
    for key, spec in cfg["shells"].items():
        size = sizes.get(spec["source"])
        if size is None:
            continue
        x0, y0, x1, y1 = spec["crop"]
        if x0 < 0 or y0 < 0 or x1 > size[0] or y1 > size[1]:
            issues.warn("W29", f"Shell '{key}': its crop box {spec['crop']} falls outside its source sheet ({size[0]}x{size[1]})")


def convert(src_dir, docs_dir, cache_path, force=False, write=True, shells_cfg=None):
    """Returns (info, signatures, stats). `info` is {} when the folder has no usable images.

    `shells_cfg` is the parsed content/shells.json: when the sheet it names exists, its cells are cut into shells
    (Plan 07 section 2)."""
    src_dir, docs_dir = Path(src_dir), Path(docs_dir)
    out_dir = docs_dir / "img" / "scene"
    cache = {} if force else _load_cache(cache_path)
    new_cache = {}
    stats = {"encoded": 0, "skipped": 0, "deleted": 0}
    sigs = []
    info = {"shells": {}}
    wanted = set()

    def need(rel, src_hash, params, make):
        """Encode `rel` unless the cache already holds the same source and settings."""
        key = json.dumps([SETTINGS_VERSION, src_hash, params], sort_keys=True)
        sig = hashlib.sha1(key.encode()).hexdigest()
        wanted.add(rel)
        sigs.append(f"{rel}:{sig}")
        target = docs_dir / rel
        if cache.get(rel) == sig and target.exists():
            new_cache[rel] = sig
            stats["skipped"] += 1
            return
        if not write:
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        make(target)
        new_cache[rel] = sig
        stats["encoded"] += 1

    if shells_cfg:
        sheet_paths = shell_sheet_paths(src_dir, shells_cfg)
        usable = {k: sp for k, sp in shells_cfg["shells"].items() if sp["source"] in sheet_paths}
        if usable:
            digest = hashlib.sha1(json.dumps(shells_cfg, sort_keys=True).encode())
            for name in sorted(sheet_paths):
                digest.update(_hash(sheet_paths[name]).encode())
            sh_hash = digest.hexdigest()
            cut_cache = {}

            def cut():
                if "all" not in cut_cache:
                    cut_cache["all"] = shells_mod.cut_all(sheet_paths, {"shells": usable})
                return cut_cache["all"]

            for key, spec in usable.items():
                x0, y0, x1, y1 = spec["crop"]
                w_nat, h_nat = x1 - x0, y1 - y0
                files = {}
                for scale in SHEET_SCALES:
                    h_out = h_nat if scale == "2x" else round(h_nat / 2)
                    w_out = round(w_nat * h_out / h_nat)
                    rel = f"img/scene/shell-{key}@{scale}.webp"

                    def make(target, key=key, w_out=w_out, h_out=h_out):
                        im = _clean(cut()[key], alpha=True)
                        if im.size != (w_out, h_out):
                            im = im.resize((w_out, h_out), Image.LANCZOS)
                        im.save(target, format="WEBP", quality=90, method=4)

                    need(rel, sh_hash, ["sheet", key, scale, h_out], make)
                    files[scale] = rel
                entry = shells_mod.manifest_entry(spec)
                entry.update({"aspect": round(w_nat / h_nat, 5), "files": files, "fromSheet": True})
                info["shells"][key] = entry

    if write:
        if out_dir.exists():
            for f in out_dir.iterdir():
                rel = f"img/scene/{f.name}"
                if f.is_file() and rel not in wanted:
                    f.unlink()
                    stats["deleted"] += 1
        Path(cache_path).parent.mkdir(parents=True, exist_ok=True)
        Path(cache_path).write_text(json.dumps(new_cache, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return info, sigs, stats


def _frac(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1


def validate_shells(cfg, issues):
    """E04 when content/shells.json is malformed. Returns True when usable."""
    ok = True

    def bad(msg):
        nonlocal ok
        issues.error("E04", f"content/shells.json: {msg}")
        ok = False

    shells = cfg.get("shells")
    if not isinstance(shells, dict) or not shells:
        bad("'shells' must list at least one shell")
        return False
    for key, s in shells.items():
        crop = s.get("crop")
        if not (isinstance(crop, list) and len(crop) == 4 and all(isinstance(v, int) for v in crop)
                and crop[2] > crop[0] and crop[3] > crop[1]):
            bad(f"{key}.crop must be [x0, y0, x1, y1] in whole sheet pixels")
            continue
        if s.get("source") not in (cfg.get("sources") or {}):
            bad(f"{key}.source must name one of the 'sources' sheets")
        sc = s.get("scale", 1.0)
        if not (isinstance(sc, (int, float)) and not isinstance(sc, bool) and 0 < sc <= 1.5):
            bad(f"{key}.scale must be a number above 0 and at most 1.5")
        if s.get("mode") not in ("opaque", "glass"):
            bad(f"{key}.mode must be 'opaque' or 'glass'")
        if s.get("labelBlend", "normal") not in ("normal", "multiply"):
            bad(f"{key}.labelBlend must be 'normal' or 'multiply'")
        ls = s.get("labelSheet")
        if ls is not None and not (isinstance(ls, list) and len(ls) == 4 and crop[0] <= ls[0] < ls[2] <= crop[2]
                                   and crop[1] <= ls[1] < ls[3] <= crop[3]):
            bad(f"{key}.labelSheet must be a rectangle inside the crop, or null")
        poly = s.get("maskPolygon")
        if poly is not None and not (isinstance(poly, list) and len(poly) >= 3 and all(
                isinstance(p, list) and len(p) == 2 for p in poly)):
            bad(f"{key}.maskPolygon must be a list of at least 3 [x, y] points")
        sh = s.get("shadow")
        if sh is not None and not (isinstance(sh, dict) and all(_frac(sh.get(k)) for k in ("w", "h", "opacity"))):
            bad(f"{key}.shadow needs w, h and opacity fractions")
    return ok


def merge(info):
    """data/scene.json: the converted shells. A shell comes only from a sheet (content/shells.json), with the sheet's own measurements."""
    out = {"version": 2, "shells": {}}
    for key, conv in info.get("shells", {}).items():
        if conv.get("fromSheet"):
            out["shells"][key] = {k: v for k, v in conv.items() if k != "fromSheet"}
    return out
