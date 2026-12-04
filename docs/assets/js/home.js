// The home page (Plan 18 section 3.2): a split hero with the three newest bottles, the maker-country marquee, the shelves bento, the New
// arrivals row, the In season grid and one featured drink with its spec cards. Everything is fed from the data: nothing here is typed in.
import { cardHTML } from './cards.js';
import { getJSON, img } from './data.js';
import { icon } from './icons.js';
import { buildTree, countryNode } from './maptree.js';
import { specCardsHTML, fitSpecs } from './specs.js';
import { $, esc, fmtDate, plural, setTitle } from './util.js';

export const SEASONS = ['spring', 'summer', 'autumn', 'winter'];
const SEASON_NAMES = { spring: 'Spring', summer: 'Summer', autumn: 'Autumn', winter: 'Winter' };

/** Japanese season from the month: Spring Mar to May, Summer Jun to Aug, Autumn Sep to Nov, Winter Dec to Feb.
 * `?season=winter` forces one, for checking the other three. */
export function seasonNow(q, date = new Date()) {
  const forced = q?.get('season');
  if (SEASONS.includes(forced)) return forced;
  const m = date.getMonth();
  return m >= 2 && m <= 4 ? 'spring' : m >= 5 && m <= 7 ? 'summer' : m >= 8 && m <= 10 ? 'autumn' : 'winter';
}
export const seasonName = (s) => SEASON_NAMES[s] || s;

/** Spans for the shelves bento so that no cell is left empty (Plan 18 section 3.2). `n` categories on `cols` columns, the first (sake)
 * big at 2x2. Returns { rows, wide: [indexes of blocks that span 2 columns on desktop], phoneWide: index or -1 }. */
export function bentoPlan(n, cols = 5) {
  if (n < 1) return { rows: 0, wide: [], phoneWide: -1 };
  const need = n + 3;                                            // the big block takes 4 cells, every other block 1
  const rows = Math.max(2, Math.ceil(need / cols));
  let free = cols * rows - need;                                 // cells left over: each wide block uses one more
  const wide = [];
  for (let i = n - 1; i >= 1 && free > 0; i -= 2) { wide.push(i); free--; }          // spread them out, from the end
  for (let i = n - 2; i >= 1 && free > 0; i -= 2) { if (!wide.includes(i)) { wide.push(i); free--; } }
  return { rows, wide: wide.sort((a, b) => a - b), phoneWide: (n - 1) % 2 === 1 ? n - 1 : -1 };
}

const shelfSub = (c) => {
  const names = c.subcategories.map((s) => s.name);
  return c.subcategories.length > 2 ? `${names[0]}, ${names[1]} and more` : names.join(' and ');
};

function marqueeHTML(producers, tree) {
  const by = new Map();
  for (const p of producers) if (p.country) { const id = p.cid || p.country; const e = by.get(id) || { name: p.country, cid: p.cid, n: 0 }; e.n++; by.set(id, e); }
  const list = [...by.values()].sort((a, b) => b.n - a.n || a.name.localeCompare(b.name));
  const chip = (e, hidden) => {
    const node = e.cid ? countryNode(tree, e.cid) : null;
    const href = node ? `#/makers?at=${encodeURI(node.path)}` : '#/makers';
    return `<a class="tag" href="${href}"${hidden ? ' tabindex="-1"' : ''}>${esc(e.name)} <b>${e.n}</b></a>`;
  };
  const one = (hidden) => `<span class="tally-set"${hidden ? ' aria-hidden="true"' : ''}>${list.map((e) => chip(e, hidden)).join('')}</span>`;
  return `<div class="tally" aria-label="Makers by country"><div class="tally-track">${one(false)}${one(true)}</div></div>`;
}

