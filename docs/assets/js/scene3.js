// Scene engine (Plan 01 sections 2.3 to 2.5, Plan 07): a rendered plate scaled to cover the viewport, with live layers
// positioned in plate percentages from data/scene.json. Wide for landscape, tall for phones. A plate that is missing
// shows a plain placeholder in its place, so the layout can still be checked.
import { img } from './data.js';
import { esc } from './util.js';

const pct = (v) => `${+(v * 100).toFixed(3)}%`;

/** Query string from the page URL merged with the hash query, so both `?scene=v3` and `#/?scene=v3` work. */
export function sceneQuery(hashParams) {
  const q = new URLSearchParams(location.search);
  if (hashParams) for (const [k, v] of hashParams) q.set(k, v);
  return q;
}

export const wideQuery = window.matchMedia('(orientation: landscape) and (min-width: 768px)');
export const plateKind = () => (wideQuery.matches ? 'wide' : 'tall');

/** Absolute-position style for a shelf line: the row stands on the line and is as tall as the clear height above it. */
export function shelfStyle(s) {
  return `left:${pct(s.x0)};bottom:${pct(1 - s.y)};width:${pct(s.x1 - s.x0)};height:${pct(s.clear)}`;
}

const anchorStyle = (a) => `left:${pct(a.x)};top:${pct(a.y)}`;
export { anchorStyle };

export function plateHTML(P) {
  const f = P.files;
  if (f && (f.webp?.length || f.avif?.length)) {
    const set = (list) => list.map((x) => `${esc(img(x.url))} ${x.w}w`).join(', ');
    const largest = [...(f.webp || [])].sort((a, b) => b.w - a.w)[0] || f.avif[0];
    return `<picture class="plate">
${f.avif?.length ? `<source type="image/avif" srcset="${set(f.avif)}" sizes="max(100vw, calc(100dvh * ${P.ratio}))">` : ''}
${f.webp?.length ? `<source type="image/webp" srcset="${set(f.webp)}" sizes="max(100vw, calc(100dvh * ${P.ratio}))">` : ''}
<img src="${esc(img(largest.url))}" alt="" decoding="async" fetchpriority="high"></picture>`;
  }
  // plain placeholder plate: flat brick colour, oak shelf boards and counter at the manifest's measured positions
  const first = P.shelves[0];
  const last = P.shelves[P.shelves.length - 1];
  const bay = { x0: Math.min(...P.shelves.map((s) => s.x0)), x1: Math.max(...P.shelves.map((s) => s.x1)) };
  const shelves = P.shelves.map((s) => `<i class="ph-shelf" style="left:${pct(s.x0)};top:${pct(s.y)};width:${pct(s.x1 - s.x0)}"></i>`).join('');
  const sg = P.sign;
  return `<div class="plate placeholder" aria-hidden="true">
<i class="ph-bay" style="left:${pct(bay.x0)};width:${pct(bay.x1 - bay.x0)};top:${pct(first.y - first.clear)};height:${pct(last.y - first.y + first.clear)}"></i>
${shelves}
<i class="ph-sign" style="left:${pct(sg.x0)};top:${pct(sg.y0)};width:${pct(sg.x1 - sg.x0)};height:${pct(sg.y1 - sg.y0)}"></i>
<i class="ph-counter" style="top:${pct(P.counterTop)}"></i></div>`;
}

/** `?debug=scene`: the manifest's lines drawn over the plate, so alignment can be checked by eye. */
export function debugHTML(P) {
  const lines = P.shelves.map((s, i) => `<i class="dbg-clear" style="${shelfStyle(s)}"></i><i class="dbg-line" style="left:${pct(s.x0)};top:${pct(s.y)};width:${pct(s.x1 - s.x0)}"><b>shelf ${i}</b></i>`).join('');
  const sg = P.sign;
  const a = P.anchors;
  return `<div class="dbg" aria-hidden="true">
<i class="dbg-safe" style="left:19%;width:62%;top:8%;height:82%"><b>safe zone</b></i>
${lines}
<i class="dbg-sign" style="left:${pct(sg.x0)};top:${pct(sg.y0)};width:${pct(sg.x1 - sg.x0)};height:${pct(sg.y1 - sg.y0)}"><b>sign</b></i>
<i class="dbg-line dbg-counter" style="left:0;top:${pct(P.counterTop)};width:100%"><b>counter top</b></i>
<i class="dbg-pt" style="${anchorStyle(a.slate)}"><b>slate</b></i><i class="dbg-pt" style="${anchorStyle(a.menu)}"><b>menu</b></i></div>`;
}

export { shellBottle } from './shells.js';
