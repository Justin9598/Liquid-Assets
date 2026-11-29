"""Share image and PNG favicon (Plan 06 section 8, restyled in Plan 18), drawn at build time with Pillow.

The share image is the site's Neo-Brutalist look in one frame: the cool paper ground, the ink "LIQUID ASSETS" block with a hard offset
shadow, and the seven category colours as flat blocks with ink borders. Type is Bricolage Grotesque and Space Mono (SIL OFL), kept as
TTFs in build/fonts for the build only. Everything is deterministic, so the same inputs give the same bytes.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
PAPER, CARD, INK, ACCENT = (233, 236, 239), (250, 251, 252), (21, 23, 26), (255, 90, 78)
CATS = [("Sake", (255, 107, 91)), ("Fermented", (247, 201, 72)), ("Umeshu", (255, 158, 199)), ("Liqueur", (255, 159, 67)),
        ("Wine", (180, 156, 255)), ("Spirits", (100, 173, 255)), ("Cocktails", (79, 212, 140))]
BORDER, OFF = 6, 12


def _display(path: Path, size: int, weight: int = 800):
    f = ImageFont.truetype(str(path), size)
    try:
        axes = f.get_variation_axes()                       # optical size, weight, width: set each to what we want
        vals = []
        for a in axes:
            name = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
            vals.append(min(max(weight, a["minimum"]), a["maximum"]) if "eight" in name else (a["maximum"] if "ptical" in name else a["default"]))
        f.set_variation_by_axes(vals)
    except (OSError, AttributeError):
        pass
    return f


def _block(d: ImageDraw.ImageDraw, box, fill, shadow=True):
    x0, y0, x1, y1 = box
    if shadow:
        d.rectangle([x0 + OFF, y0 + OFF, x1 + OFF, y1 + OFF], fill=INK)
    d.rectangle(box, fill=fill, outline=INK, width=BORDER)


def share_image(display_font: Path, mono_font: Path) -> Image.Image:
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    big = _display(display_font, 150)
    mono = ImageFont.truetype(str(mono_font), 30)
    # the mark: an ink block with LIQUID in paper and ASSETS in the accent
    x0, y0 = 70, 70
    wl = d.textlength("LIQUID ", font=big)
    wa = d.textlength("ASSETS", font=big)
    box = (x0, y0, x0 + int(wl + wa) + 70, y0 + 190)
    _block(d, box, INK)
    d.text((x0 + 35, y0 + 8), "LIQUID ", font=big, fill=PAPER)
    d.text((x0 + 35 + wl, y0 + 8), "ASSETS", font=big, fill=ACCENT)
    d.text((x0 + 4, y0 + 236), "Every bottle, logged.", font=_display(display_font, 62), fill=INK)
    d.text((x0 + 4, y0 + 318), "A personal drinks log. Mostly sake.", font=mono, fill=(75, 80, 88))
    # the seven category colours as a row of flat blocks
    n = len(CATS)
    gap = 18
    bw = (W - 2 * 70 - OFF - gap * (n - 1)) // n
    by = 470
    small = ImageFont.truetype(str(mono_font), 20)
    for i, (name, col) in enumerate(CATS):
        bx = 70 + i * (bw + gap)
        _block(d, (bx, by, bx + bw, by + 100), col)
        d.text((bx + 12, by + 62), name, font=small, fill=INK)
    return img


def favicon_image() -> Image.Image:
    size, s = 192, 4
    img = Image.new("RGBA", (size * s, size * s), PAPER + (255,))
    d = ImageDraw.Draw(img)
    u = size * s / 64
    d.rectangle([14 * u, 14 * u, 58 * u, 58 * u], fill=INK)                              # the hard shadow
    d.rectangle([8 * u, 8 * u, 52 * u, 52 * u], fill=ACCENT, outline=INK, width=int(4 * u))
    return img.resize((size, size), Image.LANCZOS)


def _save_if_changed(img, path):
    buf = BytesIO()
    img.save(buf, format="PNG", optimize=False)
    data = buf.getvalue()
    path = Path(path)
    if path.exists() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def generate(docs_dir, font_dir):
    """Write docs/assets/og-image.png and docs/favicon.png. Skipped when the fonts are not there."""
    docs_dir, font_dir = Path(docs_dir), Path(font_dir)
    display, mono = font_dir / "BricolageGrotesque.ttf", font_dir / "SpaceMono-Bold.ttf"
    if not display.exists() or not mono.exists():
        return []
    written = []
    if _save_if_changed(share_image(display, mono), docs_dir / "assets" / "og-image.png"):
        written.append("assets/og-image.png")
    if _save_if_changed(favicon_image(), docs_dir / "favicon.png"):
        written.append("favicon.png")
    return written
