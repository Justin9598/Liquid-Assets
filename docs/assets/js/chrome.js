// Shared page helpers: the empty-shelf page and the glossary popovers (Plan 03 section 9, restyled in Plan 18).
import { getJSON } from './data.js';
import { esc, fold } from './util.js';

/** The friendly "empty shelf" page: one box, then a way back home. */
export function emptyHTML(message = 'This shelf is empty') {
  return `<div class="wrap empty-page"><section class="box"><h1 tabindex="-1">${esc(message)}</h1><p>Nothing is standing here.</p></section><a class="btn" href="#/">Back to home</a></div>`;
}

// ---- glossary ------------------------------------------------------------------------------------------------

let glossary = null;
let popover = null;
let openBtn = null;

export async function loadGlossary() {
  if (!glossary) {
    try {
      const raw = await getJSON('glossary.json');
      glossary = new Map(Object.entries(raw).map(([k, v]) => [fold(k), { term: k, def: v }]));
    } catch { glossary = new Map(); }
  }
  return glossary;
}

export const glossaryEntry = (term) => glossary?.get(fold(term)) || null;

/** Wraps a term as a dotted-underline button when the glossary has a definition for it. */
export function termHTML(text, term = text) {
  const e = glossaryEntry(term);
  if (!e) return esc(text);
  return `<button type="button" class="gl" data-term="${esc(e.term)}" aria-expanded="false">${esc(text)}</button>`;
}

function closePopover() {
  if (popover) { popover.remove(); popover = null; }
  if (openBtn) { openBtn.setAttribute('aria-expanded', 'false'); openBtn.removeAttribute('aria-describedby'); openBtn = null; }
}

function openPopover(btn) {
  const e = glossaryEntry(btn.dataset.term);
  if (!e) return;
  closePopover();
  popover = document.createElement('div');
  popover.className = 'popover box';
  popover.id = 'gl-pop';
  popover.setAttribute('role', 'region');
  popover.setAttribute('aria-label', e.term);
  popover.innerHTML = `<strong>${esc(e.term)}</strong> ${esc(e.def)}`;
  document.body.appendChild(popover);
  btn.setAttribute('aria-expanded', 'true');
  btn.setAttribute('aria-describedby', 'gl-pop');
  openBtn = btn;
  const r = btn.getBoundingClientRect();
  const pw = popover.offsetWidth;
  const left = Math.min(Math.max(8, r.left + r.width / 2 - pw / 2), window.innerWidth - pw - 8);
  popover.style.left = `${left + window.scrollX}px`;
  popover.style.top = `${r.bottom + window.scrollY + 8}px`;
}

let wired = false;
export function wireGlossary() {
  if (wired) return;
  wired = true;
  document.addEventListener('click', (ev) => {
    const btn = ev.target.closest?.('button.gl');
    if (btn) {
      if (btn === openBtn) closePopover(); else openPopover(btn);
      return;
    }
    if (popover && !ev.target.closest('.popover')) closePopover();
  });
  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape' && popover) { const b = openBtn; closePopover(); b?.focus(); }
  });
  window.addEventListener('hashchange', closePopover);
}
export { closePopover };
