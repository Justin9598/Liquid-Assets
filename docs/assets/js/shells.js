// The rendered bottle shells on the inner pages (Plan 08 section 3.7): every place that used to draw a bottle shape
// (a card with no photo, a hero, a producer's row) stands the shell for the drink's category instead, with the drink's own
// label crop on it when it has one, and the illustrated fallback label when it does not.
import { getJSON, img } from './data.js';
import { labelArt, motifFor, shellOf } from './labels.js';
import { esc } from './util.js';

const pct = (v) => `${+(v * 100).toFixed(3)}%`;


let scene = null;

/** Load data/scene.json once; the shells and the plates come from it. */
export async function loadScene() {
  if (!scene) {
    try { scene = await getJSON('scene.json'); } catch { scene = { plates: {}, shells: {} }; }
  }
  return scene;
}

/** A shell for a category (`shape` is a key of the manifest's shells), with a label photo URL or the fallback label. */
export const shellHTML = (shape, opts = {}) => shellBottle(scene, shape, opts) || '';

/** The shell for a drink record from drinks.json: its own label crop when it has one, else the fallback label. */
export function drinkShell(d, ix, labelOverride) {
  const info = d.category && ix.subs.get(`${d.category}/${d.sub}`);
  const label = labelOverride !== undefined ? labelOverride : (d.label ? img(d.label) : null);
  return shellHTML(shellOf(d), { label, native: info?.sub.native || null, name: info?.sub.name || (d.category ? ix.cats.get(d.category)?.name : null) || 'Drink', motif: motifFor(d.category, d.sub) });
}

/** A bottle assembled from the rendered shell. The label photo goes on the sake's paper label with `multiply` (the shell's
 * shading shows through) and on every other bottle as a normal label stuck to the glass, with a curvature overlay and a
 * soft 1px shadow (Plan 07 section 2.3). Glasses have no label rectangle, so they carry no photo. */
export function shellBottle(manifest, shape, { label, native, name, motif } = {}) {
  const sh = manifest?.shells?.[shape];
  if (!sh || !sh.files) return null;
  let lab = '';
  const blend = sh.labelBlend === 'multiply' ? 'multiply' : 'normal';
  if (sh.labelRect) {
    const [lx, ly, lw, lh] = sh.labelRect;
    let inner;
    if (label) {
      inner = `<img src="${esc(label)}" alt="">`;
    } else {
      const aspect = (lw * sh.aspect) / lh;          // label box width / height in real pixels
      const H = 100 / aspect;
      inner = `<svg viewBox="0 0 100 ${H.toFixed(2)}" preserveAspectRatio="none" aria-hidden="true" focusable="false">${labelArt({ x: 0, y: 0, w: 100, h: +H.toFixed(2) }, { native, name, motif })}</svg>`;
    }
    lab = `<span class="lab ${blend}" style="left:${pct(lx)};top:${pct(ly)};width:${pct(lw)};height:${pct(lh)}">${inner}</span>`;
  }
  const f = sh.files;
  const sd = sh.shadow || { w: 0.8, h: 0.06, opacity: 0.3 };
  const style = `--ar:${sh.aspect};--sc:${sh.scale ?? 1};--sh-w:${pct(sd.w)};--sh-h:${pct(sd.h)};--sh-o:${sd.opacity}`;
  return `<span class="b3 b3-${shape}" style="${style}"><img class="shell" src="${esc(img(f['1x']))}" srcset="${esc(img(f['1x']))} 1x, ${esc(img(f['2x']))} 2x" alt="">${lab}</span>`;
}
