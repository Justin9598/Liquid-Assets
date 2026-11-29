// Drink cards (Plan 18 sections 3.2, 3.3 and 3.5): a flat card with a thick border and a hard shadow. A drink with a photo shows it; a drink
// without one shows its bottle shell (Plan 15) standing on a flat panel in the category colour. Shared by the home page, the shelf and
// list pages, the drink page's "more from this maker" row and the maker page.
import { img } from './data.js';
import { icon } from './icons.js';
import { drinkShell } from './shells.js';
import { esc, num, sizeShort } from './util.js';

const catClass = (c) => (c ? ` cat-${esc(c)}` : '');

/** The top of a card: the photo, or the shell for the drink's category on a category-colour panel. */
export function cardPhoto(d, ix, eager) {
  if (d.thumb) {
    return `<span class="drink-photo"><img src="${esc(img(d.thumb))}" alt="" width="480" height="640" loading="${eager ? 'eager' : 'lazy'}" decoding="async"></span>`;
  }
  return `<span class="drink-photo drink-photo--shell${catClass(d.category)}" aria-hidden="true"><span class="stand stand--card">${drinkShell(d, ix)}</span></span>`;
}

/**
 * opts.eager     load the photo straight away
 * opts.shelfLine replace the producer line with "Category, subcategory" (maker page)
 * opts.level     heading level of the name (default 3)
 * opts.extra     one more line at the foot of the card, as plain text (the shop page puts the visit date here)
 */
export function cardHTML(d, ix, opts = {}) {
  const cat = d.category && ix.cats.get(d.category);
  const info = d.category && ix.subs.get(`${d.category}/${d.sub}`);
  const line = opts.shelfLine ? (info ? `${cat.name}, ${info.sub.name}` : '') : (d.producer || '');
  const where = [d.origin, d.country].filter(Boolean).join(', ');
  const bits = [];
  if (d.abv != null) bits.push(`${num(d.abv)}%`);
  if (d.sizes?.length) bits.push(d.sizes.map(sizeShort).join(', '));
  const lv = opts.level || 3;
  const sr = [d.favourite ? 'Favourite' : '', d.occasions > 1 ? `had ${d.occasions} times` : '', d.hasTasting ? 'has tasting notes' : ''].filter(Boolean).join(', ');
  const badges = [
    d.favourite ? `<span class="badge badge--fav" aria-hidden="true">${icon('star-fill', 16)}</span>` : '',
    d.occasions > 1 ? `<span class="badge" aria-hidden="true">x${d.occasions}</span>` : '',
  ].join('');
  return `<a class="drink" href="#/drink/${encodeURIComponent(d.id)}" data-id="${esc(d.id)}" data-cat="${esc(d.category || '')}">
  ${cardPhoto(d, ix, opts.eager)}
  ${badges ? `<span class="badges">${badges}</span>` : ''}
  <span class="drink-body">
    ${cat ? `<span class="chip chip--${esc(cat.key)}">${esc(cat.name)}</span>` : ''}
    <h${lv} class="drink-name">${esc(d.name)}</h${lv}>
    ${line ? `<span class="drink-line">${esc(line)}</span>` : ''}
    ${where ? `<span class="drink-line">${esc(where)}</span>` : ''}
    ${bits.length ? `<span class="drink-line">${esc(bits.join(', '))}</span>` : ''}
    ${opts.extra ? `<span class="drink-line drink-extra">${esc(opts.extra)}</span>` : ''}
    ${sr ? `<span class="sr-only">${esc(sr)}</span>` : ''}
  </span>
</a>`;
}
