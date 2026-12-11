"""A hand-set photoCrop in content/photo-map.json keeps a shop price tag out of every published copy of a photo (web and thumb)."""
import json
import sys
from pathlib import Path

from PIL import Image

SHIP = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SHIP / "build" / "tools"))

from liquid import images as I          # noqa: E402
from liquid.common import Issues         # noqa: E402
from liquid.photos import build_photo_map  # noqa: E402

TAG = (255, 0, 0)


def photo():
    """A 400x800 grey photo with a red 'tag' in the top right corner."""
    im = Image.new("RGB", (400, 800), (90, 90, 90))
    for x in range(260, 400):
        for y in range(0, 160):
            im.putpixel((x, y), TAG)
    return im


def has_tag(im):
    px = im.convert("RGB").load()
    return any(px[x, y][0] > 200 and px[x, y][1] < 60 for x in range(im.width) for y in range(im.height))


def test_web_and_thumb_start_from_the_photo_crop_and_the_label_is_untouched():
    pc = [0, 0.25, 1, 0.75]
    jobs = I.plan_outputs({"d": {"front": "d.jpg", "labelStatus": "ok", "labelCrop": [0.1, 0.5, 0.5, 0.3], "thumbCrop": None, "photoCrop": pc}})
    by = {j["type"]: j for j in jobs}
    assert by["web"]["pcrop"] == pc and by["thumb"]["pcrop"] == pc and "pcrop" not in by["label"]
    assert has_tag(photo())
    for kind in ("web", "thumb"):
        out, _ = I.render(photo(), by[kind])
        assert not has_tag(out), kind
    label, _ = I.render(photo(), by["label"])
    assert label.size == (200, 240)                       # the label crop is still measured on the whole photo


def test_without_a_photo_crop_nothing_changes_and_the_image_hash_is_the_old_one():
    job = {"out": "img/web/d-1.webp", "src": "d.jpg", "type": "web", "crop": None, "pcrop": None, "id": "d"}
    old = {k: v for k, v in job.items() if k != "pcrop"}
    assert I._job_hash(job, "abc") == I._job_hash(old, "abc")
    assert I._job_hash({**job, "pcrop": [0, 0.25, 1, 0.75]}, "abc") != I._job_hash(job, "abc")
    out, _ = I.render(photo(), job)
    assert out.size == (400, 800) and has_tag(out)


def test_a_thumb_crop_and_a_photo_crop_together_use_their_overlap():
    job = {"out": "t", "src": "d.jpg", "type": "thumb", "crop": [0, 0, 1, 0.5], "pcrop": [0, 0.25, 1, 0.75], "id": "d"}
    out, _ = I.render(photo(), job)
    assert not has_tag(out)
    assert I._intersect([0, 0, 1, 0.5], [0, 0.25, 1, 0.75]) == [0, 0.25, 1, 0.25]


def test_a_bad_photo_crop_is_an_error(tmp_path):
    issues = Issues()
    drinks = [{"id": "d", "name": "D"}]
    build_photo_map(drinks, ["d.jpg"], {"d": {"front": "d.jpg", "photoCrop": [0, 0.5, 1, 0.9]}}, issues)
    assert [i["code"] for i in issues.items] == ["E04"]


def test_the_real_photo_crops_are_recorded_and_applied_to_the_published_copies():
    pm = json.loads((SHIP / "content" / "photo-map.json").read_text(encoding="utf-8"))
    ids = ["kuromatsu-hakushika-junmai-taruzake", "hakutsuru-junmai-daiginjo", "shochikubai-shirakabegura-mio", "suntory-sui-gin", "suntory-kakubin"]
    for did in ids:
        x, y, w, h = pm[did]["photoCrop"]
        web = Image.open(SHIP / "docs" / "img" / "web" / f"{did}-1.webp")
        assert abs(web.width / web.height - (w * 1441) / (h * 2560)) < 0.01, did          # the published copy has the cropped shape
