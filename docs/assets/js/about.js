// The About page (Plan 18 section 3.1): what the site is, the numbers, the credits (type, maps, icons), the OpenFreeMap privacy line
// and the date the log was last updated. The old burger menu's About text lives here now.
import { getBuild } from './data.js';
import { crumbsHTML } from './shell.js';
import { esc, fmtDate, plural, setTitle } from './util.js';

export async function mount(root, ctx) {
  setTitle('About');
  const b = getBuild();
  const date = b?.generated ? fmtDate(b.generated.slice(0, 10)) : '';
  const cats = ctx.ix.shelf.categories.length;
  const tn = !!b?.tastingNotes;                         // the owner's tasting notes are published only when the build setting is on
  const line = b
    ? `A personal log of ${plural(b.drinkCount, 'drink')} from ${plural(b.producerCount, 'maker')}${date ? `, updated ${esc(date)}` : ''}.`
    : 'A personal log of drinks.';
  root.innerHTML = `${crumbsHTML([{ label: 'About' }])}
<div class="wrap page">
  <h1 class="page-title" tabindex="-1">About</h1>
  <div class="about">
    <div>
      <section class="box" aria-labelledby="h-what">
        <h2 id="h-what">What this is</h2>
        <p class="lede">${line}</p>
        <p>Every drink has a page with its details, ${tn ? 'tasting notes and ' : ''}a short story of the maker, the brewery or distillery behind it. Sake is most of the log. Makgeolli, umeshu, beer, wine, spirits and cocktails fill the other shelves.</p>
        <p>The details come from my own ledger and the photos are my own.${tn ? ' Tasting notes follow the WSET approach to tasting sake.' : ''}</p>
        <p>Not sure what to pour? <a href="#/quiz">Take the quiz</a>: eight silly questions, then a flavour personality and a few bottles from the log to match it.</p>
      </section>
      <section class="box" id="estimates" aria-labelledby="h-est">
        <h2 id="h-est">The flavour shapes</h2>
        <p>Every drink has a flavour shape: six rays for how dry, rich, zingy, savoury, fizzy and funky it is, with five blocks on a ray for a top score. A tag that says Estimated means the shape is a rule-based guess, not a tasting. It is worked out from what the log already holds, such as the SMV, the acidity, the grade, the polishing ratio and the style, and it gets replaced with researched notes in batches.</p>
      </section>
      <section class="box" id="serving" aria-labelledby="h-serve">
        <h2 id="h-serve">Serving zones</h2>
        <p>Serving zones are a guide. The words come from the label, brewery or shop named on the card.</p>
      </section>
      <div class="facts" aria-label="The log in numbers">
        <div class="fact"><b class="num">${b ? b.drinkCount : ''}</b><span>Drinks</span></div>
        <div class="fact"><b class="num">${b ? b.producerCount : ''}</b><span>Makers</span></div>
        <div class="fact"><b class="num">${cats}</b><span>Shelves</span></div>
      </div>
    </div>
    <section class="box" aria-labelledby="h-credits">
      <h2 id="h-credits">Credits</h2>
      <ul class="credits">
        <li>Map outlines: Natural Earth, public domain.</li>
        <li>Map data: &copy; OpenStreetMap contributors, OpenFreeMap and OpenMapTiles. Maps are drawn with MapLibre (BSD-3).</li>
        <li>Type: Bricolage Grotesque, Archivo and Space Mono, under the SIL Open Font Licence (<a href="assets/fonts/OFL-bricolagegrotesque.txt">Bricolage</a>, <a href="assets/fonts/OFL-archivo.txt">Archivo</a>, <a href="assets/fonts/OFL-spacemono.txt">Space Mono</a>).</li>
        <li>Icons: Phosphor Icons (MIT).</li>
        <li>Privacy: the Makers map loads its map tiles and map fonts from OpenFreeMap, so OpenFreeMap sees your IP address when you open it. Nothing else on the site calls another server.</li>
        ${date ? `<li>Last updated: ${esc(date)}.</li>` : ''}
      </ul>
    </section>
  </div>
</div>`;
  return {};
}
