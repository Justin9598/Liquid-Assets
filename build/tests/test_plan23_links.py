"""Plan 23 section 1: E16 (maker Website), the shared web-address check and safeUrl() in the page script."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SHIP = Path(__file__).resolve().parents[2]
JS = SHIP / "docs" / "assets" / "js"
sys.path.insert(0, str(SHIP / "build" / "tools"))

from liquid.common import Issues, is_web_url    # noqa: E402
from liquid.producers import check_website      # noqa: E402

BAD = ["javascript:alert(1)", "data:text/html,x", "ftp://x", "example.com", "https://", "http:///x", "", " https://a.example",
       "https://a.example/x y", "//a.example", "mailto:a@b.example", "JAVASCRIPT:alert(1)"]
GOOD = ["https://a.example", "http://b.example/x?y=1#z", "HTTPS://A.EXAMPLE/"]


def test_the_shared_check_accepts_only_full_web_addresses():
    assert all(is_web_url(u) for u in GOOD)
    assert not any(is_web_url(u) for u in BAD)
    assert not is_web_url(None) and not is_web_url(5)
    assert is_web_url("https://a.example", https_only=True) and not is_web_url("http://a.example", https_only=True)


@pytest.mark.parametrize("bad", ["javascript:alert(1)", "data:text/html,x", "ftp://x", "example.com"])
def test_e16_stops_the_build_for_a_website_that_is_not_http_or_https(bad):
    issues = Issues()
    check_website("Maker", bad, issues)
    assert [i["code"] for i in issues.items] == ["E16"]
    assert issues.errors


def test_e16_lets_good_and_empty_websites_through_including_plain_http():
    issues = Issues()
    for u in ("https://a.example", "http://old.example/", None, ""):
        check_website("Maker", u, issues)
    assert not issues.items


@pytest.mark.skipif(not shutil.which("node"), reason="no node")
def test_safeurl_drops_every_unsafe_address_and_keeps_web_addresses():
    script = (f"const {{ safeUrl }} = await import('file:///' + {json.dumps((JS / 'util.js').as_posix())});\n"
              f"const bad = {json.dumps(BAD)}; const good = {json.dumps(GOOD)};\n"
              "console.log(JSON.stringify({ bad: bad.map(safeUrl), good: good.map(safeUrl), none: [safeUrl(null), safeUrl(undefined), safeUrl(5)] }));")
    r = subprocess.run([shutil.which("node"), "--input-type=module", "-e", script], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert all(x == "" for x in out["bad"]) and all(x == "" for x in out["none"])
    assert out["good"] == GOOD
