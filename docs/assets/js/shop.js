// A shop page (Plan 19 section 2.4): the place's header block with its write-up, a row of link buttons, and the drinks had there, newest
// visit first, each with the date of the visit. A draft place has the ledger facts only: its name, drinks and visit range.
import { cardHTML } from './cards.js';
import { emptyHTML } from './chrome.js';
import { getJSON } from './data.js';
import { icon } from './icons.js';
import { kindChip, linksOf, mapLinksOf, nativeLang, visitRange } from './places.js';
import { crumbsHTML } from './shell.js';
import { esc, fmtDate, plural, safeUrl, setTitle } from './util.js';

export async function mount(root, ctx) {
  const { ix, key } = ctx;
  const places = await getJSON('places.json');
  const p = places.find((x) => x.key === key);
  if (!p) {
    setTitle('Empty shelf');
    root.innerHTML = emptyHTML('This shelf is empty');
    return {};
  }
  setTitle(p.name);

  // each drink once, at its latest visit (the visits come newest first, undated last)
  const seen = new Map();
  for (const v of p.visits) {
    const e = seen.get(v.id) || { id: v.id, date: v.date, n: 0 };
    e.n += 1;
    if (!e.date && v.date) e.date = v.date;
    seen.set(v.id, e);
  }
  const had = [...seen.values()].filter((e) => ix.byId.get(e.id));
  const where = [p.city, p.country].filter(Boolean).join(', ');
  const range = visitRange(p);
  const facts = [plural(p.drinkCount, 'drink'), range].filter(Boolean).join(', ');

  const links = linksOf(p).filter(([, , url]) => safeUrl(url));
  const linkRow = links.length
    ? `<p class="place-btns">${links.map(([ic, label, url]) => `<a class="btn btn--plain btn--small" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${icon(ic, 20)} ${esc(label)}<span class="sr-only"> (opens in a new tab)</span></a>`).join('')}</p>`
    : '';
  const mapBtns = mapLinksOf(p).filter((m) => safeUrl(m.url)).map((m) => `<a class="btn btn--plain btn--small" href="${esc(m.url)}" target="_blank" rel="noopener noreferrer">${icon('map-pin', 20)} ${esc(m.label)}<span class="sr-only"> (opens in a new tab)</span></a>`).join(' ');
  const address = p.address || mapBtns ? `<p class="place-address">${p.address ? `<span>${esc(p.address)}</span>` : ''} ${mapBtns}</p>` : '';

  const head = `<header class="titleblock titleblock--shop">
  ${p.kind ? `<div class="dh-top">${kindChip(p)}</div>` : ''}
  <h1 tabindex="-1">${esc(p.name)}${p.native ? ` <span class="native"${nativeLang(p.native)}>${esc(p.native)}</span>` : ''}</h1>
  <p class="count">${esc([where, facts].filter(Boolean).join(', '))}</p>
  ${p.blurb ? `<p class="blurb">${esc(p.blurb)}</p>` : ''}
  ${address}
  ${linkRow}
</header>`;

  const cards = had.map((e, i) => cardHTML(ix.byId.get(e.id), ix, { eager: i < 8, level: 3, extra: e.date ? `Visited ${fmtDate(e.date)}${e.n > 1 ? `, ${e.n} times` : ''}` : (e.n > 1 ? `Had here ${e.n} times` : '') })).join('');
  const drinks = `<section class="block" aria-labelledby="h-had"><h2 class="sec-h" id="h-had">What I had here</h2>${cards ? `<div class="grid">${cards}</div>` : '<p class="box empty">No drinks recorded here yet.</p>'}</section>`;

  root.innerHTML = `${crumbsHTML([{ label: 'Shops', href: '#/shops' }, { label: p.name }])}
<div class="wrap page shop-page">${head}${drinks}</div>`;
  return {};
}

