// Shelf and list pages (Plan 18 section 3.3): `#/<category>`, `#/<category>/<sub>`, `#/new` and `#/season`. A title block in the category
// colour, subcategory tags, a toolbar (search, sort, favourites, more filters) and a grid of drink cards, 24 at a time. Filters, sort and
// search run in the browser and live in the hash, so a filtered shelf can be shared and the Back button restores it.
import { cardHTML } from './cards.js';
import { crumbsHTML } from './shell.js';
import { SEASONS, seasonName, seasonNow } from './home.js';
import { getJSON } from './data.js';
import { icon } from './icons.js';
import { $, $$, announce, buildHash, debounce, esc, fold, plural, replaceHash, setTitle, slug } from './util.js';

const PAGE = 24;
const NATIVE = { sake: '日本酒', umeshu: '梅酒' };
const SEASON_MONTHS = { spring: 'March to May', summer: 'June to August', autumn: 'September to November', winter: 'December to February' };
const isHangul = (s) => /[ᄀ-ᇿ㄰-㆏가-힯]/.test(s || '');
const SORTS = {
  recent: 'Newest', name: 'A to Z', abv: 'ABV high to low', fav: 'Favourites first', producer: 'Maker', origin: 'Origin',
  most: 'Most had', rating: 'Rating', order: 'Best match first',
};

