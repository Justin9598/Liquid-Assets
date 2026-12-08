"""Plan 23 section 3: the Content-Security-Policy tag is written by the build, matches the inline scripts, and is checked."""
import re
import sys
from pathlib import Path

SHIP = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SHIP / "build" / "tools"))

from liquid import assets   # noqa: E402

PAGE = '<!doctype html><html><head><meta charset="utf-8">\n<!-- build:csp -->\n<!-- /build:csp -->\n<!-- build:assets -->\n<!-- /build:assets -->\n</head><body></body></html>\n'
NF = '<!doctype html><html><head><meta charset="utf-8">\n<!-- build:csp -->\n<!-- /build:csp -->\n</head><body><script>\n var a = 1;\n</script></body></html>\n'


def site(tmp_path):
    (tmp_path / "assets" / "js").mkdir(parents=True)
    (tmp_path / "assets" / "js" / "main.js").write_text("export {};\n", encoding="utf-8")
    (tmp_path / "index.html").write_text(PAGE, encoding="utf-8")
    (tmp_path / "404.html").write_text(NF, encoding="utf-8")
    return tmp_path


def tag(text):
    return re.search(r'content="([^"]*)"', text[text.index("build:csp"):]).group(1)


def test_the_build_writes_the_import_map_hash_and_the_check_agrees(tmp_path):
    docs = site(tmp_path)
    assets.stamp(docs)
    index = (docs / "index.html").read_text(encoding="utf-8")
    body = re.search(r'<script type="importmap">(.*?)</script>', index, re.S).group(1)
    assert assets.script_hash(body) in tag(index)
    assert assets.verify_csp(docs) == []
    assert "script-src 'self'" in tag(index) and "unsafe-eval" not in tag(index) and "frame-ancestors" not in tag(index)


def test_404_gets_its_own_hash_and_a_policy_that_loads_nothing(tmp_path):
    docs = site(tmp_path)
    assets.stamp(docs)
    nf = (docs / "404.html").read_text(encoding="utf-8")
    assert assets.script_hash("\n var a = 1;\n") in tag(nf)
    assert tag(nf).startswith("default-src 'none'")


def test_a_stale_or_missing_tag_is_reported(tmp_path):
    docs = site(tmp_path)
    assets.stamp(docs)
    index = docs / "index.html"
    index.write_text(index.read_text(encoding="utf-8").replace("<script type=\"importmap\">", "<script type=\"importmap\">\n ", 1), encoding="utf-8")
    assert any("does not match" in p for p in assets.verify_csp(docs))
    nf = docs / "404.html"
    nf.write_text(re.sub(r"<!-- build:csp -->.*?<!-- /build:csp -->", "", nf.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")
    assert any("no Content-Security-Policy tag" in p for p in assets.verify_csp(docs))


def test_crlf_in_the_page_does_not_change_the_hash(tmp_path):
    docs = site(tmp_path)
    assets.stamp(docs)
    nf = docs / "404.html"
    nf.write_bytes(nf.read_bytes().replace(b"\n", b"\r\n"))
    assert assets.script_hash("\n var a = 1;\n") in tag(nf.read_text(encoding="utf-8"))


def test_the_real_pages_carry_a_matching_policy():
    assert assets.verify_csp(SHIP / "docs") == []
    index = (SHIP / "docs" / "index.html").read_text(encoding="utf-8")
    assert "https://tiles.openfreemap.org" in tag(index) and "blob:" not in tag(index)
