// The drink page (Plan 18 section 3.4): the photo gallery and the quick facts, spec cards, tasting notes as segmented blocks, the story,
// the Tab (visits) and the maker with more from them. Everything is flat blocks on the paper ground.
import { cardHTML } from './cards.js';
import { emptyHTML, glossaryEntry, loadGlossary } from './chrome.js';
import { getJSON, img } from './data.js';
import { icon } from './icons.js';
import { crumbsHTML } from './shell.js';
import { drinkShell } from './shells.js';
import { specCardsHTML, fitSpecs } from './specs.js';

// Plan 25: the Serve row as five zone blocks. `temp` is {best, ok, text, tip}; zones in neither list stay unlit.
const ZONES = [['cold', 'Cold', '0-10°'], ['cool', 'Cool', '10-15°'], ['room', 'Room', '15-25°'], ['warm', 'Warm', '25-45°'], ['hot', 'Hot', '45-60°']];
function serveBlockHTML(t) {
  const best = new Set(t.best || []); const ok = new Set(t.ok || []);
  const list = (s) => ZONES.filter(([k]) => s.has(k)).map(([k]) => k).join(', ');
  const label = `Serving temperature. Best: ${list(best)}.${ok.size ? ` Also works: ${list(ok)}.` : ''}`;
  const zones = ZONES.map(([k, name, range]) => `<div class="serve-zone ${best.has(k) ? 'serve-zone--best' : ok.has(k) ? 'serve-zone--ok' : 'serve-zone--off'}"><span class="serve-strip"></span><span class="serve-name">${name}</span><span class="serve-range">${range}</span></div>`).join('');
  return `<div class="serve-block"><span class="serve-label">Serve</span><p class="serve-head">${esc(t.text)}</p>
  <div class="serve-bar" role="img" aria-label="${esc(label)}">${zones}</div>
  ${best.size && ok.size ? '<p class="serve-key"><span class="serve-sw serve-sw--best"></span>Best <span class="serve-sw serve-sw--ok"></span>Also works</p>' : ''}
  ${t.tip ? `<p class="serve-tip">${esc(t.tip)}</p>` : ''}</div>`;
}
import { $, $$, esc, fmtDate, num, setTitle, short, sizeShort, stars } from './util.js';

const isHangul = (s) => /[ᄀ-ᇿ㄰-㆏가-힯]/.test(s || '');
const COLOUR = { colourless: '#f4f1e4', 'lemon-green': '#e1ea9a', lemon: '#efe27a', gold: '#dfb73d', amber: '#c4842a', brown: '#774a22' };

/** A scale shown as filled segments only, with no track behind them: the value's step out of the scale's steps. */
function segments(label, value, steps) {
  if (!steps?.length) return `<span class="word">${esc(value)}</span>`;
  const i = steps.indexOf(value);
  const on = i < 0 ? 0 : i + 1;
  const txt = i < 0 ? `${label}: ${value}` : `${label}: ${value}, ${on} of ${steps.length}`;
  return `<span class="segs" role="img" aria-label="${esc(txt)}">${'<i></i>'.repeat(on)}</span><span class="word" aria-hidden="true">${esc(value)}</span>`;
}

