# Plan 18: The whole site in the Neo-Brutalist style

Status: **Approved by the owner (2026-11-29): "Approve, build it".** D1 to D6 are confirmed as recommended. The owner asked (2026-11-29): "replace the current site with the neo brutalist format", after seeing the concept mockup (artifact "Liquid Assets Brutal", https://claude.ai/artifact/N6QWy92w9yxkhrXnuh85uN). No push without the owner's word.

## 1. Brief

- **Today:** the site is an illustrated izakaya bar. The welcome page has a painted bar scene with bottle shells on shelves, counter picks, a wall clock and a burger menu. The inner pages are chalkboards in the Kalam handwriting font, dark only. The Makers map is in chalk (Plan 17).
- **The change:** every page takes the mockup's Neo-Brutalist look:
  - flat colour blocks, thick ink borders, hard offset shadows;
  - square corners everywhere;
  - a cool grey "rice paper" ground (not cream);
  - one UI accent, sake red;
  - the seven category colours used only to mean a category (the same hues as today's map pins);
  - type in Bricolage Grotesque (display), Archivo (body) and Space Mono (labels and numbers);
  - light **and** dark themes, following the visitor's system setting.
- **What doesn't change:**
  - all data, the build, the ledger rules and privacy;
  - every **address** (`#/`, `#/<category>`, `#/<category>/<sub>`, `#/drink/<id>`, `#/producer/<key>`, `#/makers?at=…`), so old links still work;
  - search, filters and sorting;
  - the Tab (visits), tasting notes and spec sheets;
  - the map drill-down, the two-way filter and the backup SVG map;
  - counter picks per category (New arrivals and In season);
  - the photo, label-crop and bottle-shell systems.
- **Taste rules** (the design-taste skill, as used for the mockup):
  - one layout family per section;
  - no decorative dashes, section numbers or status dots;
  - one marquee on the whole site;
  - buttons press in on tap;
  - movement switched off when a visitor asks their device to reduce motion.

## 2. The design system

**One token sheet**, `docs/assets/css/brutal.css`, **replaces** `app.css`. These are the mockup's values:

| Token | Light | Dark |
|---|---|---|
| `--paper` (ground) | `#e9ecef` | `#141619` |
| `--card` | `#fafbfc` | `#1e2125` |
| `--ink` (text, borders) | `#15171a` | `#eef0f2` |
| `--muted` | `#4b5058` | `#a9afb7` |
| `--shadow` | `#15171a` | `#000000` |
| `--accent` (sake red) | `#ff5a4e` | `#ff6e63` |
| Category colours | sake `#ff6b5b`, fermented `#f7c948`, umeshu `#ff9ec7`, liqueur `#ff9f43`, wine `#b49cff`, spirits `#64adff`, cocktails `#4fd48c` (same in both themes; text on them is always `#15171a`) | same |

- **Borders and shadows:** a 3 px border and a 6 px hard offset shadow (4 px on phones). Corner radius is 0 everywhere.
- **Fonts:** self-hosted WOFF2 subsets in `docs/assets/fonts/`, with their OFL licences (no Google Fonts link at runtime). Kalam and its files are retired.
- **Components, one style each:**
  - **Button:** accent fill, lifts 2 px on hover, presses flat on tap.
  - **Box:** card, border and shadow.
  - **Chip:** the category colour with a 2 px border.
  - **Spec card:** big number, label and a one-line meaning.
  - **Tag:** a mono label in a border.
  - **Input:** card fill, border, and a red shadow on focus.
  - **Breadcrumb**, and a **sticky header**.
- **Theme:** the dark theme follows the system setting. No toggle in v1 (D4).

## 3. Pages

### 3.1 Header and footer (every page)

- **Header** (sticky, 68 px):
  - the "LIQUID ASSETS" ink block (home);
  - links: Shelves, New arrivals, Makers, About;
  - a search box that searches drinks and makers and lists results under it;
  - on phones under 900 px, a Menu button opens a full-width panel holding the same links and search.
- **The burger menu and its layered art retire.** Its "About" text moves to a **new About page, `#/about`**: the existing about text, the credits (fonts, map data, OpenFreeMap privacy line) and the last-updated date.
- **Footer:** the huge outlined wordmark, the credits line and the last-updated date.

### 3.2 Home (`#/`)

This is the mockup, made real and fed from the data:

1. **Hero** (split):
   - the headline "Every bottle, logged." with "logged." on the accent block;
   - a subtext of 20 words or fewer;
   - one button, "Browse the shelf";
   - on the right, three tilted photo cards: the **three newest drinks with front photos**;
   - a yellow sticker with the live drink and maker counts.
2. **The maker-country marquee:** live counts, with each country chip linking to `#/makers?at=…` for that country. It pauses on hover and is static under reduced motion.
3. **Shelves bento:**
   - **one block per category**, the cell count matching however many categories exist, with live counts and a one-line subtitle;
   - **Sake as the big 2×2 block**;
   - each block links to `#/<category>`;
   - **Layout:** desktop is 5 columns with Sake spanning 2×2. Phones get 2 columns.
   - **Adding a category** keeps the grid even: the build chooses spans so there are no empty cells.
4. **New arrivals:** a swipeable row of up to 12 drink cards from `counter.newArrivals`. A link opens the full **New arrivals** list page (§3.3).
5. **In season:** the same card row from the season picks, with the season named in the heading. It uses a different layout from New arrivals: a 2×3 grid on desktop, so no two sections share a layout.
6. **On the counter:** one featured drink, the newest drink with a spec sheet and a front photo. Its spec cards are built from the drink's `spec` data:
   - **Polishing ratio:** the rice-grain drawing, an inner grain scaled to the ratio by area.
   - **SMV:** the sweet-to-dry scale (−15 to +15) with a pin.
   - **ABV, acidity, yeast and rice:** plain cards.
   - A drink with no sake specs (a wine, say) shows the specs it has (colour, grapes, ABV).

The bar scene, the clock, the counter and the welcome "views" (Plan 10) retire from the home page (D1).

### 3.3 Shelf and list pages (`#/<category>`, `#/<category>/<sub>`, `#/new`, `#/season`)

- **Title block:** the category colour band with the name and count, plus the native name for sake and umeshu.
- **Subcategory chips** (Junmai Daiginjo, Craft Sake, Lager and so on) as a wrapping row of tags. The chosen one is pressed in.
- **Toolbar:** search within the shelf, Sort (Newest, A to Z, ABV), and a Favourites toggle.
- **Grid of drink cards:** 4 columns on desktop, 2 on tablets, 1 on phones. A drink with a photo shows it. A drink without one shows its **bottle shell** (Plan 15) standing on a flat category-colour panel, so the Gemini bottles keep a home (D2).
- **Paging:** show 24, then a "Show more" button.
- **New:** `#/new` (all New arrivals) and `#/season` (this season's picks) use the same layout.

### 3.4 Drink page (`#/drink/<id>`)

- **Hero:** the photo gallery (front first, other views as thumbnails) on the left. On the right:
  - the name;
  - a maker link;
  - a category chip;
  - quick facts: ABV, size, times had;
  - a favourite star;
  - prev/next arrows.
- **Spec cards:** as on home (polish grain, SMV scale and the rest), in a 6-column card grid.
- **Tasting notes:** the WSET-style scales shown as segmented blocks: filled segments only, with no background track.
- **The Tab:** visits as a list of tags (date, size, place), newest first.
- **The maker:** a block with the maker's name, location, a short about and a link, plus "More from this maker" as a row of small cards.

### 3.5 Maker page (`#/producer/<key>`)

- **Header block:** name, native name, location, founded, website, brands.
- **The story:** paragraphs and sources.
- **The map:** §3.7 style, framed to the province, with the pin and the starred capital.
- **Their bottles:** a card grid, as on shelf pages.

### 3.6 Makers page (`#/makers`)

The same structure as today: map, legend, info line, search, country filter, sort and the list. Restyled:
- **The place sign** becomes a brutalist tag (ink block, paper text).
- **The breadcrumb** becomes chips.
- **The list:** maker rows as boxes with a category-colour edge (the maker's main category) and the drink count.

### 3.7 The map, restyled

- `build/tools/makestyle.py` gets a **brutalist style** in place of chalk:
  - land `--card`, sea `--paper` (tinted 6% toward ink);
  - coastlines and country borders 1.6 px `--ink`;
  - province borders 1 px at 45%;
  - roads and rivers quiet;
  - labels in Archivo or the closest glyph stack OpenFreeMap serves (D3), in `--ink`.
- **Two styles,** for light and dark, picked by the system setting.
- **Hatching** for countries and provinces with makers stays, with ink hatch lines at 30%. The chosen province is filled in the accent at 25% with a 3 px ink outline.
- **Pins** become flat category-colour circles with a 3 px ink border and a 3 px hard shadow, and stack pins become ink circles with the count in paper colour.
- **The SVG backup map** gets the same colours.

## 4. What retires

These are removed from `docs/` (their sources stay in `Design/`):
- the bar plates;
- the scene layout (`scene.json` plates, keeping the shells);
- the clock (Plan 16);
- the burger art and menu;
- the chalk textures;
- Kalam;
- the welcome "views" code (`welcome.js`, `scene3.js`, `clock.js`, `burger.js`, `backdrop.js`, `counter.js` as a scene);
- the chalk map style.

**Kept:** the bottle shells (`docs/img/scene/shell-*`, `bottles.json` and the shell code), now used on drink cards with no photo.

**Plans 01, 07, 10 and 16** are marked "superseded by Plan 18" where they describe the scene. Their data rules still stand.

## 5. Build, checks and order of work

1. **Tokens and shell:** `brutal.css`, the self-hosted fonts, the header, footer and About page.
2. **Home** (§3.2).
3. **Shelf and list pages** (§3.3).
4. **Drink and maker pages** (§3.4, §3.5).
5. **Makers page and map style** (§3.6, §3.7).
6. **Retire the old assets** (§4), and remove their tests. Rewrite the smoke checks for the new pages.

**Each step** is its own commit, and the site must work after each one. Between steps, old and new styles may mix on pages not yet converted, but **nothing is pushed until step 6 is done** (D5).

**Checks:**
- the full pytest;
- the smoke checks rewritten for the new pages (every route at 375, 390, 745, 1440 and 1920 wide, in light and dark);
- no horizontal page scroll at any size;
- every text and control colour passing WCAG AA in both themes;
- the reduced-motion version;
- the map smoke (real, SVG and fallback);
- 0 build errors;
- a clean privacy scan.

## 6. Acceptance

- [ ] **Screenshots** in `reports/plan18/`, in light and dark, at 1440×900 and 390×844, for:
  - home;
  - the sake shelf;
  - a sake subcategory;
  - `#/new`;
  - a drink with photo and specs;
  - a drink with no photo (bottle shell);
  - a wine drink;
  - a maker page;
  - Makers at the World, Japan and Iwate levels;
  - About.
- [ ] **Old links:** each of the five address shapes from today's site opens the right new page.
- [ ] **Content:** no em-dashes, section numbers, version labels or decorative dots in any page's text.
- [ ] **Fonts:** none fall back silently. The fonts load from the site itself.
- [ ] **Weight:** the home page's transfer size is reported, before and after. The welcome page should get lighter, since the bar plates are gone.
- [ ] **Commits:** one per step in §5, each ending with the Co-Authored-By line. **No push.**

## 7. Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | Retire the illustrated bar (scene, clock, counter art, burger menu)? | **Yes.** It's the opposite of the new style. Mixing the two would look broken. It stays in git history if wanted again. |
| D2 | Keep the Gemini bottle shells? | **Yes,** on drink cards with no photo, standing on a category-colour panel. They suit flat blocks and need no new art. |
| D3 | Map labels font | OpenFreeMap serves Noto Sans glyphs only. **Use Noto Sans in ink** for basemap labels, and Archivo for our own HTML labels. That's close enough in a grotesque style. |
| D4 | A light/dark toggle? | **Not in v1.** Follow the system setting, as the mockup does. A toggle can come later. |
| D5 | Ship in one go or page by page? | **In one go.** Build in six local commits, show the owner the whole site in the preview, then push once. A half-old, half-new live site would look broken. |
| D6 | The current Plan 17 chalk map | It's replaced by the brutalist style (§3.7). The MapLibre and OpenFreeMap setup, the levels and the backup all stay. |
