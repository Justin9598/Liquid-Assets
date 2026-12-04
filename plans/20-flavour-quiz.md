# Plan 20: Pour Decisions, a flavour quiz

Status: **Approved by the owner (2026-12-04)**: "approve all. any drink can be recommended with or without photo." So D3 changes: any drink may be recommended, and a drink with no photo shows its bottle shell (Plan 15) on the result card. No push without the owner's word.

**The owner's brief** (2026-12-04): "i want to build a reccomendation quiz in the site how would you do it. it has to be fun whacky not on the nose but the reccomendation will be based on flavour profiles not type of alcohol."

This builds on Plan 18's look (square corners, ink borders, hard shadows, the sake-red accent). Everything runs in the visitor's browser. There's no server, no tracking and nothing stored.

## 1. Flavour profiles (the data)

### 1.1 Six scales

Every drink gets a score from 1 to 5 on six scales. The same scales work for sake, makgeolli, wine, beer and spirits, so the quiz never needs to know the type.

| Key | Scale | 1 … 5 |
|---|---|---|
| `sweet` | Sweetness | Sweet … Bone dry |
| `body` | Body | Light … Rich |
| `zing` | Zing | Soft … Bright and sharp |
| `aroma` | Aroma | Fruity and floral … Savoury and earthy |
| `fizz` | Bubbles | Still … Fizzy |
| `funk` | Funk | Clean … Wild |

### 1.2 The file: `content/flavours.json` (hand-edited, private input)

- **One entry per drink ID:** the six scores, a `source` and a `basis`.
  - `source` is `estimate`, `researched` or `owner`.
  - `basis` is a short internal note on where the scores came from. It isn't published.
- **The build** publishes only the six numbers for each drink, plus a `profileEstimated` flag when `source` is `estimate`.
- **Who may change what:**
  - An `owner` entry always wins.
  - A `researched` entry replaces an `estimate`.
  - The estimate tool never overwrites `researched` or `owner` entries.

### 1.3 Estimates first (`build/tools/estimate_flavours.py`)

Only 8 drinks have tasting notes today, so the quiz launches on **rule-based estimates** made from data the ledger already holds. They're refined over time (§1.4).

| Scale | Rules, in order (later rules adjust earlier ones; clamp to 1–5) |
|---|---|
| `sweet` | From SMV where present: ≤ −6 → 1, −5…−2 → 2, −1…+2 → 3, +3…+6 → 4, ≥ +7 → 5. With no SMV, start at 3, or 1 for umeshu, liqueur and Flavoured, and 2 for makgeolli and Doburoku. Kijoshu or Dessert −2. |
| `body` | Start at 3. Genshu +1. Nigori, Doburoku, Kijoshu or Cask-aged +1. ABV ≥ 18% +1, ≤ 12% −1. Sparkling −1. |
| `zing` | From acidity where present: ≤ 1.2 → 2, 1.3–1.6 → 3, ≥ 1.7 → 4. With no acidity, start at 3. Kimoto, Yamahai or Mizumoto +1. Wine +1. |
| `aroma` | Start at 3. Daiginjo or Ginjo grades −1 (fruitier). Kimoto, Yamahai, Taruzake, Cask-aged or Yukimuro aged +1 (more savoury). Flavoured or umeshu −2. |
| `fizz` | Sparkling 5. Beer or Hopped 4. Nama, Origarami or Arabashiri 2. Otherwise 1. |
| `funk` | Start at 2. Muroka, Kimoto, Yamahai or Mizumoto +1. Doburoku or Nigori +1. Natural wine +1. |

- **Where the shipper may tune:** the shipper may tune the rule values if the spread looks wrong, for example if every sake lands at 3/3/3. The values used and a histogram per scale go in its report.
- **Owner check:** the report also lists 10 well-known drinks with their estimates for the owner to sanity-check.

### 1.4 Refining (researcher, in batches)

> **Changed by the owner (2026-12-04): "approve and follow what u can find online. keep my notes private for now".**
> - **Sources:** published descriptions of the same product now outrank the owner's Tasting Notes. Owner notes are used only where nothing is published, and then marked low confidence.
> - **Privacy:** Tasting Notes are hidden from the site (no Tasting notes section, nothing in docs/data) until the owner says otherwise. The code is kept behind a setting so it can be switched back on.