function tastingHTML(t) {
  const sc = t.scales || {};
  const row = (k, v) => `<div class="t-row"><dt>${k}</dt><dd>${v}</dd></div>`;
  const tags = (arr) => (arr?.length ? `<span class="aroma">${arr.map((a) => `<span class="tag">${esc(a)}</span>`).join('')}</span>` : '');
  const group = (title, body) => (body ? `<section class="box t-group"><h3>${title}</h3><dl>${body}</dl></section>` : '');
  let body = '';
  const a = t.appearance;
  if (a) {
    const words = [a.clarity, a.intensity, a.colour].filter(Boolean).join(', ');
    const sw = a.colour ? `<span class="swatch" style="--sw:${COLOUR[a.colour] || '#eee'}" aria-hidden="true"></span>` : '';
    body = row('Look', `${sw}<span class="word">${esc(words)}</span>${a.other ? `<span class="word">${esc(a.other)}</span>` : ''}`);
  }
  const look = group('Appearance', body);
  const n = t.nose;
  body = '';
  if (n) {
    if (n.condition) body += row('Condition', `<span class="word">${esc(n.condition)}</span>`);
    if (n.intensity) body += row('Intensity', segments('Nose intensity', n.intensity, sc.noseIntensity));
    if (n.aroma?.length) body += row('Aroma', tags(n.aroma));
  }
  const nose = group('Nose', body);
  const p = t.palate;
  body = '';
  if (p) {
    for (const [label, key] of [['Sweetness', 'sweetness'], ['Acidity', 'acidity'], ['Umami', 'umami'], ['Alcohol', 'alcohol'], ['Body', 'body'], ['Flavour intensity', 'flavourIntensity'], ['Finish', 'finish']]) {
      if (p[key]) body += row(label, segments(label, p[key], sc[key]));
    }
    if (p.mousse) body += row('Mousse', `<span class="word">${esc(p.mousse)}</span>`);
    if (p.flavour?.length) body += row('Flavour', tags(p.flavour));
    if (p.other) body += row('Other', `<span class="word">${esc(p.other)}</span>`);
  }
  const palate = group('Palate', body);
  const c = t.conclusion;
  body = '';
  if (c) {
    if (c.quality) body += row('Quality', `<span class="word strong">${esc(c.quality)}</span>`);
    const chips = [c.category, c.ginjo, c.production, c.special].filter(Boolean).map((x) => `<span class="tag">${esc(x)}</span>`).join('');
    if (chips) body += row('Class', `<span class="aroma">${chips}</span>`);
  }
  return [look, nose, palate, group('Conclusion', body)].join('');
}

const paragraphs = (text) => String(text).split(/\n\s*\n|\n/).map((p) => p.trim()).filter(Boolean).map((p) => `<p>${esc(p)}</p>`).join('');
/** A visit for The Tab: date, size and where, with the place's name linking to its Shops page (Plan 19 section 2.4). */
const visitHTML = (v) => {
  const parts = [v.date && esc(fmtDate(v.date)), v.size && esc(sizeShort(v.size)), v.where && (v.place ? `<a href="#/shop/${encodeURIComponent(v.place)}">${esc(v.where)}</a>` : esc(v.where))].filter(Boolean);
  return parts.join(', ');
};

