// The shell of every page (Plan 18 section 3.1): a sticky header with the mark, four links and a search box, a Menu panel on phones,
// and the footer with the huge outlined wordmark. The search looks through drinks and makers and lists the matches under the box.
import { getJSON } from './data.js';
import { $, $$, announce, esc, fmtDate, fold, plural } from './util.js';

const SEARCH_ICON = '<svg width="18" height="18" viewBox="0 0 256 256" aria-hidden="true" focusable="false"><path fill="currentColor" d="M229.66 218.34l-50.07-50.06a88.11 88.11 0 1 0-11.31 11.31l50.06 50.07a8 8 0 0 0 11.32-11.32ZM40 112a72 72 0 1 1 72 72 72.08 72.08 0 0 1-72-72Z"/></svg>';
export const NAV = [
  { label: 'Events', href: '#/events', page: 'events' },
  { label: 'Shelves', href: '#/?to=shelves', page: 'home' },
  { label: 'New arrivals', href: '#/new', page: 'new' },
  { label: 'Makers', href: '#/makers', page: 'makers' },
  { label: 'Shops', href: '#/shops', page: 'shops' },
  { label: 'About', href: '#/about', page: 'about' },
];

let producers = null;
const loadMakers = () => (producers ? Promise.resolve(producers) : getJSON('producers.json').then((p) => (producers = p)).catch(() => (producers = [])));

/** Drinks and makers that match every word of the query. Drinks first, at most 6 and 4. */
export function searchAll(q, ix, makers) {
  const words = fold(q).split(/\s+/).filter(Boolean);
  if (!words.length) return { drinks: [], makers: [], totalDrinks: 0, totalMakers: 0 };
  const hit = (hay) => words.every((w) => hay.includes(w));
  const plain = (d) => hit(fold(`${d.name} ${d.producer || ''} ${d.origin || ''}`));
  // Plan 21: the write-up is searched too (a search for "cedar" finds drinks), after the drinks whose name, maker or origin match.
  const drinks = [...ix.drinks.filter(plain), ...ix.drinks.filter((d) => (d.story || d.palate) && !plain(d) && hit(fold(`${d.name} ${d.producer || ''} ${d.origin || ''} ${d.story || ''} ${d.palate || ''}`)))];
  const mk = (makers || []).filter((p) => hit(fold([p.name, p.native, ...(p.brands || [])].filter(Boolean).join(' '))));
  return { drinks: drinks.slice(0, 6), makers: mk.slice(0, 4), totalDrinks: drinks.length, totalMakers: mk.length };
}

function resultsHTML(r, q, ix) {
  if (!r.drinks.length && !r.makers.length) return `<p class="res-none">Nothing matches "${esc(q)}".</p>`;
  const dr = r.drinks.map((d) => {
    const cat = ix.cats.get(d.category)?.name || '';
    return `<li><a href="#/drink/${encodeURIComponent(d.id)}"><span class="res-name">${esc(d.name)}</span><span class="res-sub">${esc([d.producer, cat].filter(Boolean).join(', '))}</span></a></li>`;
  }).join('');
  const mk = r.makers.map((p) => `<li><a href="#/producer/${encodeURIComponent(p.key)}"><span class="res-name">${esc(p.name)}</span><span class="res-sub">${esc([p.region, p.country].filter(Boolean).join(', '))}${p.drinkCount ? `, ${plural(p.drinkCount, 'drink')}` : ''}</span></a></li>`).join('');
  return `${dr ? `<h2 class="res-h">Drinks${r.totalDrinks > r.drinks.length ? `, first ${r.drinks.length} of ${r.totalDrinks}` : ''}</h2><ul class="res-list">${dr}</ul>` : ''}${mk ? `<h2 class="res-h">Makers${r.totalMakers > r.makers.length ? `, first ${r.makers.length} of ${r.totalMakers}` : ''}</h2><ul class="res-list">${mk}</ul>` : ''}`;
}