- **What a refinement is:** the researcher drafts `researched` profiles from the brewery's or seller's tasting notes, the label and the owner's own Tasting Notes, citing a source for each drink.
- **Approval:** each batch goes to `Research/pending/YYYY-MM-DD-flavours-N.md` for the owner to approve, like new bottles.
- **Order of batches:**
  1. the 8 drinks with tasting notes;
  2. favourites (★);
  3. drinks the quiz recommends most often (logged by the smoke check, §4);
  4. the rest.
- **About 25 drinks per batch.**
- **The owner can override any drink** by saying so in chat. That entry becomes `source: owner`.
- **New bottles from now on:** each new-bottle proposal includes a flavour profile, so new drinks arrive `researched`.

## 2. The quiz (`#/quiz`)

### 2.1 How it plays

- **One question per screen:** a big Bricolage question and 4 chunky answer cards, each with a small Phosphor icon, as the site uses. There's a progress bar of 8 squares.
- **Moving through it:** tapping an answer moves on after a short "stamp" animation. Back is allowed.
- **Accessibility:** answers are buttons, it works by keyboard, and it respects `prefers-reduced-motion`.
- **Length:** 8 questions, drawn from a pool of 12 so a retake feels a little different. Every scale must still be covered at least twice; the draw enforces that.

### 2.2 Writing the questions (the "not on the nose" rule)

- **No drink words in questions or answers.** Questions never mention drinks, alcohol, flavour words or tasting terms.
- **A lint check (E14)** fails the build if quiz text contains any word from a banned list: sake, wine, beer, whisky, alcohol, drink, sweet, dry, sour, acid, fizzy, bubbly, fruity, flavour, taste and so on.
- **Each answer carries hidden nudges** of −2 to +2 on one to three scales.

Starting pool (the shipper writes the final wording; the owner reviews it in the screenshots):

| Question | Answers (hidden nudges, short form) |
|---|---|
| Pick a breakfast | Buttery croissant (sweet −1, body +1) · Natto on rice (aroma +2, funk +2) · Half a grapefruit (zing +2, body −1) · Black coffee, nothing else (sweet +2) |
| Pick a sound | Ice cracking in a glass (zing +1, body −1) · A fire crackling (aroma +1, body +1) · A can opening (fizz +2) · Rain on a tin roof (funk −1, body −1) |
| Pick a sock | Plain white (funk −2) · Glitter (fizz +1, sweet −1) · Mismatched wool (funk +1, body +1) · No socks, ever (zing +1, funk +1) |
| A door in a forest opens onto… | A misty onsen (body −1, funk −1) · A neon night market (fizz +1, aroma −1) · A quiet old library (aroma +1, body +1) · A warehouse rave (funk +2, zing +1) |
| Your karaoke move | The slow ballad (body +1, sweet −1) · The J-pop banger (fizz +1, aroma −1) · The one nobody knows (funk +2) · You hold the tambourine (zing +1) |
| Pick a weather | First spring morning (aroma −1, body −1) · Thunderstorm (body +1, zing +1) · Humid night (sweet −1, aroma −1) · Crisp, cold and blue (sweet +1, zing +1) |
| A snack at 2am | Pickles from the jar (zing +2, aroma +1) · Leftover cake (sweet −2) · Cheese, any cheese (aroma +2, body +1) · Ice, crunched (body −2) |
| Pick a fabric | Silk (body −1, funk −1) · Velvet (body +2) · Linen (sweet +1, zing +1) · Leather (aroma +2, funk +1) |
| Your holiday | Beach and nothing else (fizz +1, body −1) · Mountain hut (aroma +1, body +1) · City with no plan (zing +1, funk +1) · A spa, then a nap (body −1, zing −1) |
| Pick a colour of light | Candle (body +1) · Neon pink (fizz +1, sweet −1) · Morning sun (aroma −1) · Fluorescent office (funk −1, sweet +1) |
| A pet for a day | Goldfish (body −1) · Grumpy old cat (aroma +1, sweet +1) · Over-excited puppy (fizz +2) · A goat (funk +2) |
| Your phone's ringtone | Silent (sweet +1, funk −1) · Default, never changed (funk −2) · A song you'll regret (fizz +1, funk +1) · Something nobody recognises (funk +2, aroma +1) |

Remember that `sweet` runs from sweet (1) to dry (5), so "sweet −1" leans sweeter.

### 2.3 Scoring

- **Start** each scale at 3, add the nudges from the 8 answers, and clamp to 1–5. That gives the visitor's **taste point**.
- **Match** by weighted distance between the taste point and each drink's profile.
  - Weight each scale by how strongly the answers pushed it, so scales the visitor barely touched matter less.
  - Drinks with `profileEstimated` get a small penalty (+0.15 to the distance), so researched profiles are preferred when the fit is close.
