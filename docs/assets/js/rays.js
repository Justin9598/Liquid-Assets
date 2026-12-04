// The flavour shape (Plan 20 section 3.1, "block rays"): six rays of five square blocks from an ink square hub, 60 degrees apart, clockwise from
// the top: Dry, Rich, Zing, Savoury, Fizz, Funk. A ray is named by the high end of its scale, so more blocks always means more of it. Blocks
// 1 to the score are filled with the accent and an ink outline; the rest are empty outlines at 40% ink, so a score can be counted at a glance.
// An estimated profile has dashed outlines on its filled blocks. On a result card the drink's score is marked by a thick ink outline on one block
// of each ray, over the visitor's filled blocks. Colours come from CSS (brutal.css, .rays), so light and dark follow the theme.
import { esc } from './util.js';

export const RAYS = [
  { key: 'sweet', name: 'Dry', low: 'sweet' },
  { key: 'body', name: 'Rich', low: 'light' },
  { key: 'zing', name: 'Zing', low: 'soft' },
  { key: 'aroma', name: 'Savoury', low: 'fruity' },
  { key: 'fizz', name: 'Fizz', low: 'still' },
  { key: 'funk', name: 'Funk', low: 'clean' },
];
export const BLOCKS = 5;

/** The size of the drawing in px at and below which the labels are left off and the blocks are drawn bigger relative to the box. */
export const SMALL = 96;
/** The smallest a block may be drawn. Below this size the empty blocks are dropped and only the filled ones show. */
export const MIN_BLOCK_PX = 5;

/** Geometry in viewBox units. The big shape has labels beyond the fifth block; the small one has none and is packed tight so that a 64 px
 * drawing still gives blocks of 5 px. */
export function geometry(size) {
  if (size <= SMALL) {
    const b = 10; const r0 = 13; const step = 11;
    const half = r0 + (BLOCKS - 1) * step + b / 2 + 1;
    return { b, r0, step, half, vb: half * 2, hub: 6, labels: false, stroke: 1 };
  }
  const b = 20; const r0 = 30; const step = 24;
  return { b, r0, step, half: 170, vb: 340, hub: 16, labels: true, stroke: size >= 250 ? 2 : 1.5 };
}

/** Where a block is: its centre and the ray's angle (degrees clockwise from the top). `i` is 0 to 4 and `ray` is 0 to 5. */
export function blockAt(g, ray, i) {
  const th = (ray * 60 * Math.PI) / 180;
  const r = g.r0 + i * g.step;
  return { x: +(g.half + r * Math.sin(th)).toFixed(2), y: +(g.half - r * Math.cos(th)).toFixed(2), angle: ray * 60 };
}

/** The text read by a screen reader and shown on hover: "Flavour: dry 4, rich 3, zing 4, savoury 2, fizz 2, funk 1". */
export const profileText = (p) => `Flavour: ${RAYS.map((r) => `${r.name.toLowerCase()} ${p[r.key]}`).join(', ')}`;

/**
 * profile    {sweet, body, zing, aroma, fizz, funk}, each 1 to 5
 * opts.size       the drawn size in px (default 160); picks the geometry and whether the empty blocks and labels show
 * opts.estimated  dashed outlines on the filled blocks (an estimated profile)
 * opts.mark       a second profile to mark on the shape: the drink's score as a thick outline on one block per ray (result cards)
 * opts.title      the accessible name; the default is profileText(profile)
 * opts.cls        an extra class on the <svg>
 */
export function raysSVG(profile, opts = {}) {
  const size = opts.size || 160;
  const g = geometry(size);
  const scale = size / g.vb;
  const filledOnly = size < MIN_BLOCK_PX * (g.vb / g.b);          // blocks would draw under 5 px: leave the empty ones out
  const fs = Math.max(13, (8 * g.vb) / size);
  const title = opts.title || (opts.mark ? `${profileText(profile)}. The marked blocks are the drink's: ${profileText(opts.mark).slice(8)}` : profileText(profile));
  const out = [];
  const lr = g.half - 18;                                          // label radius: beyond the fifth block
  RAYS.forEach((ray, k) => {
    const score = profile[ray.key];
    const marked = opts.mark ? opts.mark[ray.key] : null;
    for (let i = 0; i < BLOCKS; i += 1) {
      const on = i < score;
      if (!on && filledOnly) continue;
      const { x, y, angle } = blockAt(g, k, i);
      const cls = `rb ${on ? 'on' : 'off'}${on && opts.estimated ? ' est' : ''}`;
      out.push(`<rect class="${cls}" data-ray="${ray.key}" data-i="${i + 1}" x="${-g.b / 2}" y="${-g.b / 2}" width="${g.b}" height="${g.b}" transform="translate(${x} ${y}) rotate(${angle})"/>`);
    }
  });
  if (opts.mark) {                                                  // the marks go over every block so none is hidden
    RAYS.forEach((ray, k) => {
      const m = opts.mark[ray.key];
      const { x, y, angle } = blockAt(g, k, m - 1);
      out.push(`<rect class="rb mark" data-ray="${ray.key}" data-mark="${m}" x="${-g.b / 2}" y="${-g.b / 2}" width="${g.b}" height="${g.b}" transform="translate(${x} ${y}) rotate(${angle})"/>`);
    });
  }
  out.push(`<rect class="rb-hub" x="${g.half - g.hub / 2}" y="${g.half - g.hub / 2}" width="${g.hub}" height="${g.hub}"/>`);
  if (g.labels) {
    RAYS.forEach((ray, k) => {
      const th = (k * 60 * Math.PI) / 180;
      const x = g.half + lr * Math.sin(th) * 1.0;
      const y = g.half - lr * Math.cos(th);
      const side = Math.sin(th);
      const anchor = Math.abs(side) < 0.1 ? 'middle' : side > 0 ? 'start' : 'end';
      const dy = Math.cos(th) > 0.5 ? -fs * 0.15 : Math.cos(th) < -0.5 ? fs * 0.8 : fs * 0.35;
      out.push(`<text class="rb-label" x="${+(x + (anchor === 'start' ? 2 : anchor === 'end' ? -2 : 0)).toFixed(1)}" y="${+(y + dy).toFixed(1)}" text-anchor="${anchor}" font-size="${+fs.toFixed(1)}">${esc(ray.name.toUpperCase())}</text>`);
    });
  }
  return `<svg class="rays${opts.cls ? ` ${esc(opts.cls)}` : ''}" viewBox="0 0 ${g.vb} ${g.vb}" width="${size}" height="${size}" role="img" style="--rb-stroke:${g.stroke}px" data-size="${size}" data-scale="${+scale.toFixed(3)}"><title>${esc(title)}</title>${out.join('')}</svg>`;
}
