# Plan 24: Better tasting information

Status: **Approved by the owner (2026-12-24): "approve. for 2 label takes priority. start the trial first".** D1 to D5 are accepted as recommended. In §2 the label wins over the ledger, and the §4.3 trial runs before everything else. The owner asked on 2026-12-24 how the tasting notes and information could be improved and how deep research would work, then said "Yes, write Plan 24". No push without the owner's word.

This builds on Plan 20 (flavour scores) and Plan 21 (write-ups). It changes neither the quiz nor the look of the drink page beyond one new card.

## Background: what the 2026-12-24 check found

All 344 drinks have a write-up and six flavour scores. How well supported they are varies:

| Area | Count |
|---|---|
| Write-ups with weak sources (nothing published, a sibling bottle, or marked low confidence) | 165 of 344 |
| Write-ups with no flavour words | about 115 |
| Write-ups that mention serving or food | about 25 |
| Flavour scores marked `estimate` | 126 |
| Flavour scores marked `researched` with only ledger facts behind them | 18 |
| Sakes with no SMV | 221 of 295 |
| Sakes with no acidity | 246 of 295 |
| Sakes matched to a back-label photo | 100 |
| ...of those, missing SMV or acidity | 87 |
| ...of those, missing grade, polishing, rice or ABV | 41 |

These counts come from the wording of each `basis`, so treat them as close, not exact.

## 1. Correct the source labels (shipper)

In `content/flavours.json`, change `source` from `researched` to `estimate` for these 18 drinks. Their `basis` says no published description was found.

- `93-hwanggeum-gotgan`
- `against-the-grain-normat-tokubetsu-junma`
- `aiyama-galaxy-kimoto-junmai-ginjo-origar`
- `akebono-color-umeshu-brown-label`
- `ariiso-akebono-flat`
- `baton-touch-no19`
- `endo-daiginjo`
- `fest-hop-doburoku`
- `hakutsuru-junmaishu`
- `hakutsuru-tokusen-daiginjo`
- `jeju-beer-barrel-series-blueberry-stout`
- `kabosu-umeshu-sakurayama`
- `kagura-hae`
- `koshi-no-kanbai-junmai-ginjo-sai-mikino-`
- `nabeshima-junmai-daiginjo-aiyama`
- `nara-eighty-eight`
- `shichifukujin-super-dry-junmai`
- `wadaya-soda-pop-hop`

Rules:

- **Keep the six numbers and the `basis` as they are.** Don't run `estimate_flavours.py` over these entries, because it may replace the numbers.
- **Expected effect:** I05 goes from 126 to 144. These pages gain the "Estimated" tag, and the quiz applies its small penalty to them (Plan 20).
- **Three similar entries stay `researched`:** `hakushika-namachozou`, `komesou-brocken-splash-junmai-muroka-genshu` and `yamashiroya-fuga-junmai-daiginjo`. Their scores came from the owner's own tasting, which Plan 20 §1.4 allows.
- **New rule, replacing the last line of Plan 20 §1.4:** `researched` needs at least one published description of how the drink tastes, or the owner's own tasting. Specs alone make an `estimate`. A sibling's description may support `researched` only if the `basis` names the sibling.

## 2. Read the back labels (researcher)

The labels are the best source available and need no web search. Flying Sugata showed the value: its label corrected the polishing ratio and filled in ABV, SMV and acidity.

1. **Read every back-label photo** in `Photos/` for a drink with a blank spec field. That's up to 136 photos, starting with the 100 matched sakes.
2. **Transcribe what is printed:** grade, polishing, rice, yeast, SMV, acidity, ABV, the maker's own taste description, serving advice and bottling date.
3. **Propose two separate tables** in `Research/pending/YYYY-MM-DD-back-labels-N.md`:
   - **Fills:** the ledger cell is blank and the label gives a value.
   - **Conflicts:** the ledger already has a different value. **The label wins** (owner, 2026-12-24: "label takes priority"). The table shows the old and new value side by side, so the owner can see what changes when approving the batch.
4. **Read numbers twice.** Anything blurred, cut off or in glare is marked unreadable, never guessed.
5. **Check it's the right bottle.** The label must match the drink's name and maker. The label only takes priority when the match is certain and the value is clearly readable. A mismatch is reported as a photo question.
6. **Drinks logged more than once:** ABV can differ between releases. Propose it only for the row the photo belongs to, and ask if that isn't clear.

The proposals run in batches of about 35 photos. Not every label prints SMV or acidity, so many gaps will remain.

**A price sticker on a photo is never transcribed into a proposal meant for the site.**