- **Any drink** can be recommended (D3). A drink with no photo shows its bottle shell (Plan 15) on the result card, as the shelves already do.

## 3. The result

- **A flavour personality.** About 10 archetypes are set in `content/quiz.json`, each with a centre point on the six scales, a silly name and a two-line description. The nearest archetype names the result. Starting names (the shipper may add to them; the owner reviews them):
  - The Midnight Pickle (zingy, savoury, a bit wild)
  - Velvet Thunder (rich, dry, earthy)
  - Champagne Problems (fizzy, light, bright)
  - The Quiet Librarian (clean, gentle, savoury)
  - Sugar Goblin (sweet, soft, fruity)
  - Main Character Energy (fruity, bright, medium body)
  - The Farmhouse Ghost (wild, earthy, still)
  - Cloud Nine (light, soft, clean)
  - The Lava Lamp (sweet, rich, glowing)
  - Chaos Gremlin (wild, fizzy, sharp)
- **Your flavour shape:** six thick bars (or a hexagon), labelled with the scale names in plain words. This is the only place flavour words appear.
- **Your top 3 matches:** Plan 18 drink cards, each with a one-line "why" made from the two scales where it matches best (for example "Bright and sharp, with a savoury edge").
- **The wildcard, "one to stretch you":** the best match among drinks that differ from the visitor by 2 or more on exactly one scale. It's marked as a wildcard.
- **Category-blind on purpose:** the three picks may be any mix of types. If all three are the same category, that's fine; the quiz doesn't force variety.
- **Buttons:** Retake, Share and See all drinks like this. The last opens a list of the 12 nearest drinks.
- **Share:** a link `#/quiz/r/<code>`, where the code holds the answers (not the visitor's identity). Opening it shows the same result. The Web Share API is used where available, otherwise the link is copied. Nothing is stored.

### 3.1 The flavour flower (owner's request, 2026-12-04)

> **Replaced (2026-12-04): block rays, not petals.** The owner said "dun use flower petals, suggest a few design for me to consider", then chose option C: "C, block rays". Wherever this section says petal or flower, read **ray** and **block-ray shape**. Placement, theme fit, sizes, accessibility and tests below still apply.
>
> **The block-ray shape:**
> - **Rays:** six rays from a small `--ink` square hub, 60° apart, clockwise from the top: Dry, Rich, Zing, Savoury, Fizz, Funk.
> - **Blocks:** each ray holds **5 square blocks**, evenly spaced outward. Blocks 1 to *score* are filled `--accent` with a 2 px `--ink` outline. The rest are empty outlines in `--ink` at 40% opacity, so a score can be counted at a glance.
> - **Rotation:** blocks are rotated with their ray. They are not chunky enough for a hard shadow, so they have none. The card around them keeps its 6 px shadow.
> - **Labels:** Space Mono caps beyond the fifth block.
> - **Estimated profiles:** filled blocks use a dashed `--ink` outline, and an "ESTIMATED" chip sits in the card corner.
> - **Comparing (quiz result cards):** the visitor's blocks are filled. The drink's score is marked by a thick `--ink` outline on the block at its score on each ray, so both can be read on one shape.
> - **Small size (64 px):** blocks stay at least 5 px. Below that, drop the empty blocks and show filled ones only.
> - **Test:** the number of filled blocks on each ray equals the score.

The owner asked: "present it as a flower format where it extends out from the center. can this be done and applied to all drinks ?" So the flavour shape is a **flower**, used on the quiz result **and on every drink page**. This replaces D5's "not yet".

- **Drawing:** six petals growing out from a centre dot, one per scale, 60° apart, in a fixed order clockwise from the top: Dry, Rich, Zing, Savoury, Fizz, Funk.
  - Each petal is named by the **high end** of its scale, so a longer petal always means "more of it" (score 5 is a full-length petal, score 1 a stub).
  - Petals are one SVG petal path, scaled by length. The fill is `--accent`, with a 3 px `--ink` outline.
  - Faint guide rings at scores 1–5 sit behind the petals. Each petal's name is set in Space Mono at its tip.
  - No colours per petal: the category colours stay for categories only.
- **Where it shows:**
  - **Quiz result:** the visitor's flower, large. Each recommended drink's card shows a small flower. "See all drinks like this" lists them with small flowers.
  - **Drink pages:** a "Flavour" block in the Specs area shows the drink's flower, with the six scores as text for screen readers and on hover or tap. It sits beside the polishing-ratio grain, matching its card style.
  - **Comparing:** on a result card, the drink's flower is drawn over the visitor's, with the drink's petals as a dashed outline, so the overlap is visible.
- **Estimated profiles:** a drink whose profile is still `estimate` shows the flower with a small "Estimated" tag and dashed petal outlines. Researched and owner profiles have solid outlines. The tag links to a line on the About page explaining how estimates are made.
- **Fit to the page theme (owner, 2026-12-04: "have it fit the page theme"):** the flower is drawn in Plan 18's brutalist language, using only theme tokens, so light and dark follow automatically.
  - **Petals:** `--accent` fill with a 3 px `--ink` outline, plus a **hard offset shadow**: the same petals in `--ink`, shifted 4 px right and down, like the site's cards.
  - **Centre:** a small `--ink` **square**, not a dot, to match the square corners.
  - **Guide rings:** dashed `--ink` at low opacity, like the rice grain's dashed outline.
  - **Labels:** Space Mono 400 caps at the petal tips, as on the Specs labels.
  - **Frame:** the Flavour block is a standard Plan 18 card (`--card` ground, 3 px border, 6 px shadow), titled "FLAVOUR" like "POLISHING RATIO".
  - **Estimated:** dashed petal outlines with no petal shadow, and an "ESTIMATED" tag in the Plan 18 chip style.
  - **No other colours:** no gradients, no soft shadows and no colour per petal.
- **Sizes:** 280 px on the result, 160 px on drink pages, 64 px on cards. Check at all three sizes, in light and dark.
- **Accessibility:** the SVG has a title such as "Flavour: dry 4, rich 3, zing 4, savoury 2, fizz 2, funk 1", plus a visible text list under the flower on drink pages.
- **Tests:** a unit test checks that petal length is proportional to the score. The smoke check confirms a flower on every drink page, and the Estimated tag exactly where `profileEstimated` is set.

## 4. Where it lives and checks

- **Entry points:**
  - A sticker on the home page hero ("Not sure what to pour? Take the quiz").
  - A line on drink pages under The Tab: "Not your thing? Take the quiz".
  - A line on the About page.
  - **The header doesn't change** (it's full).
