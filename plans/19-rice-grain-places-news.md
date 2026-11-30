# Plan 19: A rice-shaped grain, a Shops tab and a News tab

Status: **Approved by the owner (2026-11-30)** with changes: "Approve changes for 1 and 3. For 2 Move News to be the first Tab, rename places as shops, subtitlted \"Shops, bars and events\" but witty like the summary." So §2's tab is called **Shops** (routes `#/shops` and `#/shop/<key>`), **News comes first** in the header, and the subtitle is witty (§2.1). D2 to D5 are confirmed as recommended. No push without the owner's word.

**As built (steps 1 to 5, 2026-11-30):**
- **A third place status, `listed`:** the owner approved it with "Yes, show them". A listed place shows its kind, city, links and map buttons, but no blurb. 24 places are approved, 8 listed and 3 draft.
- **Map buttons:** the owner asked for them with "if theres a google link include it". A fixed venue gets a Google Maps button: the owner's own link where one exists, otherwise a search for its name plus address or city. A Naver link is a second button. Drafts get the button too.
- **Header:** "New arrivals" moves into the Menu panel only between 901 and 1023 px.
- **File shapes:** `places.json` is `{places: [...]}`, and a place's `maps` field is published as `mapLinks`. `news.json` holds `singapore`, `asia` and `horizon`, and items carry `tags` (Ticketed, Trade only).
- **New check, I04:** counts the places still in draft.
- **Steps 6 to 8:** the owner said "for the news page rename it to Events". The tab, title and route `#/events` are renamed, and `#/news` redirects to it. More map links and write-ups were added, then the write-ups were tidied ("Tidy, then push"). Now 32 places are approved, 3 listed and none draft.

**The owner's brief** (2026-11-30): "for the polishing ratio, have the oval be more shaped as a rice. Add a new tab beside makers to show the list of retail and events that i have bought from. Do a write up of these shops and include the links to their shop and socials. Plan for a new tab called News to show upcoming News and Events in singapore and the Asia Region on sake and alcohol. have 2 sectiosn to focus on Singapore then Asia"

This builds on Plan 18. All new parts use its tokens and components: square corners, ink borders, hard shadows, the sake-red accent and the category colours only for categories.

## 1. The polishing-ratio grain

**Today:** two concentric ellipses (Plan 18 §3.2 and §3.4).

**New: a rice grain silhouette.** It's one SVG path in a 120×120 viewBox, used twice.

| Part | Shape |
|---|---|
| **Outline** | A short Japonica grain, about 1.7 times as long as it is wide, standing upright. One end is rounder and fuller. The other narrows slightly and is a touch flatter, with a small **notch** on one side near that end, where the germ sits. The sides bow gently and aren't quite symmetric, so it reads as a grain, not an egg. |
| **Full grain** | Drawn dashed, 3 px `--ink`, unfilled: what the grain was before milling |
| **Polished core** | The **same path**, scaled about the grain's centre by the square root of the polishing ratio. Area is what's milled away, so 50% scales by 0.707 and 70% by 0.837. Filled `--accent`, with a 3 px `--ink` outline. The notch stays visible on the core at ratios of 70% and up; below that it may be smoothed. |
| **Label** | No text inside the drawing. The ratio stays as the big number beside it (as now). |