export async function mount(root, ctx) {
  const { ix } = ctx;
  setTitle('');
  const producers = await getJSON('producers.json');
  const tree = buildTree(producers);
  const counter = ix.shelf.counter || { newArrivals: [], inSeason: {} };
  const rec = (it) => ix.byId.get(it.id);

  // ---- hero: the three newest drinks that have a front photo -----------------------------------------------------
  const newest = counter.newArrivals.map(rec).filter((d) => d && d.thumb);
  const trio = newest.slice(0, 3);
  const polar = (d, i) => `<a class="polar p${i + 1}" href="#/drink/${encodeURIComponent(d.id)}" aria-label="${esc(d.name)}"><img src="${esc(img(d.thumb))}" alt="" width="300" height="400" ${i === 0 ? 'fetchpriority="high"' : ''} decoding="async"><span class="cap">${esc(d.name)}</span></a>`;
  const hero = `<div class="wrap hero">
  <div>
    <h1 tabindex="-1">Every bottle, <mark>logged.</mark></h1>
    <p>The only portfolio that grows by the glass. Logged one pour at a time.</p>
    <a class="btn" href="#/?to=shelves" data-to="shelves">Browse the shelf ${icon('arrow-right', 20)}</a>
  </div>
  <div class="stack" aria-label="Three recent bottles">${trio.map(polar).join('')}<div class="sticker"><b class="num">${ix.drinks.length}</b>${ix.drinks.length === 1 ? 'drink' : 'drinks'} from ${esc(plural(producers.length, 'maker'))}</div><a class="sticker sticker--quiz" href="#/quiz">Not sure what to pour?<b>Take the quiz</b></a></div>
</div>`;

  // ---- shelves bento ---------------------------------------------------------------------------------------------
  const cats = ix.shelf.categories;
  const plan = bentoPlan(cats.length);
  const block = (c, i) => {
    const cls = ['shelf', `shelf--${c.key}`];
    if (i === 0) cls.push('shelf--big');
    if (plan.wide.includes(i)) cls.push('shelf--wide');
    if (plan.phoneWide === i) cls.push('shelf--phone-wide');
    return `<a class="${cls.join(' ')}" href="#/${encodeURIComponent(c.key)}" data-cat="${esc(c.key)}"><span class="shelf-count num">${c.drinkCount}</span><span class="shelf-name">${esc(c.name)}</span><span class="shelf-sub">${esc(shelfSub(c))}</span><span class="sr-only">, ${esc(plural(c.drinkCount, 'drink'))}</span></a>`;
  };

  // ---- counter picks -----------------------------------------------------------------------------------------------
  const season = seasonNow(ctx.params);
  const arrivals = counter.newArrivals.slice(0, 12).map(rec).filter(Boolean);
  const picks = (counter.inSeason?.[season] || []).map(rec).filter(Boolean).slice(0, 6);

  root.innerHTML = `${hero}
${marqueeHTML(producers, tree)}
<section id="shelves" aria-labelledby="h-shelves"><div class="wrap">
  <h2 class="sec-h" id="h-shelves">Pick a shelf.</h2>
  <div class="shelves" style="--rows:${plan.rows}">${cats.map(block).join('')}</div>
</div></section>
<section id="new" aria-labelledby="h-new"><div class="wrap">
  <div class="row-head"><h2 class="sec-h" id="h-new">New arrivals</h2><a class="btn btn--plain btn--small" href="#/new">See all new arrivals ${icon('arrow-right', 18)}</a></div>
  <div class="arrivals" tabindex="0" role="region" aria-label="New arrivals, scroll sideways">${arrivals.map((d, i) => cardHTML(d, ix, { eager: i < 4 })).join('')}</div>
</div></section>
<section id="season" aria-labelledby="h-season"><div class="wrap">
  <div class="row-head"><h2 class="sec-h" id="h-season">In season: ${esc(seasonName(season))}</h2><a class="btn btn--plain btn--small" href="#/season${ctx.params.get('season') ? `?season=${esc(season)}` : ''}">See all in season ${icon('arrow-right', 18)}</a></div>
  <div class="season-grid">${picks.map((d) => cardHTML(d, ix)).join('')}</div>
</div></section>
<section id="counter" aria-labelledby="h-counter"><div class="wrap feature" id="feature"></div></section>`;

  // ---- on the counter: the newest drink with a spec sheet and a front photo ----------------------------------------
  let stopFit = () => {};
  let gone = false;
  const featured = (async () => {
    const pool = counter.newArrivals.slice(0, 12);
    const full = await Promise.all(pool.map((it) => getJSON(`drinks/${encodeURIComponent(it.id)}.json`).catch(() => null)));
    const pick = full.find((d) => d && d.photos?.length && d.spec.filter((s) => s.label !== 'Size' && s.value != null).length >= 3);
    if (gone || !pick) { if (!gone) $('#counter', root)?.remove(); return; }
    const r = ix.byId.get(pick.id);
    const photo = r?.thumb ? img(r.thumb) : img(pick.photos[0].web);
    const v = pick.visits?.[0];
    const where = [pick.producer?.name, pick.producer?.location].filter(Boolean).join(', ');
    const tasted = v?.where ? ` Tasted at ${v.where}${v.date ? `, ${fmtDate(v.date)}` : ''}.` : '';
    const cat = ix.cats.get(pick.category);
    $('#feature', root).innerHTML = `<a class="box feature-photo" href="#/drink/${encodeURIComponent(pick.id)}" aria-label="${esc(pick.name)}"><img src="${esc(photo)}" alt="" width="300" height="400" loading="lazy"></a>
<div><h2 class="sec-h" id="h-counter" style="margin-bottom:12px">On the counter</h2>
  <h3 class="feature-name"><a href="#/drink/${encodeURIComponent(pick.id)}">${esc(pick.name)}</a></h3>
  <p class="where">${esc(where)}${where ? '.' : ''}${esc(tasted)}</p>
  <div class="specs">${specCardsHTML(pick.spec, { max: 8 })}</div>
  <p style="margin-top:24px"><a class="btn btn--plain" href="#/drink/${encodeURIComponent(pick.id)}">Open the full page ${icon('arrow-right', 20)}</a>${cat ? ` <a class="chip chip--${esc(cat.key)}" href="#/${esc(cat.key)}" style="margin-left:8px">${esc(cat.name)}</a>` : ''}</p>
</div>`;
    stopFit = fitSpecs($('#feature .specs', root) || root);
  })();

  const toShelves = () => { if (ctx.params.get('to') === 'shelves') requestAnimationFrame(() => $('#shelves', root)?.scrollIntoView({ block: 'start' })); };
  toShelves();
  const onClick = (ev) => {
    const a = ev.target.closest('[data-to="shelves"]');
    if (a) { ev.preventDefault(); $('#shelves', root)?.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }
  };
  root.addEventListener('click', onClick);
  await Promise.race([featured, new Promise((r) => setTimeout(r, 1200))]);   // the page never waits long for the feature
  return {
    sameTarget: () => true,
    update(n) { ctx.params = n.params; toShelves(); },
    unmount() { gone = true; stopFit(); root.removeEventListener('click', onClick); },
  };
}
