// The maker page (Plan 18 section 3.5): a header block with the name, place and facts, the story, the map framed to the province, their
// bottles as a card grid, and rows of related makers. The map code (mapgl.js, map.js) is unchanged; only its look is restyled.
import { cardHTML } from './cards.js';
import { emptyHTML } from './chrome.js';
import { getJSON } from './data.js';
import { icon } from './icons.js';
import { mapMode, drawMakerMap } from './mapgl.js';
import { crumbsHTML } from './shell.js';
import { $, esc, plural, safeUrl, setTitle } from './util.js';

const isHangul = (s) => /[ᄀ-ᇿ㄰-㆏가-힯]/.test(s || '');

/** A maker as a row box with an edge in the colour of the maker's main category, the drinks count and a star for a favourite. Used on the
 * Makers page and in the Related and More from rows. */
export const makerTile = (p, relation) => `<a class="maker-row cat-${esc(p.main || '')}" href="#/producer/${encodeURIComponent(p.key)}">
  <span class="mr-main"><span class="mr-name">${esc(p.name)}</span><span class="mr-loc">${esc(relation || [p.region, p.country].filter(Boolean).join(', '))}</span></span>
  ${p.favourites ? `<span class="mr-star">${icon('star-fill', 16)}<span class="sr-only">Has a favourite</span></span>` : ''}
  ${p.drinkCount != null ? `<span class="mr-n num" aria-label="${plural(p.drinkCount, 'drink')}">${p.drinkCount}</span>` : ''}
</a>`;

export async function mount(root, ctx) {
  const { ix, key } = ctx;
  let p;
  try {
    p = await getJSON(`producers/${encodeURIComponent(key)}.json`);
  } catch {
    setTitle('Empty shelf');
    root.innerHTML = emptyHTML('This shelf is empty');
    return {};
  }
  const producers = await getJSON('producers.json');
  const pByKey = new Map(producers.map((x) => [x.key, x]));
  setTitle(p.name);

  const drinks = p.drinks.map((r) => ix.byId.get(r.id)).filter(Boolean);
  const nativeLang = p.native ? (isHangul(p.native) ? 'ko' : 'ja') : '';
  const t = p.tally;
  const tally = [plural(t.drinks, 'drink'), plural(t.categories, 'category', 'categories')];
  if (t.favourites > 0) tally.push(plural(t.favourites, 'favourite'));
  if (t.timesHad > t.drinks) tally.push(`had ${t.timesHad} times`);

  const facts = [];
  const add = (k, v) => { if (v) facts.push(`<div><dt>${k}</dt><dd>${v}</dd></div>`); };
  add('Location', esc(p.location || p.region || ''));
  add('Country', esc(p.country || ''));
  add('Founded', p.founded ? esc(p.founded) : '');
  add('Master brewer', esc(p.master || ''));
  add('Website', safeUrl(p.website) ? `<a href="${esc(p.website)}" target="_blank" rel="noopener noreferrer">${esc(hostOf(p.website) || p.website)} ${icon('arrow-up-right', 14)}</a>` : '');
  const brands = p.brands.length ? `<ul class="brand-tags" aria-label="Brands">${p.brands.map((b) => `<li class="tag">${esc(b)}</li>`).join('')}</ul>` : '';

  const head = `<header class="titleblock titleblock--maker cat-${esc(p.main || '')}">
  <h1 tabindex="-1">${esc(p.name)}${p.native ? ` <span class="native" lang="${nativeLang}">${esc(p.native)}</span>` : ''}</h1>
  <p class="count">${esc(tally.join(', '))}</p>
  <dl class="mfacts">${facts.join('')}</dl>
  ${brands}
</header>`;

  const story = p.about.length ? `<section class="block story" aria-labelledby="h-story"><h2 class="sec-h" id="h-story">The story</h2><div class="prose">${p.about.map((x) => `<p>${esc(x)}</p>`).join('')}</div>
  ${p.sources.length ? `<p class="sources muted">Sources: ${sourceLinks(p.sources)}</p>` : ''}</section>` : '';

  const wantsMap = !!p.cid && p.lat != null && !!p.prov;
  const mapBlock = wantsMap ? `<section class="block" id="map-block" aria-labelledby="h-map"><h2 class="sec-h" id="h-map">On the map</h2><div class="box map-frame mm-mini" id="locator"></div></section>` : '';

  const catOrder = ix.shelf.categories.map((c) => c.key);
  const groups = new Map();
  for (const d of drinks) { const k = d.category || '_'; if (!groups.has(k)) groups.set(k, []); groups.get(k).push(d); }
  const sortedKeys = [...groups.keys()].sort((a, b) => (catOrder.indexOf(a) + 100) % 100 - (catOrder.indexOf(b) + 100) % 100);
  const multi = sortedKeys.length > 1;
  let n = 0;
  const bottles = sortedKeys.map((k) => `${multi ? `<h3 class="group-h"><span class="chip chip--${esc(k)}">${esc(ix.cats.get(k)?.name || 'Other')}</span></h3>` : ''}<div class="grid">${groups.get(k).map((d) => cardHTML(d, ix, { shelfLine: true, eager: n++ < 8 })).join('')}</div>`).join('');
  const shelf = `<section class="block" aria-labelledby="h-bottles"><h2 class="sec-h" id="h-bottles">Their bottles</h2>${bottles}</section>`;

  const rows = (heading, tiles, id) => (tiles ? `<section class="block" aria-labelledby="${id}"><h2 class="sec-h" id="${id}">${heading}</h2><div class="maker-rows">${tiles}</div></section>` : '');
  const related = p.related.map((r) => { const rec = pByKey.get(r.key); return rec ? makerTile(rec, r.relationship || '') : ''; }).join('');
  const region = p.moreFromRegion.map((k) => pByKey.get(k)).filter(Boolean).map((x) => makerTile(x)).join('');

  root.innerHTML = `${crumbsHTML([{ label: 'Makers', href: '#/makers' }, { label: p.name }])}
<div class="wrap page maker-page">${head}${story}${mapBlock}${shelf}${rows('Related makers', related, 'h-rel')}${rows(`More from ${esc(p.region || p.location || '')}`, region, 'h-reg')}</div>`;

  let gone = false;
  let stage = null;
  if (wantsMap) {
    const loc = $('#locator', root);
    const job = drawMakerMap(loc, { p }).then(({ drawn, stage: st }) => {
      stage = st || null;
      if (gone) { st?.destroy(); return; }
      if (!drawn) $('#map-block', root)?.remove();                      // a map that cannot place the province is left out, never shown unmarked
    });
    if (!mapMode().real) await job;
  }
  return { unmount() { gone = true; stage?.destroy(); } };
}

/** Each host once, in source order (the official site first), linking to its first URL. */
function sourceLinks(urls) {
  const seen = new Map();
  urls.filter(safeUrl).forEach((u, i) => { const h = hostOf(u) || `source ${i + 1}`; if (!seen.has(h)) seen.set(h, u); });
  return [...seen].map(([h, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(h)} ${icon('arrow-up-right', 12)}</a>`).join(', ');
}

function hostOf(u) {
  try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return ''; }
}