## 3. Structured tasting notes

### 3.1 The data: `content/palate.json`

This is a new hand-edited file, following the same approve-then-enter routine as `stories.json`. One entry per drink ID:

```json
"example-id": {
  "aroma": "Melon and white peach.",
  "palate": "Soft and lightly sweet, with a clear acidity.",
  "finish": "Short and clean.",
  "serve": "Chilled, about 10°C.",
  "pair": "White fish, tofu.",
  "scope": "exact",
  "scopeNote": null,
  "from": ["brewery", "seller"],
  "status": "approved",
  "basis": [{"url": "https://...", "fields": ["aroma", "palate"], "scope": "exact", "read": "2026-12-28"}]
}
```

- **The five text fields** are each optional, in plain words, and up to 120 characters. A field with no source is left out.
- **`scope`** says what the source describes:
  - `exact`: this bottling;
  - `other-year`: another vintage or release of the same drink;
  - `sibling`: a different drink from the same maker.
- **`scopeNote`** is required unless `scope` is `exact`. It names the release or sibling.
- **When sources differ in scope,** the entry takes the weakest scope among the ones used. Exact and sibling sources aren't mixed if the exact one covers enough on its own.
- **`from`** lists the kinds of source: `label`, `brewery`, `seller`, `critic`, `drinkers`.
- **`basis`** is private and never published, as in Plans 20 and 21.

### 3.2 The page

A **"TASTING NOTES"** card sits directly under The Story and above Specs, in the same Plan 18 card style.

- **Rows:** Aroma, Palate, Finish, Serve, Goes with. Rows with no value don't appear.
- **Source line at the foot:** for example "From the brewery and a seller". For a different release or sibling it says so plainly: "Describes the 2024 release" or "Describes the maker's Kitashizuku bottling".
- **No entry, no card.** The page looks as it does today.
- **Search:** the text joins the site search index.
- **Wording:** the card must never suggest these are the owner's own opinions.

### 3.3 Checks

- **E18:** an approved entry has a bad `scope`, no `scopeNote` when one is needed, an empty `basis`, a price pattern, a URL in a published field, or a phrase from the ledger's Tasting Notes sheet (the E15 scan).
- **W37:** a field is over 120 characters or uses a banned hype word (the W36 list).
- **I07:** a count of drinks with no approved entry, and a count for each scope.
- **Tests:** only `approved` entries are published, and `basis` never reaches `docs/`. The smoke check covers a drink with all five rows, one with two rows, a sibling entry and one with no entry, at the five sizes, in light and dark.

## 4. The deep research (researcher)

### 4.1 For each drink

1. **Start with what's on hand:** the label from §2, then the existing `basis`.
2. **Search in Japanese as well as English** (Korean or French where it fits), using the name as printed on the label.
3. **Work through sources in this order:**
   1. the label;
   2. the brewery's own page;
   3. specialist shops and importers that describe the exact bottling;
   4. competition and critic notes;
   5. drinker reviews such as Sakenowa and saketime, used only where at least two agree.
4. **Record evidence for every claim:** the exact page link, which fields it supports, its scope, and the date read. A search-result snippet doesn't count. The page itself must be opened.
5. **Stop** when the five fields are filled, or when the brewery page, three shop searches and the review sites have given nothing.
6. **Leave gaps blank** and list them. Specs are never turned into invented flavours.

The same pass proposes a better write-up where the current one is weak, updated flavour scores, and any missing specs. Each drink is therefore read about once. Text is paraphrased, not copied. The researcher doesn't confirm age gates or sign in to sites.

### 4.2 The second check (main session)

- **Trial:** the designer opens the sources for all 10 drinks and checks every claim.
- **Later batches:** the designer checks every spec number, every sibling or other-year entry, and at least 8 other drinks out of each 25.
- **If any claim isn't in its source,** the whole batch goes back to be rechecked before the owner sees it.
- The proposal states what was checked, what failed and what was fixed.

### 4.3 The trial

Ten favourites or repeats, chosen to include easy and hard ones:

1. `sugata-omachi`
2. `mikotsuru-junmai-muroka-nama-genshu-origarami`
3. `akishika-moto-plus-one-junmai-muroka-nam`
4. `aiyama-galaxy-kimoto-junmai-ginjo-origar`
5. `roman-satsuki-junmai-daiginjo-ikkai-hi-i`
6. `kagura-hae`
7. `harada-natsu`
8. `tenmei-nakadori-urugo`
9. `akebono-color-umeshu-brown-label`
10. `nabeshima-junmai-daiginjo-aiyama`

