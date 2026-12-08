// The Events page, called News in Plan 19 section 3 (the owner renamed it): upcoming events and recent news for Singapore, then for Asia. The list is curated at build time
// (data/news.json, from the owner's approved research), and the page hides what has gone out of date in the visitor's own browser, using
// the visitor's own date, so a site that was last built a month ago never shows a finished event as upcoming.
//
// The two sections look different on purpose (Plan 18's layout rule): Singapore is a two-column grid of cards on a card-colour ground, and
// Asia is a single-column timeline grouped by month on an ink band, with the date blocks as accent squares.
import { getJSON } from './data.js';
import { icon } from './icons.js';
import { crumbsHTML } from './shell.js';
import { $, $$, announce, esc, fmtDate, safeUrl, setTitle } from './util.js';

export const DISCLAIMER = 'Dates come from the organisers and can change. Check the event\'s own page before you go.';
export const EMPTY = 'No upcoming items yet.';
export const NEWS_DAYS = 60;          // news older than this is hidden
export const NEWS_SHOWN = 6;          // news items shown before "Show more"
const TYPE = { event: 'Event', festival: 'Festival', tasting: 'Tasting', 'trade fair': 'Trade fair', release: 'Release', news: 'News' };
const SECTIONS = [{ key: 'singapore', title: 'Singapore' }, { key: 'asia', title: 'Asia' }];
const MONTH = new Intl.DateTimeFormat('en-GB', { month: 'short', timeZone: 'UTC' });
const MONTH_LONG = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });

const pad = (n) => String(n).padStart(2, '0');
const utc = (iso) => new Date(`${iso}T00:00:00Z`);
/** The visitor's own date, YYYY-MM-DD, in their own time zone. */
export function todayISO() { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; }
export function addDays(iso, n) { const d = utc(iso); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }

/** What is still worth showing on `today`: events that have not ended (soonest first) and news from the last 60 days (newest first). */
export function visibleItems(items, today) {
  const cutoff = addDays(today, -NEWS_DAYS);
  const events = items.filter((i) => i.type !== 'news' && (i.end || i.start) >= today).sort((a, b) => a.start.localeCompare(b.start) || a.title.localeCompare(b.title));
  const news = items.filter((i) => i.type === 'news' && i.published >= cutoff).sort((a, b) => b.published.localeCompare(a.published) || a.title.localeCompare(b.title));
  return { events, news };
}

const ext = (url, label, cls = 'btn btn--small btn--plain') => !safeUrl(url) ? '' : `<a class="${cls}" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${label}<span class="sr-only"> (opens in a new tab)</span></a>`;

/** The date block: the day in big numerals over the month in mono, with the end of a range under it. */
export function dateBlock(e, today) {
  const s = utc(e.start); const en = utc(e.end || e.start);
  const multi = (e.end || e.start) !== e.start;
  const sameMonth = s.getUTCMonth() === en.getUTCMonth() && s.getUTCFullYear() === en.getUTCFullYear();
  const to = multi ? `<span class="db-to" aria-hidden="true">to ${en.getUTCDate()}${sameMonth ? '' : ` ${MONTH.format(en)}`}</span>` : '';
  const year = s.getUTCFullYear() !== Number(today.slice(0, 4)) ? `<span class="db-y" aria-hidden="true">${s.getUTCFullYear()}</span>` : '';
  const spoken = multi ? `${fmtDate(e.start)} to ${fmtDate(e.end)}` : fmtDate(e.start);
  return `<span class="date-block"><span class="sr-only">${esc(spoken)}</span><span class="db-d" aria-hidden="true">${s.getUTCDate()}</span><span class="db-m" aria-hidden="true">${MONTH.format(s)}</span>${to}${year}</span>`;
}

export function eventHTML(e, today, level = 3) {
  const where = [e.city, e.country].filter(Boolean).join(', ');
  const tags = (e.tags || []).map((t) => `<span class="tag tag--mini">${esc(t)}</span>`).join('');
  return `<article class="event" data-id="${esc(e.id)}">
  ${dateBlock(e, today)}
  <div class="event-body">
    <div class="event-top"><span class="kind">${esc(TYPE[e.type] || e.type)}</span>${tags}</div>
    <h${level} class="event-title">${esc(e.title)}</h${level}>
    ${where ? `<p class="event-where">${esc(where)}</p>` : ''}
    ${e.summary ? `<p class="event-sum">${esc(e.summary)}</p>` : ''}
    <p class="event-link">${ext(e.url, `Details ${icon('arrow-up-right', 16)}`)}</p>
  </div>
</article>`;
}