- **Data:**
  - `docs/data/quiz.json`: questions, archetypes and the banned-word list for tests.
  - The six numbers per drink are added to `drinks.json`, so no extra file is needed.
- **Checks:**
  - **E13:** a profile score outside 1–5, or a missing scale.
  - **E14:** a banned word in quiz text.
  - **W35:** a drink with no profile, so it's left out of the quiz.
  - **I05:** a count of profiles that are still `estimate`.
- **Tests:**
  - Every archetype is reachable by some set of answers.
  - Every possible run gives 3 matches and a wildcard.
  - A fixed set of answers gives a fixed result.
  - The share code round-trips.
- **Smoke:**
  - `#/quiz` through to the result at the five sizes, in light and dark.
  - A run of 500 random answer sets that logs how often each drink is recommended. Any drink recommended in more than 15% of runs is flagged, as a sign the scales are lopsided.
- **Screenshots:** in `reports/plan20/`: a question, the result and a shared result, at 1440 and 390, in light and dark.

## 5. Order of work

1. **Estimates:** the estimate tool, `content/flavours.json` and E13/W35/I05. Report the histograms and the 10 sample drinks.
2. **Quiz and result:** the pages, scoring, share and E14, with the question pool and archetypes as above.
3. **Entry points**, the smoke checks and the screenshots.
4. **First researched batch:** the 8 drinks with tasting notes, through the researcher, for the owner's approval. This is separate from the build steps.

Each build step is its own commit, "Plan 20 step N: …". **No push** without the owner's word.

## 6. Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | The six scales | **Keep all six.** Bubbles and Funk are what make the cross-type picks interesting (sparkling sake beside a hazy beer). |
| D2 | How to score 300+ drinks | **Estimates from existing data first, refined in researched batches.** The quiz can launch now, and its picks improve as batches are approved. |
| D3 | Which drinks it may recommend | **Decided by the owner: any drink, with or without a photo.** No rating or favourite filter. A drink with no photo shows its bottle shell. |
| D4 | Name | **"Pour Decisions".** |
| D5 | Show profiles on drink pages too? | **Decided by the owner: yes, as the block-ray shape on every drink page** (§3.1, option C chosen 2026-12-04). Estimated profiles carry an "Estimated" tag and dashed block outlines. |
