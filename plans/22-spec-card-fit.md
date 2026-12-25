# Plan 22: Spec values that fit their cards

Status: **Approved by the owner (2026-12-05):** "7 no fit them in properly". That was the answer to "On phones, spec cards split long words… Should I plan a fix?" No push without the owner's word.

## The problem

On narrow screens the big value in a spec card breaks mid-word. Examples:
- "Macedo-n Ranges" on Defialy (390 px);
- "Distiller-y bottling" and "Ex-bourbon , Côte Rôtie wine" on Ardbeg Smoketrails (390 px).

The value uses the large display type in a half-width card, so a long single word is wider than the card.

## The rule

**A word is never split.** Values wrap only between words. Every value fits its card at every size from 320 px up, in light and dark.

## How

1. **No mid-word breaks.** Spec values use `overflow-wrap: normal; word-break: normal; hyphens: manual`. Remove any `break-word`, `anywhere` or `hyphens: auto` on them.
2. **Size steps down for long values.** The build (or the page script) gives each value a length class from its longest word and total length:
   - **short:** the current size;
   - **long:** one step smaller;
   - **x-long:** two steps smaller, never below the card body's heading size.
   
   Set the thresholds so that the longest word in the real data fits a half-width card at 320 px. Measure that in the browser, don't guess.
3. **Wide cards for long text.** A value that still doesn't fit at the smallest step, or any list value (cask types, grape lists, blends), spans the full row of the specs grid instead of half.
4. **Lists read as lists.** Multi-part values like casks are joined with ", " and no stray space before the comma ("Ex-bourbon, Côte Rôtie wine"). Fix the joining where it's built.
5. **The Tab row on phones.** The Tab's visit chips wrap onto new lines inside the page width instead of running off the right edge (seen on Ardbeg and Defialy at 390 px).

## Checks

- **smoke_brutal:** at each of the five sizes, in light and dark, for every drink page, check two things:
  - no spec value's `scrollWidth` exceeds its card's content width;
  - no single word is split across lines. The check compares each word's rendered line boxes, or uses an equivalent check the shipper documents.
  
  The Tab must not scroll sideways.
- **Screenshots** in `reports/plan22/`, at 390 dark and 1440 light: Defialy, Ardbeg Smoketrails, and one sake with a long rice name.
- One commit: "Plan 22: spec values fit their cards". No push without the owner's word.

## Addendum, 2026-12-25: no half-empty last row on phones

On phones and small tablets (up to 900 px) the plain spec cards sit two to a row, so an odd card can be left beside an empty space (Hello! Omachi: Grade, Rice, then ABV alone). When a half-width card is alone in its row, it takes the whole row. The width is worked out after `fitSpecs` has widened any long values. Desktop is unchanged.
