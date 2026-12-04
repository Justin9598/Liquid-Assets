"""Rule-based flavour estimates (Plan 20 section 1.3).

    python build/tools/estimate_flavours.py            write content/flavours.json
    python build/tools/estimate_flavours.py --report   print the histograms and sample drinks, write nothing

Every drink without a `researched` or `owner` entry gets an `estimate` entry (an existing estimate is recomputed). An
entry the owner or the researcher has set is never touched. Reads the ledger read-only.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHIP = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))

from liquid import flavours as F, model  # noqa: E402
from liquid.common import Issues  # noqa: E402
from liquid.ledger import load_ledger  # noqa: E402

SAMPLES = ["dassai-blue-type-50-junmai-daiginjo", "kokuryu", "hakkaisan", "ardbeg", "mikkeller", "against-the-grain",
           "zao-junmai-daiginjo-k-omachi", "wry-makgeolli", "yuho-ufo-kioke-junmai-muroka-nama-genshu", "kujira"]


def load_drinks(root=SHIP):
    issues = Issues()
    ledger = load_ledger(Path(root).parent / "Drinks Ledger.xlsx", issues)
    drinks = model.combine_drinks(ledger, issues)
    model.join_details(ledger, drinks, issues)
    model.classify(ledger, drinks, issues)
    return drinks


def merged(drinks, existing):
    """The new file content: kept entries as they are, estimates recomputed, missing drinks added."""
    out = {}
    for d in drinks:
        old = existing.get(d["id"])
        if isinstance(old, dict) and F.RANK.get(old.get("source"), -1) > F.RANK["estimate"]:
            out[d["id"]] = old
            continue
        scores, basis = F.estimate(d)
        out[d["id"]] = {**scores, "source": "estimate", "basis": basis}
    return out


def histograms(entries):
    return {s: Counter(e[s] for e in entries.values()) for s in F.SCALES}


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    drinks = load_drinks()
    path = SHIP / "content" / "flavours.json"
    existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    existing = {k: v for k, v in existing.items() if not k.startswith("_")}
    out = merged(drinks, existing)
    if "--report" not in argv:
        doc = {"_readme": "Flavour profiles for the quiz (Plan 20). Six scores from 1 to 5 per drink ID, `source` "
                          "(estimate, researched or owner) and a private `basis` that is never published. "
                          "build/tools/estimate_flavours.py writes the estimates and never overwrites a researched or "
                          "owner entry. To override a drink, set its numbers and `source` to \"owner\"."}
        doc.update(out)
        lines = ["{", f' "_readme": {json.dumps(doc["_readme"], ensure_ascii=False)},']
        items = list(out.items())
        for i, (k, v) in enumerate(items):
            lines.append(f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" + ("," if i < len(items) - 1 else ""))
        lines.append("}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {path} ({len(out)} drinks)")
    H = histograms(out)
    print("histograms (score: drinks)")
    for s in F.SCALES:
        print(f"  {s:6}", "  ".join(f"{k}:{H[s].get(k, 0):3}" for k in range(1, 6)))
    by_id = {d["id"]: d for d in drinks}
    print("samples")
    for sid in SAMPLES:
        hit = by_id.get(sid) or next((d for d in drinks if sid in d["id"]), None)
        if hit:
            e = out[hit["id"]]
            print(f"  {hit['name'][:50]:50} " + " ".join(f"{s}={e[s]}" for s in F.SCALES))


if __name__ == "__main__":
    main(sys.argv[1:])
