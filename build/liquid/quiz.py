"""The quiz content (Plan 20 section 2): content/quiz.json -> docs/data/quiz.json, with the lint that keeps drink words out of it.

  E14  a banned word in a question or an answer
  E04  a malformed question, answer, nudge or archetype (the same code every other content file uses)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .flavours import SCALES

QUESTIONS_PER_RUN = 8
MIN_COVER = 2                         # every scale is nudged by at least this many of the 8 questions drawn


def words(text):
    return re.findall(r"[a-z']+", str(text).casefold().replace("\u2019", "'"))


def load_quiz(content_dir, issues, icons_dir=None):
    """The validated quiz as {questions, archetypes, banned}, or None when the file is missing or broken."""
    path = Path(content_dir) / "quiz.json"
    if not path.exists():
        issues.warn("W20", "content/quiz.json not found; the quiz page has no questions")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        issues.error("E04", f"content/quiz.json is not valid JSON: {exc}")
        return None
    banned = {w.casefold() for w in data.get("banned", [])}
    errs = []
    qs, seen = [], set()
    for q in data.get("questions", []):
        qid = q.get("id")
        if not qid or qid in seen or not q.get("text"):
            errs.append(f"question '{qid}' needs a unique id and text")
            continue
        seen.add(qid)
        answers = q.get("answers") or []
        if len(answers) != 4:
            errs.append(f"question '{qid}' needs exactly 4 answers")
        for text in [q["text"]] + [a.get("text", "") for a in answers]:
            hit = sorted(set(words(text)) & banned)
            if hit:
                issues.error("E14", f"quiz text '{text}' (question '{qid}') uses the banned word(s): {', '.join(hit)}")
        out = []
        for a in answers:
            nudge = a.get("nudge") or {}
            bad = [k for k, v in nudge.items() if k not in SCALES or not isinstance(v, int) or isinstance(v, bool) or not -2 <= v <= 2 or v == 0]
            if bad or not 1 <= len(nudge) <= 3:
                errs.append(f"question '{qid}', answer '{a.get('text')}': nudges must be 1 to 3 scales, each -2 to +2 ({bad or len(nudge)})")
            icon = a.get("icon")
            if not icon or (icons_dir is not None and not (Path(icons_dir) / f"{icon}.svg").exists()):
                errs.append(f"question '{qid}', answer '{a.get('text')}': icon '{icon}' is not in docs/assets/icons")
            out.append({"text": a.get("text"), "icon": icon, "nudge": nudge})
        qs.append({"id": qid, "text": q["text"], "answers": out})
    if len(qs) < QUESTIONS_PER_RUN:
        errs.append(f"the pool has {len(qs)} questions; at least {QUESTIONS_PER_RUN} are needed")
    arcs = []
    for a in data.get("archetypes", []):
        c = a.get("centre") or {}
        if not a.get("id") or not a.get("name") or len(a.get("lines") or []) != 2 or set(c) != set(SCALES) \
                or not all(isinstance(v, int) and 1 <= v <= 5 for v in c.values()):
            errs.append(f"archetype '{a.get('id')}' needs an id, a name, two lines and a centre of six scores from 1 to 5")
            continue
        arcs.append({"id": a["id"], "name": a["name"], "centre": {s: c[s] for s in SCALES}, "lines": a["lines"]})
    if not arcs:
        errs.append("no archetypes")
    for e in errs:
        issues.error("E04", f"content/quiz.json: {e}")
    return {"questions": qs, "archetypes": arcs, "banned": sorted(banned)}
