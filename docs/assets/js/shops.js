// The Shops page (Plan 19 section 2.3): where the drinks were bought, as a grid of place cards with filters by kind and by country and
// three sorts. A place whose write-up is still a draft shows what the ledger knows (name, drinks, visit range) and nothing else.
import { getJSON } from './data.js';
import { crumbsHTML } from './shell.js';
import { KINDS, KIND_MANY, firstSentence, iconLinksHTML, kindChip, nativeLang, visitRange } from './places.js';
import { $, $$, announce, buildHash, esc, fold, plural, setTitle, slug } from './util.js';

export const SUBTITLE = 'Shops, bars and events where the portfolio gets topped up.';
const SORTS = { most: 'Most drinks', az: 'A to Z', recent: 'Most recent visit' };

/** One place card. The name is the link that covers the whole card; the icon links sit above it. */
export function placeCardHTML(p, level = 2) {
  const where = [p.city, p.country].filter(Boolean).join(', ');
  const range = visitRange(p);
  const intro = p.blurb ? firstSentence(p.blurb) : '';
  return `<article class="box place" data-key="${esc(p.key)}">
  <div class="place-top">${kindChip(p) || '<span></span>'}<span class="place-n"><b class="num">${p.drinkCount}</b><span>${p.drinkCount === 1 ? 'drink' : 'drinks'}</span></span></div>
  <h${level} class="place-name"><a href="#/shop/${encodeURIComponent(p.key)}">${esc(p.name)}</a></h${level}>
  ${p.native ? `<p class="place-native"${nativeLang(p.native)}>${esc(p.native)}</p>` : ''}
  ${where ? `<p class="place-where">${esc(where)}</p>` : ''}
  ${range ? `<p class="place-range">${esc(range)}</p>` : ''}
  ${intro ? `<p class="place-intro">${esc(intro)}</p>` : ''}
  ${iconLinksHTML(p)}
</article>`;
}

export async function mount(root, ctx) {
  setTitle('Shops');
  const places = await getJSON('places.json');
  const kindCount = new Map();
  const countryCount = new Map();
  for (const p of places) {
    if (p.kind) kindCount.set(p.kind, (kindCount.get(p.kind) || 0) + 1);
    if (p.country) countryCount.set(p.country, (countryCount.get(p.country) || 0) + 1);
  }
  const kinds = KINDS.filter((k) => kindCount.get(k));                       // a kind with no entries is hidden
  const countries = [...countryCount.keys()].sort((a, b) => countryCount.get(b) - countryCount.get(a) || a.localeCompare(b));

  const st = { kind: '', country: '', sort: 'most' };
  const read = (params) => {
    const k = params.get('kind') || '';
    st.kind = kinds.includes(k) ? k : '';
    const c = params.get('country') || '';
    st.country = countries.find((n) => slug(n) === slug(c)) || '';
    const s = params.get('sort');
    st.sort = SORTS[s] ? s : 'most';
  };
  const href = (over) => {
    const n = { ...st, ...over };
    return buildHash(['shops'], { kind: n.kind, country: n.country ? slug(n.country) : '', sort: n.sort === 'most' ? '' : n.sort });
  };

  const byName = (a, b) => fold(a.name).localeCompare(fold(b.name)) || a.key.localeCompare(b.key);
  const cmp = {
    most: (a, b) => b.drinkCount - a.drinkCount || byName(a, b),
    az: byName,
    recent: (a, b) => (b.last || '').localeCompare(a.last || '') || byName(a, b),
  };

  const row = (id, label, all, items, attr) => `<nav class="filter-row" id="${id}" aria-label="${label}"><a class="tag" data-${attr}="" href="#/shops">${all}<b>${places.length}</b></a>${items.map(([v, name, n]) => `<a class="tag" data-${attr}="${esc(v)}" href="#/shops">${esc(name)}<b>${n}</b></a>`).join('')}</nav>`;

  root.innerHTML = `${crumbsHTML([{ label: 'Shops' }])}
<div class="wrap page shops-page">
  <header class="titleblock titleblock--ink"><h1 tabindex="-1">Shops</h1><p class="count"><b class="num">${places.length}</b> ${places.length === 1 ? 'place' : 'places'}</p><p class="blurb">${esc(SUBTITLE)}</p></header>
  ${kinds.length ? row('kind-row', 'Kind of place', 'All', kinds.map((k) => [k, KIND_MANY[k], kindCount.get(k)]), 'kind') : ''}
  ${countries.length > 1 ? row('country-row', 'Country', 'All countries', countries.map((c) => [slug(c), c, countryCount.get(c)]), 'country') : ''}
  <div class="toolbar box shops-tools"><label class="ctl"><span>Sort</span><select class="select" id="sort">${Object.entries(SORTS).map(([k, v]) => `<option value="${k}">${v}</option>`).join('')}</select></label><p class="showing" id="count" aria-live="polite"></p></div>
  <div class="place-grid" id="grid"></div>
</div>`;

  const grid = $('#grid', root);
  const countEl = $('#count', root);
  function apply(announceIt) {
    const list = places.filter((p) => (!st.kind || p.kind === st.kind) && (!st.country || p.country === st.country)).sort(cmp[st.sort]);
    grid.innerHTML = list.length
      ? list.map((p) => placeCardHTML(p)).join('')
      : '<div class="box empty nothing"><h2>No place matches.</h2><p><a class="btn btn--small" href="#/shops">Show all places</a></p></div>';
    countEl.textContent = `Showing ${list.length} of ${places.length}`;
    $('#sort', root).value = st.sort;
    for (const a of $$('[data-kind]', root)) {
      a.href = href({ kind: a.dataset.kind });
      if (a.dataset.kind === st.kind) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
    }
    for (const a of $$('[data-country]', root)) {
      a.href = href({ country: countries.find((n) => slug(n) === a.dataset.country) || '' });
      if (a.dataset.country === (st.country ? slug(st.country) : '')) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
    }
    if (announceIt) announce(`${plural(list.length, 'place')} shown`);
  }
  read(ctx.params);
  apply(false);

  const onChange = (ev) => { if (ev.target.id === 'sort') location.hash = href({ sort: ev.target.value }); };
  root.addEventListener('change', onChange);
  return {
    sameTarget: () => true,
    update(n) { read(n.params); apply(true); },
    unmount() { root.removeEventListener('change', onChange); },
  };
}