export async function mount(root, ctx) {
  const { ix, id, state } = ctx;
  await loadGlossary();
  let d;
  try {
    d = await getJSON(`drinks/${encodeURIComponent(id)}.json`);
  } catch {
    setTitle('Empty shelf');
    root.innerHTML = emptyHTML('This shelf is empty');
    return {};
  }
  const idxRec = ix.byId.get(d.id);
  const info = d.category && ix.subs.get(`${d.category}/${d.sub}`);
  const cat = d.category && ix.cats.get(d.category);
  const single = cat && cat.subcategories.length === 1;
  setTitle(d.name);

  const crumbs = [];
  if (cat) {
    crumbs.push({ label: cat.name, href: `#/${cat.key}` });
    if (!single) crumbs.push({ label: info.sub.name, href: `#/${cat.key}/${info.sub.key}` });
  }
  crumbs.push({ label: short(d.name) });
  const shelfHref = info ? (single ? `#/${cat.key}` : `#/${cat.key}/${info.sub.key}`) : '#/';
  const back = state.lastShelf && info && state.lastShelf.startsWith(shelfHref) ? state.lastShelf : shelfHref;

  // ---- hero: gallery on the left, the facts on the right ----------------------------------------------------------
  const photos = d.photos || [];
  const gallery = photos.length
    ? `<button type="button" class="box photo-main" id="photo-main" aria-label="Open the photo larger"><img id="main-img" src="${esc(img(photos[0].web))}" alt="${esc(photos[0].caption)} of ${esc(d.name)}" width="${photos[0].w}" height="${photos[0].h}" fetchpriority="high"></button>
${photos.length > 1 ? `<ul class="thumbs" aria-label="Photos">${photos.map((p, i) => `<li><button type="button" class="thumb${i === 0 ? ' on' : ''}" data-i="${i}" aria-label="Show ${esc(p.caption.toLowerCase())}" aria-pressed="${i === 0}"><img src="${esc(img(p.web))}" alt="" loading="lazy"></button></li>`).join('')}</ul>` : ''}`
    : `<div class="box photo-none cat-${esc(d.category || '')}"><span class="stand" aria-hidden="true">${drinkShell(idxRec || { category: d.category, sub: d.sub }, ix)}</span><span class="tag">No photo yet</span></div>`;

  const pr = d.producer;
  const nativeLang = pr.native ? (isHangul(pr.native) ? 'ko' : 'ja') : '';
  const makerLine = pr.key
    ? `<a href="#maker" data-jump="maker">${esc(pr.name)}</a>${pr.location ? `, ${esc(pr.location)}` : ''}`
    : (pr.location ? esc(pr.location) : '');
  const facts = [];
  if (d.abv != null) facts.push(['ABV', `${num(d.abv)}%`]);
  const sizes = [...new Set(d.visits.map((v) => v.size).filter(Boolean))];
  if (sizes.length) facts.push(['Size', sizes.map(sizeShort).join(', ')]);
  facts.push(['Had', d.visits.length === 1 ? 'Once' : `${d.visits.length} times`]);
  const styleTags = d.styles.length ? `<ul class="style-tags" aria-label="Styles">${d.styles.map((t) => `<li>${glossaryEntry(t)
    ? `<button type="button" class="tag gl" data-term="${esc(glossaryEntry(t).term)}" aria-expanded="false">${esc(t)}</button>`
    : `<span class="tag">${esc(t)}</span>`}</li>`).join('')}</ul>` : '';
  const prevRec = d.prev && ix.byId.get(d.prev);
  const nextRec = d.next && ix.byId.get(d.next);
  const hasNav = d.prev && d.next && d.prev !== d.id;

  const hero = `<div class="drink-hero">
  <div class="gallery">${gallery}</div>
  <div class="dh-copy">
    <div class="dh-top">${cat ? `<a class="chip chip--${esc(cat.key)}" href="${esc(shelfHref)}">${esc(cat.name)}${single ? '' : `, ${esc(info.sub.name)}`}</a>` : ''}${d.favourite ? `<span class="fav-line">${icon('star-fill', 18)} Favourite</span>` : ''}</div>
    <h1 tabindex="-1">${esc(d.name)}</h1>
    ${makerLine ? `<p class="maker-line">${makerLine}</p>` : ''}
    <dl class="qfacts">${facts.map(([k, v]) => `<div><dt>${k}</dt><dd class="num">${esc(v)}</dd></div>`).join('')}</dl>
    ${d.rating != null ? `<p class="rating">${stars(d.rating)}</p>` : ''}
    ${styleTags}
    <div class="dh-nav">
      <a class="btn btn--plain btn--small" href="${esc(back)}">${icon('caret-left', 16)} Back to ${info ? esc(single ? cat.name : info.sub.name) : 'home'}</a>
      ${hasNav ? `<a class="btn btn--plain btn--small" href="#/drink/${encodeURIComponent(d.prev)}" rel="prev" aria-label="Previous: ${esc(prevRec?.name || '')}">${icon('caret-left', 16)} Prev</a>
      <a class="btn btn--plain btn--small" href="#/drink/${encodeURIComponent(d.next)}" rel="next" aria-label="Next: ${esc(nextRec?.name || '')}">Next ${icon('caret-right', 16)}</a>` : ''}
    </div>
  </div>
</div>`;

  // ---- sections ------------------------------------------------------------------------------------------------------
  const cards = specCardsHTML(d.spec, { withTerms: true, flavour: idxRec?.profile ? { profile: idxRec.profile, estimated: idxRec.profileEstimated } : null });
  const specs = cards ? `<section class="block" aria-labelledby="h-spec"><h2 class="sec-h" id="h-spec">Specs</h2><div class="specs">${cards}</div></section>` : '';
  const wsetNote = glossaryEntry('WSET-style tasting')?.def || '';
  const tasting = d.tasting ? `<section class="block" aria-labelledby="h-glass"><h2 class="sec-h" id="h-glass">Tasting notes</h2>
  ${wsetNote ? `<p class="wset muted">${esc(wsetNote)}</p>` : ''}
  <div class="t-grid">${tastingHTML(d.tasting)}</div></section>` : '';
  const story = d.story ? `<section class="block story-block" aria-labelledby="h-story"><div class="box story-card"><h2 class="spec-label" id="h-story">The story</h2><div class="prose">${paragraphs(d.story)}</div></div></section>` : '';
  // Plan 24 section 3: sourced tasting notes, never the owner's own opinion. Rows without a value are left out; no entry, no card.
  const notesCard = d.palate?.rows?.length ? `<section class="block notes-block" aria-labelledby="h-notes"><div class="box notes-card"><h2 class="spec-label" id="h-notes">Tasting notes</h2>
  <dl class="notes-rows">${d.palate.rows.filter((r) => !(d.palate.temp && r.label === 'Serve')).map((r) => `<div class="notes-row"><dt>${esc(r.label)}</dt><dd>${esc(r.text)}</dd></div>`).join('')}</dl>
  ${d.palate.temp ? serveBlockHTML(d.palate.temp) : ''}
  ${d.palate.source ? `<p class="notes-source">${esc(d.palate.source)}</p>` : ''}</div></section>` : '';
  const visitTags = d.visits.map((v) => `<li class="tag">${visitHTML(v) || 'A visit'}${v.note ? `, ${esc(v.note)}` : ''}</li>`).join('');
  const hasVisitInfo = d.visits.length > 1 || d.visits[0]?.date || d.visits[0]?.where;
  const tab = hasVisitInfo ? `<section class="block" aria-labelledby="h-tab"><h2 class="sec-h" id="h-tab">The Tab</h2><ul class="tab-list">${visitTags}</ul></section>` : '';

  let makerInner;
  if (pr.key) {
    const more = d.moreFromProducer.map((mid) => ix.byId.get(mid)).filter(Boolean);
    makerInner = `<div class="box maker-box"><h3 class="maker-name">${esc(pr.name)}${pr.native ? ` <span class="native" lang="${nativeLang}">${esc(pr.native)}</span>` : ''}</h3>
  <p class="mono muted">${[pr.location, pr.founded ? `Est. ${pr.founded}` : ''].filter(Boolean).map(esc).join(', ')}</p>
  ${pr.about ? `<p>${esc(pr.about)}</p>` : ''}
  <p class="maker-links"><a class="btn" href="#/producer/${encodeURIComponent(pr.key)}">Visit the maker ${icon('arrow-right', 18)}</a>${pr.url ? ` <a class="btn btn--plain" href="${esc(pr.url)}" target="_blank" rel="noopener noreferrer">Website ${icon('arrow-up-right', 16)}</a>` : ''}</p></div>
  ${more.length ? `<h3 class="more-h">More from ${esc(pr.name)}</h3><div class="arrivals mini" tabindex="0" role="region" aria-label="More from ${esc(pr.name)}, scroll sideways">${more.map((m) => cardHTML(m, ix)).join('')}</div>` : ''}`;
  } else {
    makerInner = `<p class="mono">Maker not recorded${pr.location ? `, ${esc(pr.location)}` : ''}.</p>`;
  }
  const quizLine = `<p class="quiz-nudge"><a href="#/quiz">Not your thing? Take the quiz ${icon('arrow-right', 16)}</a></p>`;
  const maker = `<section class="block" id="maker" tabindex="-1" aria-labelledby="h-maker"><h2 class="sec-h" id="h-maker">The maker</h2>${makerInner}</section>`;

  root.innerHTML = `${crumbsHTML(crumbs)}<div class="wrap page drink-page">${hero}${story}${notesCard}${specs}${tasting}${tab}${quizLine}${maker}</div>`;

  // ---- photo switching and lightbox ------------------------------------------------------------------------------------
  let cur = 0;
  const mainImg = $('#main-img', root);
  function show(i) {
    cur = i;
    const p = photos[i];
    mainImg.src = img(p.web); mainImg.width = p.w; mainImg.height = p.h;
    mainImg.alt = `${p.caption} of ${d.name}`;
    $$('.thumb', root).forEach((b, k) => { b.classList.toggle('on', k === i); b.setAttribute('aria-pressed', String(k === i)); });
  }
  let lb = null; let lbFrom = null;
  function openLightbox() {
    if (lb || !photos.length) return;
    lbFrom = document.activeElement;
    lb = document.createElement('div');
    lb.className = 'lightbox';
    lb.setAttribute('role', 'dialog'); lb.setAttribute('aria-modal', 'true'); lb.setAttribute('aria-label', `Photos of ${d.name}`);
    lb.innerHTML = `<button type="button" class="btn btn--plain lb-close" aria-label="Close">${icon('x', 22)}</button>
<button type="button" class="btn btn--plain lb-nav lb-prev" aria-label="Previous photo"${photos.length < 2 ? ' hidden' : ''}>${icon('caret-left', 22)}</button>
<figure><img alt=""><figcaption class="tag"></figcaption></figure>
<button type="button" class="btn btn--plain lb-nav lb-next" aria-label="Next photo"${photos.length < 2 ? ' hidden' : ''}>${icon('caret-right', 22)}</button>`;
    document.body.appendChild(lb);
    document.body.classList.add('no-scroll');
    const paint = () => {
      const p = photos[cur];
      $('img', lb).src = img(p.web); $('img', lb).alt = `${p.caption} of ${d.name}`;
      $('figcaption', lb).textContent = `${p.caption}${photos.length > 1 ? `, ${cur + 1} of ${photos.length}` : ''}`;
    };
    paint();
    const step = (n) => { cur = (cur + n + photos.length) % photos.length; show(cur); paint(); };
    lb.addEventListener('click', (ev) => {
      if (ev.target.closest('.lb-close') || ev.target === lb) closeLightbox();
      else if (ev.target.closest('.lb-prev')) step(-1);
      else if (ev.target.closest('.lb-next')) step(1);
    });
    let x0 = null;
    lb.addEventListener('touchstart', (ev) => { x0 = ev.touches[0].clientX; }, { passive: true });
    lb.addEventListener('touchend', (ev) => {
      if (x0 == null || photos.length < 2) return;
      const dx = ev.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 40) step(dx < 0 ? 1 : -1);
      x0 = null;
    });
    lb._step = step;
    $('.lb-close', lb).focus();
  }
  function closeLightbox() {
    if (!lb) return;
    lb.remove(); lb = null;
    document.body.classList.remove('no-scroll');
    (lbFrom || $('#photo-main', root))?.focus?.();
  }
  const onKey = (ev) => {
    if (lb) {
      if (ev.key === 'Escape') { ev.preventDefault(); closeLightbox(); }
      else if (ev.key === 'ArrowLeft') lb._step(-1);
      else if (ev.key === 'ArrowRight') lb._step(1);
      else if (ev.key === 'Tab') {
        const f = $$('button:not([hidden])', lb);
        if (ev.shiftKey && document.activeElement === f[0]) { ev.preventDefault(); f[f.length - 1].focus(); }
        else if (!ev.shiftKey && document.activeElement === f[f.length - 1]) { ev.preventDefault(); f[0].focus(); }
      }
      return;
    }
    if (document.body.classList.contains('no-scroll') || ev.target.closest?.('input, textarea, select') || ev.altKey || ev.ctrlKey || ev.metaKey) return;
    if (ev.key === 'ArrowLeft' && d.prev && d.prev !== d.id) location.hash = `#/drink/${encodeURIComponent(d.prev)}`;
    else if (ev.key === 'ArrowRight' && d.next && d.next !== d.id) location.hash = `#/drink/${encodeURIComponent(d.next)}`;
  };
  document.addEventListener('keydown', onKey);
  const onClick = (ev) => {
    if (ev.target.closest('#photo-main')) { openLightbox(); return; }
    const t = ev.target.closest('.thumb');
    if (t) { show(Number(t.dataset.i)); return; }
    const jump = ev.target.closest('[data-jump="maker"]');
    if (jump) { ev.preventDefault(); const m = $('#maker', root); m?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' }); m?.focus({ preventScroll: true }); }
  };
  root.addEventListener('click', onClick);
  const stopFit = fitSpecs($('.specs', root) || root);
  return { unmount() { stopFit(); closeLightbox(); document.removeEventListener('keydown', onKey); root.removeEventListener('click', onClick); } };
}
