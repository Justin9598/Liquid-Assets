// Shared bits of the Shops pages (Plan 19 section 2): the kind labels, the visit range, the first sentence of a write-up, and the row of
// icon links (website and socials). The data is data/places.json, built from content/places.json and the ledger's Bought From column.
import { icon } from './icons.js';
import { esc, safeUrl } from './util.js';

export const KINDS = ['shop', 'bar', 'event', 'brewery', 'online', 'travel retail'];
export const KIND_ONE = { shop: 'Shop', bar: 'Bar', event: 'Event', brewery: 'Brewery', online: 'Online', 'travel retail': 'Travel retail' };
export const KIND_MANY = { shop: 'Shops', bar: 'Bars', event: 'Events', brewery: 'Breweries', online: 'Online', 'travel retail': 'Travel retail' };
const SOCIAL = { instagram: ['instagram-logo', 'Instagram'], facebook: ['facebook-logo', 'Facebook'], x: ['x-logo', 'X'], twitter: ['x-logo', 'X'],
  tiktok: ['tiktok-logo', 'TikTok'], youtube: ['youtube-logo', 'YouTube'] };

const MONTHS = new Intl.DateTimeFormat('en-GB', { month: 'short', year: 'numeric', timeZone: 'UTC' });
const monthOf = (iso) => MONTHS.format(new Date(`${iso}T00:00:00Z`));

/** "Oct 2025 to Nov 2026", or just "Nov 2026" when both ends fall in one month, or '' with no dated visit. */
export function visitRange(p) {
  if (!p.first) return '';
  const a = monthOf(p.first);
  const b = monthOf(p.last || p.first);
  return a === b ? a : `${a} to ${b}`;
}

/** The first sentence of a write-up, for the card. */
export function firstSentence(text) {
  const t = String(text || '').trim();
  const m = t.match(/^.*?[.!?](?=\s|$)/s);
  return m ? m[0] : t;
}

export const isHangul = (s) => /[ᄀ-ᇿ㄰-㆏가-힯]/.test(s || '');
export const isKana = (s) => /[぀-ヿ]/.test(s || '');
/** A lang attribute for a native name, when the script tells which language it is. */
export const nativeLang = (s) => (isHangul(s) ? ' lang="ko"' : isKana(s) ? ' lang="ja"' : '');

export const kindChip = (p) => (p.kind ? `<span class="kind kind--${esc(p.kind.replace(' ', '-'))}">${esc(KIND_ONE[p.kind] || p.kind)}</span>` : '');

/** The icon and the name for a social network; an unknown one gets the plain link glyph. */
export const socialOf = (network) => SOCIAL[String(network || '').toLowerCase()] || ['link', network || 'Link'];

/** The place's links as [icon, label, url]: the website first, then each social. */
export function linksOf(p) {
  const links = [];
  if (safeUrl(p.website)) links.push(['globe', 'Website', p.website]);
  for (const s of p.socials || []) { const [ic, label] = socialOf(s.network); if (safeUrl(s.url)) links.push([ic, label, s.url]); }
  return links;
}

/** Round icon-only links for a card: the name of each is its accessible label. */
export function iconLinksHTML(p) {
  const links = linksOf(p);
  if (!links.length) return '';
  return `<span class="place-links">${links.map(([ic, label, url]) => `<a class="icon-link" href="${esc(url)}" target="_blank" rel="noopener noreferrer" aria-label="${esc(`${label} for ${p.name} (opens in a new tab)`)}">${icon(ic, 22)}</a>`).join('')}</span>`;
}

/** The "open in a map" buttons the build worked out for a place, Google Maps first, then Naver Map (no map is embedded). */
export const mapLinksOf = (p) => (p.mapLinks || []).filter((m) => safeUrl(m.url));
