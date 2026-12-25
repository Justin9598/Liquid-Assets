// Spec cards (Plan 18 sections 3.2 and 3.4): a big number or word, a label and a one-line meaning. The polishing ratio draws a rice grain
// with a core of the same shape scaled by the square root of the ratio (Plan 19 section 1); the SMV draws the sweet-to-dry scale (-15 to +15) with a pin. Everything else is a
// plain card. Used by the home page's feature and by the drink page.
import { termHTML } from './chrome.js';
import { RAYS, raysSVG } from './rays.js';
import { esc, num } from './util.js';

const MINUS = '-';           // a plain hyphen-minus: the type has no separate sign glyph, and no dashes are used in visible text
const signed = (v) => `${v > 0 ? '+' : v < 0 ? MINUS : ''}${num(Math.abs(v))}`;

/** One line on what a spec means, for the labels we know. Others get no line rather than a guess. */
const WHY = {
  ABV: () => 'Alcohol by volume.',
  Acidity: () => 'Higher feels brighter and sharper on the tongue.',
  Yeast: () => 'The strain that ferments the rice.',
  Rice: () => 'The rice variety it was brewed from.',
  Grade: () => 'How the sake is classed by polish and additions.',
  Colour: () => 'The wine\'s colour.',
  'Grape(s)': () => 'The grape varieties in the bottle.',
  Vintage: () => 'The year the grapes were picked.',
  Appellation: () => 'The place the wine is legally from.',
  Type: () => 'The style of drink.',
  Base: () => 'What the drink is made from.',
  Oak: () => 'Time spent in oak.',
  Region: () => 'Where it is from.',
};
const polishWhy = (v) => `${num(Math.round((100 - v) * 10) / 10)}% of each rice grain is milled away before brewing.`;

/** One short Japonica grain, drawn by hand in a 120 by 120 box, standing upright: about 1.7 times as long as it is wide (57 by 96). The
 * bottom is the rounder, fuller end. The top is narrower and a touch flatter, with a small notch on the left where the germ sits. The
 * sides bow gently and not alike, so it reads as a grain and not an egg. Its centre is (60, 60). */
export const GRAIN_PATH = 'M47.5 16.5C54 13 66 13 73 17C83 25 89 44 88 64C87 90 76 108 58 108C40 108 30 91 32 66C33 50 36 38 41 30Q50 27.5 44.5 22C44 20 45 18 47.5 16.5Z';
export const GRAIN_CENTRE = [60, 60];
/** The core is the whole grain scaled about its centre by the square root of the polishing ratio: milling removes area, and area goes
 * with the square of the length. 50 percent gives 0.707 and 70 percent gives 0.837. */
export const grainScale = (v) => Math.sqrt(Math.max(0, Math.min(100, v)) / 100);

/** The rice grain: a dashed outline for the whole grain and a solid core of the same shape that holds `v` percent of its area. */
export function grainSVG(v) {
  const k = grainScale(v);
  const [cx, cy] = GRAIN_CENTRE;
  return `<svg class="grain" viewBox="0 0 120 120" role="img" aria-label="A rice grain milled to ${num(v)} percent">
<path class="husk" d="${GRAIN_PATH}"/><path class="core" d="${GRAIN_PATH}" transform="translate(${cx} ${cy}) scale(${+k.toFixed(4)}) translate(${-cx} ${-cy})"/></svg>`;
}

/** The sweet-to-dry scale from -15 to +15 with a pin. A value outside the range pins at the end. */
export function smvScale(v) {
  const pos = ((Math.max(-15, Math.min(15, v)) + 15) / 30) * 100;
  return `<div class="scale" role="img" aria-label="SMV ${signed(v)} on a scale from sweet at -15 to dry at +15">
<div class="scale-line"></div><span class="scale-tick" style="left:0"></span><span class="scale-tick" style="left:calc(50% - 1px)"></span><span class="scale-tick" style="left:calc(100% - 3px)"></span>
<span class="scale-pin" style="left:${pos.toFixed(1)}%">${signed(v)}</span>
<span class="scale-end" style="left:0">Sweet -15</span><span class="scale-end" style="right:0">+15 Dry</span></div>`;
}

/** The spec cards for a drink's `spec` list. `withTerms` wraps a label that the glossary knows as a popover button. */
/** The Flavour card (Plan 20 section 3.1): the block-ray shape at 160 px with the six scores as a text list, and an ESTIMATED chip while the
 * profile is only an estimate. `beside` puts it in a half-width cell next to the polishing grain. */
export function flavourCardHTML(profile, estimated, beside) {
  if (!profile) return '';
  const list = RAYS.map((r) => `<li><span>${esc(r.name)}</span> <b class="num">${profile[r.key]}</b></li>`).join('');
  return `<div class="box spec spec--flavour${beside ? '' : ' spec--w6'}"><span class="spec-label">Flavour</span>${estimated ? '<a class="chip chip--est" href="#/about" title="How the estimates are made">Estimated</a>' : ''}
<div class="flavour-body">${raysSVG(profile, { size: 160, estimated })}<ul class="rays-list">${list}</ul></div></div>`;
}

/** A hyphenated word stays in one piece ("Ex-bourbon" never breaks after the hyphen): Plan 22. Takes escaped text. */
const noSplit = (html) => html.replace(/[^\s<>&;]+-[^\s<>&;]+/g, '<span class="nb">$&</span>');

/** Plan 22: make every spec value fit its card, measured in the browser. A value that overflows steps down in size (data-step 1 to 3); if it
 * still does not fit at the smallest step, its card takes the whole row. Words are never split, so a word that is too wide shows as overflow
 * here. Runs on load, when the fonts arrive and when the width changes. Returns a function that stops it. */
