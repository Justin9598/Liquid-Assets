# Plan 21: A write-up for every drink

Status: **Approved by the owner (2026-12-04): "Approve, build it".** D1 to D5 are confirmed as recommended. No push without the owner's word.

**The owner's question** (2026-12-04): "what's the effort required to have a writeup for each bottle ? isit possible to do so ? start batch 3 when ready". The owner then asked for this plan: "Write Plan 21".

This finishes what Plan 03 §8.1 designed as **The Story**: a short public description on each drink page. It was never filled in. The ledger's `Notes` mixes descriptions with private details (invoices, prices, visits and corrections), so it can never be published as it is. The `Public Notes` column Plan 03 proposed was never added.

## 1. Where the write-ups live

- **A new hand-edited file, `content/stories.json`,** instead of new ledger columns. The ledger stays as it is, and the file follows the same approve-then-enter routine as `places.json` and `flavours.json`. **This replaces Plan 03 §8.1's `Public Notes` column.** Plan 03's `Visit Note` idea is not part of this plan.
- **One entry per drink ID:**
  - `text`: the write-up;
  - `status`: `approved` or `draft`;
  - `basis`: where it came from (URLs, "ledger specs", or "owner notes (private)"). This is internal and never published.
- **The build** publishes `story` (already in the drink JSON shape, now always `null`) only from `approved` entries. A drink without one has no Story section, as today.

## 2. Writing rules (the researcher)

- **Length:** 2 to 3 sentences, about 200 to 450 characters.
- **What it covers:**
  - what the drink is (style, rice or grape, method, anything unusual);
  - one or two things the maker or sellers say about how it tastes or what it's for;
  - one fact about the maker or place, only if it adds something (the maker's own page already has their story).
- **Sources:** published descriptions from the brewery, importers and sellers, the label, and ledger facts (grade, polishing, rice, ABV, styles). The description part of the owner's private `Notes` may guide the researcher but is **never copied**. The owner's Tasting Notes are **not used** (owner, 2026-12-04: "keep my notes private for now").
- **Never in a write-up:** prices, deals, invoices, shops or visit details (those belong in The Tab), anything from the owner's tasting notes, first-person lines ("I loved…"), or URLs.
- **Tone:** plain, specific and lightly warm, matching the site. No hype words. A lint list (§4) bans "exquisite", "elevate", "unparalleled", "a symphony of", "a journey", "perfect harmony", "delight" and similar.
- **Own words:** paraphrase sources; no copied marketing copy. At most a short quoted phrase (under 15 words), with the source in `basis`.
- **Nothing found:** with no published description and only ledger facts, write one factual sentence from the ledger (for example "A nama genshu junmai from Miyagi, milled to 55% from Kura no Hana rice."), marked low confidence. Skip the drink only if even that adds nothing.

## 3. Batches (combined with the flavour scores)

- **One pass per drink:** from flavour batch 3 on, each batch proposal holds both the six flavour scores and the write-up for the same 25 drinks. The sources are the same, so the researcher reads once.
  - **File:** `Research/pending/YYYY-MM-DD-batch-N.md`.
  - **Sections:** a summary, a table of scores, then one block per drink with the write-up, its basis and confidence.
- **Approval:** the owner approves a batch as usual. The shipper enters the scores into `flavours.json` and the write-ups into `stories.json`, in one commit per batch.
- **Order:**
  1. **Batch 3** onward continues the flavour order (most recommended by the quiz, then most often had), with write-ups.
  2. **Backfill:** one write-ups-only batch for the 47 drinks in flavour batches 1 and 2. It runs after batch 3, or alongside it if the owner prefers.
  3. **Batches** continue until all 329 drinks have both. That's about 13 batches in total.
- **New bottles from now on:** each new-bottle proposal includes a write-up and flavour scores, so new drinks arrive complete.

## 4. The page and checks

- **On the drink page:** a **"THE STORY"** card directly under the drink's title block and above Specs. It has a Space Mono caps label, Archivo body text at about 65 characters per line, and the Plan 18 card style (3 px border, 6 px shadow). Plan 03's brass drop cap is dropped, since Plan 18 retired brass.
- **Search:** write-up text joins the site search index, so a search for "cedar" or "yuzu" finds drinks.
- **Checks:**
  - **E15:** an approved write-up contains a price pattern (`$`, `S$`, `¥`, `円` next to digits), a URL, or a phrase from the ledger's Tasting Notes sheet. This reuses the tasting-notes scan from the privacy check.
  - **W36:** a banned hype word, or a write-up shorter than 80 or longer than 500 characters.
  - **I06:** a count of drinks with no approved write-up.
- **Tests:** a unit test checks that only `approved` entries are published and that `basis` never reaches `docs/`. The smoke check shows The Story on a drink with a write-up and no Story section on one without, at the five sizes, in light and dark.
- **Screenshots:** in `reports/plan21/`: one drink with a write-up and one without, at 1440 and 390, in light and dark.

## 5. Order of work

1. **Build** the `stories.json` support, the Story card, search, E15/W36/I06 and the tests, with an empty file. That's one commit: "Plan 21: The Story".
2. **Batch 3** (scores and write-ups) through the researcher, for the owner's approval. Then the shipper enters it.
3. **Backfill** write-ups for batches 1 and 2, the same way.

**No push** without the owner's word.

## 6. Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | Where write-ups live | **`content/stories.json`**, not new ledger columns. It keeps the ledger as the owner's record and matches the other approved-content files. |
| D2 | Combine with flavour batches? | **Yes.** It's one research pass, and the owner reviews scores and words together. |
| D3 | Use the owner's private notes? | **Only as guidance, never copied.** Tasting Notes are not used at all. |
| D4 | Drinks with nothing published | **One factual sentence from the ledger,** marked low confidence, so every drink gets something. |
| D5 | Where the Story card sits | **Under the title, above Specs.** It's the introduction to the drink. |
