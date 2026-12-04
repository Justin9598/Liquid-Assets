"""The Plan 20 screenshots in reports/plan20/: a question, the result and a shared result at 1440 and 390 in light and dark, and the flavour shape
at 280, 160 and 64 px in light and dark.   python build/tools/shots_plan20.py"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp import Browser  # noqa: E402
import smoke_brutal as sb  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "plan20"
RESULT = "61ofCLiG"                  # a fixed set of answers
SHARED = "0w5Hm9Lq"                  # a second set, opened as a shared link
SHEET = r"""
(async () => {
  const { raysSVG } = await import('./assets/js/rays.js');
  const a = { sweet: 4, body: 2, zing: 5, aroma: 3, fizz: 1, funk: 3 };
  const b = { sweet: 2, body: 5, zing: 3, aroma: 4, fizz: 3, funk: 2 };
  const cell = (label, svg) => `<figure style="margin:0;display:grid;gap:10px;justify-items:center"><figcaption style="font:400 13px var(--mono);color:var(--muted)">${label}</figcaption>${svg}</figure>`;
  const box = (inner) => `<div class="box" style="padding:22px;display:grid;gap:18px;justify-items:center">${inner}</div>`;
  const el = document.createElement('div');
  el.style.cssText = 'position:fixed;inset:0;z-index:999;background:var(--bg);padding:28px;display:flex;gap:28px;flex-wrap:wrap;align-content:flex-start;overflow:auto';
  el.innerHTML = box(cell('280 px, researched', raysSVG(a, { size: 280 })) + cell('280 px, estimated', raysSVG(a, { size: 280, estimated: true })))
    + box(cell('160 px, researched', raysSVG(b, { size: 160 })) + cell('160 px, estimated', raysSVG(b, { size: 160, estimated: true })))
    + box(cell('64 px', raysSVG(a, { size: 64 })) + cell('64 px, estimated', raysSVG(a, { size: 64, estimated: true })) + cell('64 px, drink marked', raysSVG(a, { size: 64, mark: b })) + cell('40 px, filled only', raysSVG(a, { size: 40 })));
  document.body.append(el);
})()
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srv, base = sb.serve(ROOT / "docs")
    with Browser() as b:
        for scheme in ("light", "dark"):
            for w, h, mob in ((1440, 900, False), (390, 844, True)):
                page = b.page(w, h, mobile=mob, scheme=scheme)
                page.goto(f"{base}/#/quiz", settle=True)
                sb.wait_ready(page)
                page.eval("document.querySelector('#quiz-go').click()")
                time.sleep(0.5)
                page.screenshot(str(OUT / f"question-{w}-{scheme}.png"))
                page.goto(f"{base}/#/quiz/r/{RESULT}", settle=True)
                sb.wait_ready(page)
                time.sleep(0.8)
                page.screenshot(str(OUT / f"result-{w}-{scheme}.png"), full=True)
                page.goto(f"{base}/#/quiz/r/{SHARED}", settle=True)
                sb.wait_ready(page)
                time.sleep(0.8)
                page.screenshot(str(OUT / f"shared-{w}-{scheme}.png"), full=True)
                for name, route in (("drink-estimated", "drink/zao-junmai-daiginjo-k-omachi"), ("drink-researched", "drink/wataibune-terroir-ohta-valley")):
                    page.goto(f"{base}/#/{route}", settle=True)
                    sb.wait_ready(page)
                    time.sleep(0.6)
                    page.eval("document.querySelector('.spec--flavour')?.scrollIntoView({block: 'center'})")
                    time.sleep(0.4)
                    page.screenshot(str(OUT / f"{name}-{w}-{scheme}.png"))
                page.close()
            page = b.page(1000, 900, scheme=scheme)
            page.goto(f"{base}/#/about", settle=True)
            sb.wait_ready(page)
            page.eval(SHEET, await_promise=True)
            time.sleep(0.5)
            page.screenshot(str(OUT / f"shape-sizes-{scheme}.png"))
            page.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