export function fitSpecs(scope) {
  // scrollWidth is rounded and ignores a word that overhangs by under a pixel, so the text's own right edge is measured as well
  const fits = (v) => {
    if (v.scrollWidth > v.clientWidth + 0.5) return false;
    const rg = document.createRange();
    rg.selectNodeContents(v);
    const right = Math.max(0, ...[...rg.getClientRects()].map((r) => r.right));
    return right <= v.getBoundingClientRect().right + 0.25;
  };
  // Plan 22 addendum: on a two-column grid (phones) a card left alone in its row takes the whole row. This runs after the values are fitted,
  // because fitting can widen a card and change which rows hold one card.
  const fillLastRows = () => {
    const grid = scope.matches('.specs') ? scope : scope.querySelector('.specs');
    if (!grid) return;
    const cards = [...grid.children].filter((c) => c.classList.contains('spec'));
    if (getComputedStyle(grid).gridTemplateColumns.trim().split(/\s+/).length !== 2) return;
    const full = grid.getBoundingClientRect().width;
    const rows = new Map();
    for (const c of cards) {
      const r = c.getBoundingClientRect();
      const key = Math.round(r.top);
      rows.set(key, [...(rows.get(key) || []), [c, r.width]]);
    }
    for (const group of rows.values()) if (group.length === 1 && group[0][1] < full * 0.75) group[0][0].classList.add('spec--alone');
  };
  const fit = () => {
    scope.querySelectorAll('.spec--alone').forEach((c) => c.classList.remove('spec--alone'));   // measure from the plain layout each time
    for (const card of scope.querySelectorAll('.spec--sm')) {
      const v = card.querySelector('.spec-value');
      if (!v) continue;
      card.classList.remove('spec--fit-wide');
      const tries = (s0) => {
        for (let s = s0; s <= 3; s += 1) {
          v.dataset.step = String(s);
          if (fits(v)) return true;
        }
        return false;
      };
      const s0 = Number(v.dataset.step0 || 0);
      if (!tries(s0) && !card.classList.contains('spec--w6')) {
        card.classList.add('spec--fit-wide');
        tries(s0);
      }
    }
    fillLastRows();
  };
  fit();
  let raf = 0;
  const later = () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(fit); };
  const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(later) : null;
  ro?.observe(scope);
  window.addEventListener('resize', later);
  document.fonts?.ready?.then(later);
  return () => { ro?.disconnect(); window.removeEventListener('resize', later); cancelAnimationFrame(raf); };
}

export function specCardsHTML(spec, { withTerms = false, skip = ['Size'], max = 12, flavour = null } = {}) {
  const label = (t) => (withTerms ? termHTML(t) : esc(t));
  const items = (spec || []).filter((it) => !skip.includes(it.label) && it.value != null && it.value !== '').slice(0, max);
  const polish = []; const smv = []; const plain = [];
  for (const it of items) {
    if (it.viz === 'polish' && typeof it.value === 'number') polish.push(it);
    else if (it.viz === 'smv' && typeof it.value === 'number') smv.push(it);
    else plain.push(it);
  }
  // the polish and SMV cards share the first row (3 + 3 columns of 6); a lone one takes the whole row. Plain cards go three to a row, and
  // a last row of one or two cards stretches, so the grid never has an empty cell.
  const beside = !!flavour && polish.length === 1 && smv.length === 0;               // the Flavour card sits beside a lone polishing grain
  const wide = polish.length + smv.length === 1 && !beside ? ' spec--w6' : '';
  const cards = [];
  for (const it of polish) {
    cards.push(`<div class="box spec spec--polish${wide}"><div><span class="spec-label">${label(it.label)}</span><div class="spec-value num">${num(it.value)}%</div><p class="spec-why">${esc(polishWhy(it.value))}</p></div>${grainSVG(it.value)}</div>`);
  }
  if (flavour && !beside) cards.push(flavourCardHTML(flavour.profile, flavour.estimated, false));
  if (beside) cards.push(flavourCardHTML(flavour.profile, flavour.estimated, true));
  for (const it of smv) {
    cards.push(`<div class="box spec spec--smv${wide}"><span class="spec-label">${label('SMV')}</span><div class="spec-value num">${signed(it.value)}</div>${smvScale(it.value)}</div>`);
  }
  const rem = plain.length % 3;
  plain.forEach((it, k) => {
    const v = typeof it.value === 'number' ? num(it.value) : String(it.value);
    const text = typeof it.value !== 'number' && v.length > 9;
    const why = WHY[it.label]?.(it);
    const last = plain.length - k;
    let span = rem === 1 && last === 1 ? ' spec--w6' : rem === 2 && last <= 2 ? ' spec--w3' : '';
    let step = text ? 1 : 0;
    if (text) {                                    // Plan 22: a long value steps down in size, and a list takes the whole row
      const L = Math.max(...v.split(/\s+/).map((w) => w.length));
      step = v.length > 60 || L > 14 ? 3 : v.length > 30 || L > 11 ? 2 : 1;
      if (/[,;&(]/.test(v) || v.length > 22) span = ' spec--w6';
    }
    cards.push(`<div class="box spec spec--sm${span}"><span class="spec-label">${label(it.label)}</span><div class="spec-value${text ? ' spec-value--text' : ' num'}" data-step="${step}" data-step0="${step}">${noSplit(esc(v))}${it.unit ? esc(it.unit) : ''}</div>${why ? `<p class="spec-why">${esc(why)}</p>` : ''}</div>`);
  });
  return cards.join('');
}