function newsHTML(items, key) {
  const rows = items.map((n, i) => `<li class="nl-item"${i >= NEWS_SHOWN ? ' hidden data-more' : ''}>
  ${safeUrl(n.url) ? `<a class="nl-title" href="${esc(n.url)}" target="_blank" rel="noopener noreferrer">${esc(n.title)}<span class="sr-only"> (opens in a new tab)</span></a>` : `<span class="nl-title">${esc(n.title)}</span>`}
  <span class="nl-meta">${esc(fmtDate(n.published))}${n.source ? `, ${esc(n.source)}` : ''}</span>
  ${n.summary ? `<span class="nl-sum">${esc(n.summary)}</span>` : ''}
</li>`).join('');
  const left = items.length - NEWS_SHOWN;
  return `<ul class="news-list" aria-label="${esc(key)} news">${rows}</ul>${left > 0 ? `<p class="news-more"><button type="button" class="btn btn--small btn--plain" data-show-more>Show more (${left} more)</button></p>` : ''}`;
}

function horizonHTML(list) {
  list = (list || []).filter((h) => safeUrl(h.url));
  if (!list.length) return '';
  return `<aside class="box horizon" aria-label="On the horizon"><h3>On the horizon</h3><ul>${list.map((h) => `<li><a href="${esc(h.url)}" target="_blank" rel="noopener noreferrer">${esc(h.name)}<span class="sr-only"> (opens in a new tab)</span></a><span class="mono">Usually ${esc(h.month)}</span></li>`).join('')}</ul></aside>`;
}

/** One section's body. Singapore is a card grid; Asia is a timeline grouped by month. */
function sectionBody(key, items, horizon, today, checked) {
  const { events, news } = visibleItems(items, today);
  let upcoming = '';
  if (events.length) {
    if (key === 'asia') {
      const months = new Map();
      for (const e of events) { const m = e.start.slice(0, 7); if (!months.has(m)) months.set(m, []); months.get(m).push(e); }
      upcoming = `<ol class="timeline">${[...months].map(([m, list]) => `<li class="tl-month"><h3 class="tl-h">${esc(MONTH_LONG.format(utc(`${m}-01`)))}</h3><div class="tl-list">${list.map((e) => eventHTML(e, today, 4)).join('')}</div></li>`).join('')}</ol>`;
    } else {
      upcoming = `<div class="event-grid">${events.map((e) => eventHTML(e, today, 4)).join('')}</div>`;
    }
    upcoming = `<h3 class="part-h">Upcoming</h3>${upcoming}`;
  }
  const recent = news.length ? `<h3 class="part-h">News</h3>${newsHTML(news, key)}` : '';
  let empty = '';
  if (!events.length && !news.length) {
    const had = items.length > 0;
    empty = `<div class="box empty news-empty"><p>${had ? `Everything listed here has passed.${checked ? ` Last checked ${esc(fmtDate(checked))}.` : ''}` : EMPTY}</p></div>`;
  }
  return `${upcoming}${recent}${empty}${horizonHTML(horizon)}`;
}

export async function mount(root, ctx) {
  setTitle('Events');
  let data;
  try { data = await getJSON('news.json'); } catch { data = { checked: null, singapore: [], asia: [], horizon: {} }; }
  const today = todayISO();
  const checked = data.checked || '';
  const line = checked ? `Sake and drinks events and news. Last checked ${fmtDate(checked)}.` : 'Sake and drinks events and news. Not checked yet.';

  const parts = SECTIONS.map(({ key, title }, i) => {
    const body = sectionBody(key, data[key] || [], data.horizon?.[key], today, checked);
    const head = `<h2 class="sec-h" id="h-${key}">${esc(title)}</h2>`;
    return i === 0
      ? `<section class="news-ground news-sg" aria-labelledby="h-${key}"><div class="wrap">${head}${body}</div></section>`
      : `<section class="news-band news-asia" aria-labelledby="h-${key}"><div class="wrap">${head}${body}</div></section>`;
  });

  root.innerHTML = `${crumbsHTML([{ label: 'Events' }])}
<div class="news-page">
  <div class="wrap"><header class="titleblock titleblock--ink"><h1 tabindex="-1">Events</h1><p class="blurb">${esc(line)}</p></header></div>
  ${parts.join('')}
  <div class="wrap"><p class="disclaimer mono">${esc(DISCLAIMER)}</p></div>
</div>`;

  const onClick = (ev) => {
    const btn = ev.target.closest('[data-show-more]');
    if (!btn) return;
    const list = btn.closest('.news-more').previousElementSibling;
    const hidden = $$('[data-more]', list);
    for (const li of hidden) li.hidden = false;
    btn.closest('.news-more').remove();
    hidden[0]?.querySelector('a')?.focus();
    announce(`${hidden.length} more news items shown`);
  };
  root.addEventListener('click', onClick);
  return { unmount() { root.removeEventListener('click', onClick); } };
}
