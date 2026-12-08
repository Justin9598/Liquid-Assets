"""Shared helpers: text normalisation, slugs and the issue collector."""
from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlparse

_WS = re.compile(r"\s+")


def is_web_url(url, *, https_only=False):
    """True for a full web address: http:// or https:// (only https:// when `https_only`) with a host and no spaces (Plan 23 section 1).

    The one check behind E11, E12 and E16, so a link the page script turns into an href is a web address and nothing else
    (not javascript:, data:, ftp: or a bare host name)."""
    if not isinstance(url, str) or not url.strip() or url != url.strip() or any(c.isspace() for c in url):
        return False
    try:
        u = urlparse(url)
        host = u.hostname
    except ValueError:
        return False
    return u.scheme in (("https",) if https_only else ("http", "https")) and bool(host)


def clean(value):
    """Trim, collapse whitespace, NFC-normalise. Empty strings become None.

    Non-string values are returned unchanged (numbers, dates)."""
    if value is None:
        return None
    if isinstance(value, str):
        text = unicodedata.normalize("NFC", value)
        text = _WS.sub(" ", text.replace(" ", " ")).strip()
        return text or None
    return value


def clean_paragraphs(value):
    """Like clean(), but for text written in paragraphs: each line is trimmed, runs of spaces collapse and NFC applies, the line
    breaks stay, and three or more newlines become two. Empty text becomes None."""
    if value is None:
        return None
    if not isinstance(value, str):
        return value
    flat = value.replace("\r\n", "\n").replace("\r", "\n")
    lines = [_WS.sub(" ", unicodedata.normalize("NFC", ln.replace(" ", " "))).strip() for ln in flat.split("\n")]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip("\n")
    return text or None


def strip_accents(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def norm_key(text) -> str:
    """Case, accent, spacing and punctuation insensitive comparison key."""
    if text is None:
        return ""
    text = strip_accents(str(text)).casefold()
    return "".join(ch for ch in text if ch.isalnum())


def slugify(text, fallback="x") -> str:
    text = strip_accents(str(text or "")).casefold()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or fallback


def sort_key(text) -> tuple:
    """Name A-Z ordering that ignores case and accents."""
    return (strip_accents(str(text or "")).casefold(), str(text or ""))


class Issues:
    """Collects warnings (W..), info (I..) and errors (E..)."""

    def __init__(self):
        self.items = []  # dicts: level, code, message, sheet, row, drink
        self._once = set()

    def add(self, level, code, message, sheet=None, row=None, drink=None):
        self.items.append({"level": level, "code": code, "message": message,
                           "sheet": sheet, "row": row, "drink": drink})

    def warn(self, code, message, sheet=None, row=None, drink=None):
        self.add("warning", code, message, sheet, row, drink)

    def info(self, code, message, sheet=None, row=None, drink=None):
        self.add("info", code, message, sheet, row, drink)

    def error(self, code, message, sheet=None, row=None, drink=None):
        self.add("error", code, message, sheet, row, drink)

    def warn_once(self, key, code, message, **kw):
        if key in self._once:
            return
        self._once.add(key)
        self.warn(code, message, **kw)

    @property
    def errors(self):
        return [i for i in self.items if i["level"] == "error"]

    @property
    def warnings(self):
        return [i for i in self.items if i["level"] == "warning"]

    def by_code(self, level=None):
        out = {}
        for i in self.items:
            if level and i["level"] != level:
                continue
            out.setdefault(i["code"], []).append(i)
        return dict(sorted(out.items()))

    def counts(self, level):
        return {code: len(v) for code, v in self.by_code(level).items()}


class BuildError(Exception):
    """Fatal problem (cannot continue)."""