/** Wire one search box. `root` holds `.search input` and `.results`. */
function wireSearch(root, ix) {
  const input = $('input', root);
  const out = $('.results', root);
  let n = 0;
  const close = () => { out.hidden = true; out.innerHTML = ''; };
  const run = async () => {
    const q = input.value.trim();
    const my = ++n;
    if (q.length < 2) { close(); return; }
    const mk = await loadMakers();
    if (my !== n) return;
    const r = searchAll(q, ix, mk);
    out.innerHTML = resultsHTML(r, q, ix);
    out.hidden = false;
    announce(`${plural(r.totalDrinks, 'drink')} and ${plural(r.totalMakers, 'maker')} match`);
  };
  input.addEventListener('input', run);
  input.addEventListener('focus', () => { if (input.value.trim().length >= 2) run(); else loadMakers(); });
  input.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape') { close(); input.blur(); }
    else if (ev.key === 'ArrowDown') { const a = $('a', out); if (a) { ev.preventDefault(); a.focus(); } }
    else if (ev.key === 'Enter') { const a = $('a', out); if (a) { ev.preventDefault(); a.click(); } }
  });
  out.addEventListener('keydown', (ev) => {
    const links = $$('a', out);
    const i = links.indexOf(document.activeElement);
    if (ev.key === 'ArrowDown' && i < links.length - 1) { ev.preventDefault(); links[i + 1].focus(); }
    else if (ev.key === 'ArrowUp') { ev.preventDefault(); (i > 0 ? links[i - 1] : input).focus(); }
    else if (ev.key === 'Escape') { close(); input.focus(); }
  });
  out.addEventListener('click', (ev) => { if (ev.target.closest('a')) { input.value = ''; close(); } });
  document.addEventListener('click', (ev) => { if (!root.contains(ev.target)) close(); });
  return { close, clear: () => { input.value = ''; close(); } };
}

const searchHTML = (id) => `<div class="search-wrap" data-search>
  <label class="search" for="${id}">${SEARCH_ICON}<span class="sr-only">Search drinks and makers</span><input id="${id}" type="search" placeholder="Search drinks, makers" autocomplete="off" enterkeyhint="search"></label>
  <div class="results box" hidden role="region" aria-label="Search results"></div>
</div>`;

/** Fill the header and wire the menu. Returns { setPage(name) } to mark the current link. */
export function mountHeader(el, ix) {
  const links = (cls) => NAV.map((n) => `<a href="${n.href}" data-page="${n.page}">${esc(n.label)}</a>`).join('');
  el.innerHTML = `<div class="wrap head-bar">
  <a class="mark" href="#/" aria-label="Liquid Assets, home">LIQUID <span>ASSETS</span></a>
  <nav class="nav" aria-label="Main">${links()}</nav>
  ${searchHTML('q-head')}
  <button class="btn menu-btn" type="button" id="menu-btn" aria-expanded="false" aria-controls="menu-panel">Menu</button>
</div>
<div class="menu-panel" id="menu-panel" hidden><div class="wrap"><nav class="menu-links" aria-label="Main">${NAV.map((n) => `<a class="box" href="${n.href}" data-page="${n.page}">${esc(n.label)}</a>`).join('')}</nav>${searchHTML('q-menu')}</div></div>`;
  const searches = $$('[data-search]', el).map((s) => wireSearch(s, ix));
  const btn = $('#menu-btn', el);
  const panel = $('#menu-panel', el);
  const set = (open) => {
    panel.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
    btn.textContent = open ? 'Close' : 'Menu';
    document.body.classList.toggle('no-scroll', open);
  };
  btn.addEventListener('click', () => set(panel.hidden));
  panel.addEventListener('click', (ev) => { if (ev.target.closest('.menu-links a')) set(false); });
  document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && !panel.hidden) { set(false); btn.focus(); } });
  window.addEventListener('resize', () => { if (!panel.hidden && window.innerWidth > 1023) set(false); });          // the Menu button is there below 1024 px
  return {
    closeMenu: () => set(false),
    closeSearch: () => searches.forEach((s) => s.clear()),
    setPage(name) {
      $$('[data-page]', el).forEach((a) => { if (a.dataset.page === name) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
    },
  };
}

/** The footer: the outlined wordmark, the credits line and the date the ledger was last saved. */
export function mountFooter(el, build) {
  const date = build?.generated ? fmtDate(build.generated.slice(0, 10)) : '';
  el.innerHTML = `<div class="wrap">
  <div class="big" aria-hidden="true">LIQUID ASSETS</div>
  <div class="foot">
    <span>Drinks and photos from my own log. <a href="#/about">About and credits</a></span>
    ${date ? `<span>Last updated <b>${esc(date)}</b></span>` : ''}
  </div>
</div>`;
}

/** The breadcrumb as a row of chips: Home, then each step. The last one is the page you are on. */
export function crumbsHTML(trail) {
  const items = [{ label: 'Home', href: '#/' }, ...trail];
  const lis = items.map((c, i) => (i === items.length - 1 || !c.href
    ? `<li><span aria-current="page">${esc(c.label)}</span></li>`
    : `<li><a href="${esc(c.href)}">${esc(c.label)}</a></li>`)).join('');
  return `<nav class="trail wrap" aria-label="Breadcrumb"><ol>${lis}</ol></nav>`;
}