export async function mount(root, ctx) {
  const { ix, kind } = ctx;
  const counter = ix.shelf.counter || { newArrivals: [], inSeason: {} };
  let content = {};
  try { content = await getJSON('subcategories.json'); } catch { /* copy is optional */ }

  // ---- which drinks, and what the page is called ------------------------------------------------------------
  let cat = null; let sub = null; let season = null;
  let title; let nativeName = ''; let colourKey = ''; let crumbs; let drinks; let blurb = ''; let facts = []; let tags = '';
  const byRecent = (a, b) => (a.recent ?? 1e9) - (b.recent ?? 1e9);
  if (kind === 'new') {
    title = 'New arrivals'; crumbs = [{ label: 'New arrivals' }];
    drinks = counter.newArrivals.map((i) => ix.byId.get(i.id)).filter(Boolean);
    blurb = 'The newest drinks in the log, latest first.';
  } else if (kind === 'season') {
    season = seasonNow(ctx.params);
    title = `In season: ${seasonName(season)}`; crumbs = [{ label: 'In season' }];
    drinks = (counter.inSeason?.[season] || []).map((i) => ix.byId.get(i.id)).filter(Boolean);
    blurb = `Picks that suit ${seasonName(season).toLowerCase()} in Japan, ${SEASON_MONTHS[season]}.`;
    tags = `<nav class="subtags" aria-label="Season">${SEASONS.map((s) => `<a class="tag" href="#/season?season=${s}"${s === season ? ' aria-current="page"' : ''}>${esc(seasonName(s))}</a>`).join('')}</nav>`;
  } else {
    cat = ix.cats.get(ctx.cat);
    sub = kind === 'sub' ? ix.subs.get(`${ctx.cat}/${ctx.sub}`).sub : null;
    colourKey = cat.key;
    drinks = ix.drinks.filter((d) => d.category === cat.key && (!sub || d.sub === sub.key));
    const single = cat.subcategories.length === 1;
    title = sub && !single ? sub.name : cat.name;
    nativeName = sub?.native || (single ? cat.subcategories[0].native : '') || NATIVE[cat.key] || '';
    crumbs = sub && !single ? [{ label: cat.name, href: `#/${cat.key}` }, { label: sub.name }] : [{ label: cat.name }];
    const copy = sub ? content[`${cat.key}/${sub.key}`] || {} : (single ? content[`${cat.key}/${cat.subcategories[0].key}`] || {} : {});
    blurb = copy.explainer || '';
    facts = copy.facts || [];
    if (!single) {
      tags = `<nav class="subtags" aria-label="${esc(cat.name)} styles">${sub ? `<a class="tag" href="#/${esc(cat.key)}">All ${esc(cat.name)}<b>${cat.drinkCount}</b></a>` : ''}${cat.subcategories.map((s) => `<a class="tag" href="#/${esc(cat.key)}/${esc(s.key)}"${sub && s.key === sub.key ? ' aria-current="page"' : ''}>${esc(s.name)}<b>${s.drinkCount}</b></a>`).join('')}</nav>`;
    }
  }
  setTitle(title);
  const order = new Map(drinks.map((d, i) => [d.id, i]));
  const listIsRanked = kind === 'season';
  const hasToolbar = drinks.length >= 8;
  const nativeLang = nativeName ? (isHangul(nativeName) ? 'ko' : 'ja') : '';
  const producers = new Set(drinks.map((d) => d.producerKey || d.producer).filter(Boolean));

  const band = `<header class="titleblock ${colourKey ? `cat-${esc(colourKey)}` : 'titleblock--ink'}">
  <h1 tabindex="-1">${esc(title)}${nativeName ? ` <span class="native" lang="${nativeLang}">${esc(nativeName)}</span>` : ''}</h1>
  <p class="count"><b class="num">${drinks.length}</b> ${drinks.length === 1 ? 'drink' : 'drinks'}, ${esc(plural(producers.size, 'maker'))}</p>
  ${blurb ? `<p class="blurb">${esc(blurb)}</p>` : ''}
  ${facts.length ? `<ul class="fact-tags">${facts.map((f) => `<li class="tag">${esc(f)}</li>`).join('')}</ul>` : ''}
</header>`;

  const toolbar = `<div class="toolbar box" id="toolbar">
  <label class="field grow"><span>Search this shelf</span><input class="input" type="search" id="q" placeholder="Name or maker" autocomplete="off"${hasToolbar ? '' : ' disabled'}></label>
  <label class="field"><span>Sort</span><select class="select" id="sort"></select></label>
  <button type="button" class="btn btn--plain" id="fav" aria-pressed="false">${icon('star-fill', 18)} Favourites</button>
</div>
<details class="more box" id="more"><summary>More filters</summary><div class="more-body"><div class="tags" id="chips" aria-label="Styles"></div><label class="field"><span>Origin</span><select class="select" id="origin"></select></label></div></details>`;

  root.innerHTML = `${crumbsHTML(crumbs)}
<div class="wrap page list-page" data-kind="${kind}">
  ${band}
  ${tags}
  ${hasToolbar ? toolbar : ''}
  <p class="showing" id="count" aria-live="polite"></p>
  <div class="grid" id="grid"></div>
  <p class="pager"><button type="button" class="btn" id="more-btn" hidden>Show more</button></p>
</div>`;

  const grid = $('#grid', root);
  const countEl = $('#count', root);
  const moreBtn = $('#more-btn', root);

  // ---- state from the URL ------------------------------------------------------------------------------------
  const defaultSort = kind === 'new' ? 'recent' : listIsRanked ? 'order' : 'name';
  const st = { q: '', styles: new Set(), origin: '', fav: false, sort: defaultSort, shown: PAGE };
  const styleCounts = new Map();
  for (const d of drinks) for (const t of d.styles) styleCounts.set(t, (styleCounts.get(t) || 0) + 1);
  const styleList = [...styleCounts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 24);
  const styleByFold = new Map(styleList.map(([t]) => [fold(t), t]));
  const originCounts = new Map();
  for (const d of drinks) if (d.origin) originCounts.set(d.origin, (originCounts.get(d.origin) || 0) + 1);
  const hasFav = drinks.some((d) => d.favourite);
  const nRating = drinks.filter((d) => d.rating != null).length;
  const hasRecent = drinks.some((d) => d.recent != null);
  const sortKeys = (hasRecent ? ['recent'] : []).concat(['name', 'abv', 'fav', 'producer', 'origin', 'most'], nRating >= 5 ? ['rating'] : [], listIsRanked ? ['order'] : []);
  if (!sortKeys.includes(defaultSort)) sortKeys.unshift(defaultSort);

  function readParams(params) {
    st.q = hasToolbar ? (params.get('q') || '') : '';
    st.styles = new Set();
    for (const part of (params.get('style') || '').split(',')) { const t = styleByFold.get(fold(part)); if (t) st.styles.add(t); }
    const o = params.get('origin');
    st.origin = '';
    if (o) for (const name of originCounts.keys()) if (slug(name) === slug(o)) st.origin = name;
    st.fav = hasFav && params.get('fav') === '1';
    const so = params.get('sort');
    st.sort = sortKeys.includes(so) ? so : defaultSort;
    if (!hasToolbar) { st.styles = new Set(); st.origin = ''; st.fav = false; }
    st.shown = PAGE;
  }

  if (hasToolbar) {
    $('#sort', root).innerHTML = sortKeys.map((k) => `<option value="${k}">${SORTS[k]}</option>`).join('');
    $('#origin', root).innerHTML = `<option value="">All (${drinks.length})</option>${[...originCounts.keys()].sort((a, b) => a.localeCompare(b)).map((n) => `<option value="${esc(n)}">${esc(n)} (${originCounts.get(n)})</option>`).join('')}`;
    if (!hasFav) $('#fav', root).hidden = true;
    if (!styleList.length && originCounts.size < 2) $('#more', root).hidden = true;
    if (!styleList.length) $('#chips', root).hidden = true;
  }

  const passes = (d, skip) => {
    if (skip !== 'q' && st.q) {
      const hay = fold(`${d.name} ${d.producer || ''}`);
      if (!fold(st.q).split(/\s+/).every((w) => hay.includes(w))) return false;
    }
    if (skip !== 'styles' && st.styles.size && ![...st.styles].every((t) => d.styles.includes(t))) return false;
    if (skip !== 'origin' && st.origin && d.origin !== st.origin) return false;
    if (skip !== 'fav' && st.fav && !d.favourite) return false;
    return true;
  };
  const byName = (a, b) => fold(a.name).localeCompare(fold(b.name)) || a.id.localeCompare(b.id);
  const cmp = {
    order: (a, b) => order.get(a.id) - order.get(b.id),
    recent: (a, b) => byRecent(a, b) || (b.added || '').localeCompare(a.added || '') || byName(a, b),
    name: byName,
    fav: (a, b) => (b.favourite - a.favourite) || byName(a, b),
    producer: (a, b) => fold(a.producer || '￿').localeCompare(fold(b.producer || '￿')) || byName(a, b),
    origin: (a, b) => fold(a.origin || '￿').localeCompare(fold(b.origin || '￿')) || byName(a, b),
    abv: (a, b) => ((b.abv ?? -1) - (a.abv ?? -1)) || byName(a, b),
    most: (a, b) => (b.occasions - a.occasions) || byName(a, b),
    rating: (a, b) => ((b.rating ?? -1) - (a.rating ?? -1)) || byName(a, b),
  };
  const active = () => !!(st.q || st.styles.size || st.origin || st.fav);

  const here = kind === 'new' ? ['new'] : kind === 'season' ? ['season'] : (sub ? [cat.key, sub.key] : [cat.key]);
  function writeUrl() {
    replaceHash(buildHash(here, {
      season: kind === 'season' && ctx.params.get('season') ? season : '',
      style: [...st.styles].map((t) => fold(t)).join(','), origin: st.origin ? slug(st.origin) : '',
      fav: st.fav ? '1' : '', sort: st.sort !== defaultSort ? st.sort : '', q: st.q.trim(),
    }));
    ctx.state.lastShelf = location.hash;
  }

  function renderChips() {
    if (!hasToolbar || !styleList.length) return;
    $('#chips', root).innerHTML = styleList.map(([t, n]) => {
      const on = st.styles.has(t);
      const next = new Set(st.styles).add(t);
      const wouldBe = drinks.filter((d) => passes(d, 'styles') && [...next].every((x) => d.styles.includes(x))).length;
      return `<button type="button" class="tag" data-style="${esc(t)}" aria-pressed="${on}"${!on && wouldBe === 0 ? ' disabled' : ''}>${esc(t)}<b>${n}</b></button>`;
    }).join('');
  }

  let list = [];
  function apply({ announceIt = true, keepShown = false } = {}) {
    list = drinks.filter((d) => passes(d)).sort(cmp[st.sort]);
    if (!keepShown) st.shown = PAGE;
    const slice = list.slice(0, st.shown);
    if (!list.length) {
      grid.innerHTML = `<div class="box empty nothing"><h2>Nothing on this shelf matches.</h2><p><button type="button" class="btn btn--small" id="clear2">Clear filters</button></p></div>`;
    } else {
      grid.innerHTML = slice.map((d, i) => cardHTML(d, ix, { eager: i < 8, level: 2 })).join('');
    }
    const left = list.length - slice.length;
    moreBtn.hidden = left <= 0;
    moreBtn.textContent = `Show more (${left} left)`;
    countEl.innerHTML = `Showing ${slice.length} of ${drinks.length}${active() ? ` <button type="button" class="linkish" id="clear1">Clear filters</button>` : ''}`;
    if (hasToolbar) {
      const qEl = $('#q', root);
      if (qEl.value !== st.q) qEl.value = st.q;
      $('#origin', root).value = st.origin;
      $('#sort', root).value = st.sort;
      $('#fav', root).setAttribute('aria-pressed', String(st.fav));
      renderChips();
      if (st.styles.size || st.origin) $('#more', root).open = true;
    }
    if (announceIt && hasToolbar) announce(`Showing ${slice.length} of ${list.length}`);
  }

  readParams(ctx.params);
  apply({ announceIt: false });
  ctx.state.lastShelf = location.hash;

  // ---- events ----------------------------------------------------------------------------------------------------
  const clear = () => { st.q = ''; st.styles = new Set(); st.origin = ''; st.fav = false; apply(); writeUrl(); };
  const onClick = (ev) => {
    const chip = ev.target.closest('#chips .tag');
    if (chip && !chip.disabled) {
      const t = chip.dataset.style;
      if (st.styles.has(t)) st.styles.delete(t); else st.styles.add(t);
      apply(); writeUrl();
      $(`#chips [data-style="${CSS.escape(t)}"]`, root)?.focus();
      return;
    }
    if (ev.target.closest('#fav')) { st.fav = !st.fav; apply(); writeUrl(); return; }
    if (ev.target.closest('#clear1, #clear2')) { clear(); return; }
    if (ev.target.closest('#more-btn')) {
      const had = st.shown;
      st.shown += PAGE;
      apply({ announceIt: false, keepShown: true });
      $$('.drink', grid)[had]?.focus?.();
      announce(`Showing ${Math.min(st.shown, list.length)} of ${list.length}`);
    }
  };
  root.addEventListener('click', onClick);
  const onChange = (ev) => {
    if (ev.target.id === 'origin') { st.origin = ev.target.value; apply(); writeUrl(); }
    else if (ev.target.id === 'sort') { st.sort = ev.target.value; apply(); writeUrl(); }
  };
  root.addEventListener('change', onChange);
  const onInput = debounce((ev) => { if (ev.target.id !== 'q') return; st.q = ev.target.value; apply(); writeUrl(); }, 150);
  root.addEventListener('input', onInput);

  return {
    sameTarget: (n) => n.kind === kind && n.cat === ctx.cat && n.sub === ctx.sub && (kind !== 'season' || seasonNow(n.params) === season),
    update(n) { ctx.params = n.params; readParams(n.params); apply({ announceIt: false }); ctx.state.lastShelf = location.hash; },
    unmount() {
      root.removeEventListener('click', onClick);
      root.removeEventListener('change', onChange);
      root.removeEventListener('input', onInput);
    },
  };
}