The proposal shows the current and proposed text side by side. It also reports how many fields were filled, how many were exact, and the time and tokens used, so the cost of the rest can be judged from a real figure.

**The trial passes if** no claim fails the second check and the owner finds the new pages clearly better. If the research is thin or wrong, the same 10 can be rerun with the researcher on Opus before going further.

### 4.4 After the trial

| Stage | Drinks | Batches |
|---|---|---|
| Remaining favourites and repeats | 27 | 1 |
| Other drinks with weak sources | 145 | about 6 |
| Drinks whose sources are already good (optional) | 162 | about 7 |

The owner approves each batch, and can stop after any of them. New bottles arrive with a `palate.json` entry from the day §3 is live.

### 4.5 Specs from online sources (added 2026-12-25)

Labels rarely print SMV, acidity or yeast (none of the 34 in back-label batch 2), so the §4.1 research looks for them on the same pages it reads for taste. A spec found online is proposed only when one of these holds:

| What is found | What happens |
|---|---|
| The brewery's page or a shop listing for the same release | Propose it |
| Two independent shops agree on the same release | Propose it |
| No year stated, but the brewery sells it year-round with one set of specs | Propose it, marked "brewery's standard spec" |
| Only another year, or sources disagree | Leave the cell blank and list the value for the owner |

