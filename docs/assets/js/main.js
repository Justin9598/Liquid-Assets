// Entry point: hash router and page lifecycle. Hash routes work on GitHub Pages without server-side routing.
//
// Plan 18: every page sits in the same shell, a sticky header (mark, links, search, Menu on phones) above the page and the footer
// below it. Every address from the earlier sites still works: the router resolves the same hash shapes, and the alias table
// (data/aliases.json) sends old addresses to where they live now.
import { emptyHTML, loadGlossary, wireGlossary } from './chrome.js';
import { getBuild, getIndex, getJSON, getSections, initData } from './data.js';
import { ensureDefs } from './labels.js';
import { loadScene } from './shells.js';
import { mountFooter, mountHeader } from './shell.js';
import { $, esc, parseHash, setTitle } from './util.js';

const app = $('#page');
const state = { lastShelf: null, picked: {} };
let current = null; // { name, handle }
let routing = 0;
let header = null;

const PAGES = {
  home: () => import('./home.js'),
  about: () => import('./about.js'),
  list: () => import('./list.js'),
  drink: () => import('./drink.js'),
  producer: () => import('./producer.js'),
  makers: () => import('./makers.js'),
  shops: () => import('./shops.js'),
  shop: () => import('./shop.js'),
  events: () => import('./news.js'),
  quiz: () => import('./quiz.js'),
};
/** Which header link is the current one, by page name. */
const NAV_OF = { home: 'home', about: 'about', makers: 'makers', producer: 'makers', shops: 'shops', shop: 'shops', events: 'events' };

function emptyShelf(message = 'This shelf is empty') {
  setTitle('Empty shelf');
  document.body.dataset.page = 'empty';
  app.innerHTML = emptyHTML(message);
}

/** Old addresses (Plan 10 section 2.5): the build's alias table, data/aliases.json, says where each one lives now. The swap uses
 * location.replace, so it adds no history entry. Returns true when it redirected. */
let aliases = { routes: [], producers: {} };
function applyAliases() {
  const { segs } = parseHash();
  if (!segs.length) return false;
  const query = location.hash.includes('?') ? location.hash.slice(location.hash.indexOf('?')) : '';
  let to = null;
  if (segs[0] === 'producer' && segs.length === 2 && aliases.producers[segs[1]]) to = ['producer', aliases.producers[segs[1]]];
  else if (segs[0] === 'umeshu' && segs.length > 1 && segs[1] !== 'all') to = ['umeshu'];       // the pre-rename #/umeshu/<kind>
  else {
    for (const r of aliases.routes) {
      const from = r.from.split('/');
      if (from.length !== segs.length || !from.every((f, i) => f === '*' || f === segs[i])) continue;
      const star = segs[from.indexOf('*')];
      to = r.to.split('/').map((s) => (s === '*' ? star : s));
      break;
    }
  }
  if (!to) return false;
  location.replace(`#/${to.map(encodeURIComponent).join('/')}${query}`);
  return true;
}

function resolve(ix) {
  const { segs, params } = parseHash();
  if (!segs.length) return { name: 'home', cat: null, segs, params };
  const [a, b] = segs;
  if (segs.length === 1 && a === 'about') return { name: 'about', segs, params };
  if (a === 'makers' && segs.length === 1) return { name: 'makers', segs, params };
  if (a === 'events' && segs.length === 1) return { name: 'events', segs, params };
  if (a === 'quiz' && (segs.length === 1 || (segs.length === 3 && b === 'r'))) return { name: 'quiz', segs, params };
  if (a === 'shops' && segs.length === 1) return { name: 'shops', segs, params };
  if (a === 'shop' && b && segs.length === 2) return { name: 'shop', key: b, segs, params };
  if (a === 'producer' && b && segs.length === 2) return { name: 'producer', key: b, segs, params };
  if (a === 'drink' && b && segs.length === 2) return { name: 'drink', id: b, segs, params };
  if (segs.length === 1 && (a === 'new' || a === 'season')) return { name: 'list', kind: a, segs, params };
  if (segs.length === 1 && ix.cats.has(a)) return { name: 'list', kind: 'cat', cat: a, segs, params };
  if (segs.length === 2 && ix.subs.has(`${a}/${b}`)) return { name: 'list', kind: 'sub', cat: a, sub: b, segs, params };
  return { name: 'notfound', segs, params };
}

/** `data-ready` on <body> is the "route ready" signal: set once the page is mounted, its data and map are in, the fonts are
 * loaded and any entry animation has finished; cleared as soon as a new route starts. Tests wait on it. */
const setReady = (on) => { if (on) document.body.dataset.ready = '1'; else delete document.body.dataset.ready; };
async function settled(ticket) {
  // Only animations that are running can finish, and a tab that is in the background never draws a frame, so the wait for
  // them is capped: the flag is always set soon after the page is mounted, never left unset for good.
  const cap = new Promise((r) => setTimeout(r, 1500));
  const run = async () => {
    await document.fonts?.ready;
    await Promise.all(app.getAnimations({ subtree: true }).filter((a) => a.playState === 'running' && a.effect?.getTiming().iterations !== Infinity).map((a) => a.finished.catch(() => {})));
  };
  await Promise.race([run(), cap]);
  if (ticket === routing) setReady(true);
}

async function route() {
  const ticket = ++routing;
  setReady(false);
  let ix;
  try {
    ix = await getIndex();
  } catch (err) {
    app.innerHTML = `<div class="wrap empty-page"><section class="box"><h1 tabindex="-1">The site data could not be loaded</h1><p>${esc(err.message)}. If you opened this page straight from a folder, serve it over http instead, for example with <code>preview.bat</code>.</p></section></div>`;
    return;
  }
  if (ticket !== routing) return;
  if (applyAliases()) return;                          // the new address takes over through its own hashchange
  if (!header) header = mountHeader($('#site-header'), ix);
  const ctx = { ...resolve(ix), ix, build: getBuild(), state };
  header.closeMenu();
  header.closeSearch();
  header.setPage(ctx.name === 'list' ? (ctx.kind === 'new' ? 'new' : '') : NAV_OF[ctx.name] || '');
  if (ctx.name === 'notfound') {
    current?.handle?.unmount?.();
    current = { name: 'notfound', handle: {} };
    emptyShelf();
    window.scrollTo(0, 0);
    $('h1', app)?.focus({ preventScroll: true });
    settled(ticket);
    return;
  }
  // same page: let it update itself (welcome selection swaps, shelf filters from the Back button)
  if (current && current.name === ctx.name && current.handle?.update && current.handle.sameTarget?.(ctx)) {
    current.handle.update(ctx);
    settled(ticket);
    return;
  }
  const mod = await PAGES[ctx.name]();
  if (ticket !== routing) return;
  current?.handle?.unmount?.();
  app.innerHTML = '';
  app.removeAttribute('aria-busy');
  document.body.dataset.page = ctx.name;
  const handle = (await mod.mount(app, ctx)) || {};
  if (ticket !== routing) { handle.unmount?.(); return; }
  current = { name: ctx.name, handle };
  if (ctx.name !== 'home') {
    window.scrollTo(0, 0);
    $('h1', app)?.focus({ preventScroll: true });
  }
  settled(ticket);
}

async function boot() {
  ensureDefs();
  wireGlossary();
  const build = await initData();
  try { aliases = await getJSON('aliases.json'); } catch { /* old addresses then simply land on the empty-shelf page */ }
  mountFooter($('#site-footer'), build);
  if (getSections().drinks) loadGlossary();
  try { await loadScene(); } catch { /* the shells fall back to nothing */ }
  window.addEventListener('hashchange', route);
  route();
}

boot();