**Checks:**
- **Shape:** the shipper draws the path once by hand (it isn't traced from an image) and checks it at 60, 118 and 200 px wide, in both themes.
- **Values:** a test confirms that the core scale equals √(ratio) for 35%, 50%, 60% and 70%.
- **Where it appears:** the drawing is shared by the home "On the counter" card and the drink pages.

## 2. The Shops tab (shops, bars and events)

### 2.1 Navigation

The header becomes: **News · Shelves · New arrivals · Makers · Shops · About** (News first, by the owner's wish). The nav must stay on one line at 1024 px and up. If it doesn't fit between 900 and about 1180 px, the "New arrivals" link moves into the Menu panel there (it's on the home page anyway). Below 900 px, everything is in the Menu panel, as now.

The tab is called **Shops**, with the subtitle **"Shops, bars and events where the portfolio gets topped up."** That echoes the home line, "The only portfolio that grows by the glass".

### 2.2 Data: `content/places.json` (new, hand-edited)

- **Source:** it's filled from the researcher's approved proposal, `Research/pending/2026-11-30-places.md`, once the owner approves it.
- **One entry per place:**
  - `key`, `name`, `native`;
  - `kind`: `shop`, `bar`, `event`, `brewery`, `online` or `travel retail`;
  - `city`, `country`;
  - `blurb` (2 to 3 sentences);
  - `website`;
  - `socials`: a list of `{network, url}`;
  - `address`, for fixed venues only;
  - `aliases`: the exact ledger `Bought From` strings that map to this place;
  - `status`: `draft` or `approved`.
- **The build** joins each Core row's `Bought From` to a place through `aliases`. It works out:
  - each place's **drink count** and **visit range** (first and last dated visit);
  - its list of drinks;
  - each drink visit's place link.
- **Not places:** `Unknown`, `Gift` and blanks are never shown as places. A drink with those has no place link.
- **Drafts:** a place with `status: draft` shows only facts from the ledger (name, drinks, visit range), with no blurb or links, the same rule as draft producers (Plan 09).
- **Privacy:** no prices and no Notes, as everywhere.
- **Checks:**
  - **W32:** a `Bought From` value has no place.
  - **W33:** a place has no drinks.
  - **E11:** a place's link isn't `https`.

### 2.3 The Shops page (`#/shops`)

- **Title block:** "Shops", the count of places, and the subtitle.
- **Filter chips by kind:** All, Shops, Bars, Events, Breweries, Online, Travel retail. Each shows its count, and an empty kind is hidden. A second row of chips filters by **country**.
- **Sort:** Most drinks (the default), A to Z, or Most recent visit.
- **A grid of place cards** (3 columns on desktop, 1 on phones). Each card shows:
  - the name, with the native name under it;
  - a kind chip (one neutral style per kind, using ink, paper and accent, not category colours);
  - the city and country;
  - the drink count as a big number;
  - the visit range, for example "Oct 2025 to Nov 2026";
  - the first sentence of the blurb;
  - icon links for the website and socials (Phosphor icons, already in `assets/icons`; add the social glyphs needed).

### 2.4 A shop page (`#/shop/<key>`)

- **Header block:** name, native name, kind, city and country, the full blurb, and the address with an "Open in Google Maps" link-out. There's no embedded map.
- **Links:** a row of buttons, Website and each social, opening in a new tab with `rel="noopener"`.
- **What I had here:** the drinks grid (Plan 18 §3.3 cards), newest visit first, with the visit date on each card.

**Linking in:** on drink pages, each entry in **The Tab** links its place name to `#/shop/<key>`. The home page gets no new section (D3).

## 3. The News tab

### 3.1 How it stays fresh (a static site)

GitHub Pages can't run a server, and the site makes no runtime calls for content. So the news is **curated at build time**:

| Step | Who |
|---|---|
| **1. Research.** When the owner says "refresh the news" (D4 suggests monthly), the researcher gathers upcoming events and recent news for Singapore and for Asia into `Research/pending/YYYY-MM-DD-news.md`, citing a source for every item. | Researcher |
| **2. Approval.** The owner approves it, with any items removed. | Owner |
| **3. Data.** The approved items go into `content/news.json`, each with `id`, `region` (`singapore` or `asia`), `type` (event, festival, tasting, trade fair, release or news), `title`, `start`, `end`, `published` (for news), `city`, `country`, `summary`, `url` and `source`. It also holds a top-level `checked` date. | Shipper |
| **4. Push.** Build and push. | Shipper, on the owner's word |

**Staying current without a rebuild:** past events (`end` before today) and news older than 60 days are hidden **in the visitor's browser**, using the visitor's own date, so the page never shows stale events. If everything in a section has passed, the section says so and gives the "checked" date.

### 3.2 The News page (`#/news`)

- **Title block:** "News", with the line "Sake and drinks news and events. Last checked <date>."
- **Section 1, Singapore,** then **Section 2, Asia.** Each section has two parts:
  - **Upcoming:** event cards in date order. Each card has a **date block** (the day in big Bricolage numerals over the month in mono, and a range for multi-day events), the title, a type chip, the city and country, a 1 to 2 line summary, and a "Details" link out. "Ticketed" or "Trade only" show as a tag when they apply.
  - **News:** a compact list (title, date, one line, link) under the events, newest first, at most 6 per section with "Show more".
- **The two sections must look different** (Plan 18's layout rule):
  - **Singapore** is a 2-column card grid on a `--card` ground.
  - **Asia** is a single-column timeline grouped by month, on an ink band with paper text. On it, the date blocks are accent squares.
- **On the horizon:** a small box at the end of each section for recurring events whose next date isn't announced yet. Each entry is just a name, the usual month and a link.
- **Disclaimer line:** "Dates come from the organisers and can change. Check the event's own page before you go."

### 3.3 Checks

- **E12:** a news item lacks `url`, `source` or dates.
- **W34:** `checked` is more than 45 days old. This is a reminder to ask for a refresh.
- **Tests:** a smoke check covering the client-side hiding of past items (with a fixed date) and the empty-section message.

## 4. Order of work and acceptance

1. **The rice grain** (§1).
2. **The Shops data, page and links** (§2). This needs the owner's approval of the places proposal first. Until then, the build uses the ledger names, with every place in `draft`.
3. **The News data and page** (§3). This needs the owner's approval of the news proposal first.

**Each step** is its own commit, "Plan 19 step N: …".

**Checks:** `smoke_brutal.py` extended to `#/shops`, a shop page and `#/news`, at the five sizes, in light and dark. Also the full pytest, 0 build errors and a clean privacy scan.

**Screenshots:** in `reports/plan19/`, covering the grain at 50% and 70%, Shops, two shop pages (one shop and one event), and News, in light and dark at 1440 and 390.

**No push** without the owner's word.

## 5. Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | Tab name | **Decided by the owner: "Shops"**, with a witty subtitle (§2.1). The data file stays `content/places.json` and the field names stay as written. |
| D2 | Show addresses and a map? | **Address plus an "Open in Google Maps" link.** No embedded map, which keeps the page light and avoids loading another map. |
| D3 | A Places section on the home page? | **No,** the home page is full. Places is reached from the header and from The Tab on drink pages. |
| D4 | How often to refresh News? | **Monthly, on the owner's word** ("refresh the news"). Each refresh is an approval and a push. A scheduled reminder can be set up later if wanted. |
| D5 | Sale prices or deals in the write-ups? | **No.** The no-prices rule (Plan 11) applies to places and news too. |