- A single shop counts only if its page clearly describes the same release (matching year, or matching polishing, rice and ABV where the drink isn't seasonal).
- The label still wins over any online value.
- Each value carries its page link and the date read, and the designer checks it against the page before the owner sees it.
- Blank is a fine answer. Values are never estimated.

## 5. The owner's own notes (optional)

The ledger's Tasting Notes sheet has 8 drinks and stays private. This plan doesn't publish it.

If the owner wants a personal touch, the ledger's `Rating` column is already there and empty, and the page can already hold a rating. A rating or one public line per drink would need its own short plan.

## 6. Order of work

The owner put the trial first (2026-12-24).

1. **Researcher:** the §4.3 trial, then the second check and the owner's review.
2. **Shipper:** §1. Commit "Plan 24: correct flavour source labels".
3. **Researcher:** §2 back labels, in batches. Approved values go into the ledger, with a backup and checks.
4. **Shipper:** §3 page, checks and tests, with the approved trial entries. Commit "Plan 24: Tasting Notes card". The owner reviews it on screen.
5. **Researcher and shipper:** the §4.4 batches, one commit each.

The page is built after the trial, so the design can change if the research can't fill it.

**Role files:** the `researched` rule (§1) and the evidence rules (§4.1) are in `.claude/agents/researcher.md` (added 2026-12-24), so new bottles follow them too.

## 7. Decisions for the owner

| # | Question | Recommendation |
|---|---|---|
| D1 | Show notes that describe a sibling or another year? | **Yes, clearly labelled.** Many small bottlings have nothing else. |
| D2 | Use drinker reviews (Sakenowa, saketime)? | **Yes, as the last resort,** and only where two or more agree. |
| D3 | Show where notes come from? | **Yes, the kind of source only.** Links stay private, as in Plan 21. |
| D4 | Which model does the research? | **Sonnet, with the designer's second check.** Move to Opus only if the trial falls short. |
| D5 | How far to go? | **Through the weak-source drinks,** then decide on the 162 good ones. |

All five were accepted as recommended by the owner on 2026-12-24.

## 8. Decision log

- **2026-12-24, trial approved** (owner: "approve the trial"). The 10 entries go into `content/palate.json`, with their write-ups and flavour scores, as written in the trial file.
- **2026-12-24, Kagura Hae:** the owner photographed the back label. It reads 50% polishing, 15% ABV and made 2025.06, so the label values replace 35% and 17% in the ledger. Its `scopeNote` becomes "Describes this summer sake across releases; this bottle was made in June 2025."
- **Second check for later batches:** the trial had claims that were not in their sources, so the designer checks every claim in the next batch too, instead of the sample in §4.2.
- **Sources behind an age question** are not used, even when the text can be read in the page source. Sakenowa blocks automated visitors and is not used.
- **2026-12-25, Kagura Hae:** SMV cleared (owner: "Clear it"), because it is on neither the label nor any listing found. Its Dry score goes from 4 to 3 (owner: "Change to 3"), because the 4 came from the old specs.
- **2026-12-25, back labels started** (owner: "start the back labels"). Batch 1 is 34 drinks. The designer checks every proposed value against its photo.
- **2026-12-25, back labels batch 2 approved** (owner: "approve the batch 2 changes and add the rule"): nine changes, four to Style and five to Rice. "Domestic rice" (seven sakes), Jinya's akiagari and Kiku-Masamune's ABV range are left as they are. The same message approved the §4.5 rule for specs found online.
- **2026-12-25, back labels batch 1 approved** (owner: "Approve"): ten changes, including Sawahime Yamahai Sengen's rice from Hitomebore to Hitogokochi. Where a label prints separate koji and kake polishing ratios, the ledger's Milling cell is left as it is and the two figures go in the write-up.
- **2026-12-25, favourites and repeats started:** 29 drinks (two more became repeats with the 24 December bottles), taste and specs together under §4.5.
- **2026-12-25, label changes live** (owner: "push"), commit eb40b60.
- **2026-12-25, back labels batch 3 started** (owner: "start next batch"): the last 38 sake labels.
- **2026-12-25, favourites and repeats approved** (owner: "Approve"): 28 cards, 20 write-ups, 4 spec fills (Endo Daiginjo ABV, SMV and acidity; Kubota Senju acidity) and score changes on 7 drinks. Noguchi Naohiko gets no card. Niida Taruzake keeps its scores but they become `estimate`, because the page behind them has an age check. The designer's check found a dry/sweet scale read backwards, so label scales are always read enlarged, counting the steps.
- **2026-12-25, back labels batch 3 approved** (owner: "Approve"), plus Hello! Omachi's ABV on the Isego Honten bottle only (owner: "Change to 13%"). To be pushed once built and tested (owner: "push when its done and start the next batch"), together with the favourites and the phone text fix.
- **2026-12-25, weak sources batch 1 approved** (owner: "Approve all"): 25 cards and write-ups, score changes on 23 drinks, spec changes on six, and Kenkonichi renamed to "Kenkonichi Heaven & Earth Tokubetsu Junmai Sasanishiki" with its ID unchanged. It is entered after the batch 3 push and goes live with Plan 25, on the owner's word.
- **2026-12-25, favourites, the phone text fix and back labels batch 3 live** (owner: "push when its done and start the next batch"), commit 3626072, version 13d686fee9.
- **2026-12-25, weak sources batch 2 approved** (owner: "Approve all"): 25 drinks. To be built and pushed after batch 1 (owner: "push batch 2 when its done too").
- **2026-12-25, weak sources batch 3 approved** (owner: "Approve all"; the two Obuse drinks "Keep separate"): 25 drinks, 20 with cards. To be built and pushed after batch 2 (owner: "push batch 3 when its done too").
- **2026-12-25, weak sources batch 1, the phone last-row fix and the serving temperature bar (Plan 25) pushed** (owner: "push when its done and start batch 3"), version 50189fbf86.
- **2026-12-25, weak sources batches 2 and 3 pushed together** (owner: "push batch 2 when its done too", "push batch 3 when its done too"), version 9d43b136f6.
- **2026-12-25, weak sources batch 4 approved** (owner: "Approve all"): the last 28 drinks, 25 with cards. Pushed 2026-12-26 (owner: "Yes, push it") with the new makers Yonezawa Shuzo and Kikubijin Shuzo (owner: "Approve both"), version 824bcb782b.
- **2026-12-26, batch 5 started** (owner: "start the next batch when its done"): the first 28 sakes without a card whose write-up or scores cite hellosake or Sakenowa.
- **2026-12-26, batch 5 approved** (owner: "Approve all (Recommended)") and pushed with the town-label fix (owner: "push batch 5 when its done and start the next batch"), version dd3bbe0512.
- **2026-12-26, batch 6 approved and pushed** (owner: "Approve and push (Recommended)"): 28 drinks, version c5cbcae1d3.
- **2026-12-26, Kagura Leap Super Frozen Ruri added and pushed** (owner: "Approve and push (Recommended)"), version adf95b3354.
- **2026-12-26, batch 7 approved** (owner: "Approve and push (Recommended)"): 26 drinks, 24 with cards. Corrections chosen by the owner: Nama on Obuse Numero Six, the Ookura rename, and Yumenoka rice on Shizenango BIO. Sugata Kitashizuku keeps its SMV.
- **2026-12-26, batch 7 pushed**, version 35c13611df. Sawanohana's write-up names the brewery Tomono Shuzo.
- **2026-12-26, batch 8 approved** (owner: "Approve and push (Recommended)"): the last 25 drinks, all with cards. Wataribune Terroir Ohta-Valley's spelling corrected (owner: "Yes, fix both") and Yamamoto Midnight Blue set to 15% (owner: "Change to 15%"). This finishes the weak-sources list.
