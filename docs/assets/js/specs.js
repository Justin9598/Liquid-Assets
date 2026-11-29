// Spec cards (Plan 18 sections 3.2 and 3.4): a big number or word, a label and a one-line meaning. The polishing ratio draws a rice grain
// with an inner grain scaled to the ratio by area; the SMV draws the sweet-to-dry scale (-15 to +15) with a pin. Everything else is a
// plain card. Used by the home page's feature and by the drink page.
import { termHTML } from './chrome.js';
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

/** The rice grain: a dashed outline for the whole grain and a solid core that holds `v` percent of its area. */
export function grainSVG(v) {
  const k = Math.sqrt(Math.max(0, Math.min(100, v)) / 100);
  return `<svg class="grain" viewBox="0 0 120 120" role="img" aria-label="A rice grain milled to ${num(v)} percent">
<ellipse class="husk" cx="60" cy="60" rx="40" ry="54"/><ellipse class="core" cx="60" cy="60" rx="${(40 * k).toFixed(1)}" ry="${(54 * k).toFixed(1)}"/></svg>`;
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
export function specCardsHTML(spec, { withTerms = false, skip = ['Size'], max = 12 } = {}) {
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
  const wide = polish.length + smv.length === 1 ? ' spec--w6' : '';
  const cards = [];
  for (const it of polish) {
    cards.push(`<div class="box spec spec--polish${wide}"><div><span class="spec-label">${label(it.label)}</span><div class="spec-value num">${num(it.value)}%</div><p class="spec-why">${esc(polishWhy(it.value))}</p></div>${grainSVG(it.value)}</div>`);
  }
  for (const it of smv) {
    cards.push(`<div class="box spec spec--smv${wide}"><span class="spec-label">${label('SMV')}</span><div class="spec-value num">${signed(it.value)}</div>${smvScale(it.value)}</div>`);
  }
  const rem = plain.length % 3;
  plain.forEach((it, k) => {
    const v = typeof it.value === 'number' ? num(it.value) : String(it.value);
    const text = typeof it.value !== 'number' && v.length > 9;
    const why = WHY[it.label]?.(it);
    const last = plain.length - k;
    const span = rem === 1 && last === 1 ? ' spec--w6' : rem === 2 && last <= 2 ? ' spec--w3' : '';
    cards.push(`<div class="box spec spec--sm${span}"><span class="spec-label">${label(it.label)}</span><div class="spec-value${text ? ' spec-value--text' : ' num'}">${esc(v)}${it.unit ? esc(it.unit) : ''}</div>${why ? `<p class="spec-why">${esc(why)}</p>` : ''}</div>`);
  });
  return cards.join('');
}
