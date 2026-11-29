# Update note: the 2026-11-27/29 batch (Sake Mama, Sake Matsuri)

Status: **The owner approved it (2026-11-29).** The owner's words, quoted:
- "approve all as reccomended . for 6 use this new image instead and this is a new bottle that i bought. for the 3 bottles with prices in the photo add the prices in as i have 10% off as well. Added the front view for 10"
- "Fukucho Seafood", answering which drink the "6" note meant.

**Ledger:** the researcher entered the rows, in two writes. Backups: `Research/backups/Drinks Ledger 2026-11-29 1548.xlsx` and `… 1549.xlsx`.

**Photos:** moved into `Photos/` by `Research/2026-11-29-photo-moves.ps1`. `New/` is empty.

This note is for the shipper's data update. No push without the owner's word.

## 1. What changed in the ledger

- **Core rows 336–354: 19 new drinks.**
  - **Sake Mama (Fermenteria by Sake Mama), 2026-11-27:**
    - Nabeshima Tokubetsu Junmai: 60ml Tasting.
    - Three wines: Grace Cabernet Franc 2015, Obuse Ordinaire Sauvignon Blanc 2016 and Obuse Clos de Cacteau Chardonnay 2016, each a **100ml Pour** (a new size).
    - Mizubasho Artist Series Dessert Sake 2022: 300ml Bottle.
  - **Sake Matsuri, 2026-11-29:**
    - Four HINEMOS Persona 5 Royal bottles: Joker, Violet and Crow (500ml), and Mona (**170ml Bottle**, a new size, free mini).
    - WRY Makgeolli.
    - Fukucho Hattanso and Rokkon Sapphire: both bought as 720ml bottles.
    - Yuho UFO, Kirei Mannen, Mansakunohana Summer Snowman, Umakara Mansaku Hiyaoroshi, Hello! Koueigiku Aiyama, Tatenokawa Malolac and Jozen Kiwi: 60ml Tasting samples.
- **Core rows 355–356: two repeat occasions.**
  - `umifudo-sea-food`: bought as a 720ml bottle.
  - `koueigiku-hello-omachi-sumizake`: a 60ml Tasting.
- **Detail sheets:** 15 Sake Detail rows, 3 Wine Detail rows and 1 Other Detail row (WRY).
- **Producers rows 176–181: 6 new makers, all `draft`, all in Japan or South Korea** (no new map country). They are Grace Wine (Chuo Budoshu), WRY Brewery, Matsumidori Shuzo, Mioya Shuzo, Kirei Shuzo and Tatenokawa Shuzo.
- **Validation list:** `100ml Pour` and `170ml Bottle` were added to Size on Core and New Entry.

## 2. Photos

- **New drinks:** every new drink has a front and a back label in `Photos/`. Tatenokawa Malolac has both too: the owner added its front.
- **Fukucho Seafood: the owner wants the new photo used *instead of* the old one** as the main picture.
  - The new front is `Fukucho Seafood Sparkling (second photo).jpg`, and the old `Fukucho Seafood Sparkling.jpg` is kept.
  - Add a manual `"front": "Fukucho Seafood Sparkling (second photo).jpg"` to the `umifudo-sea-food` entry in `content/photo-map.json`.
  - Make the label crop again from the new front.
  - Check that the old photo no longer shows as the main one. It may stay as a second view if the site shows those.
- **Hello! Koueigiku Omachi:** its new photos go in as `(second photo)` and `(back label)`, with no change to the main picture.

## 3. Knock-on work for the shipper

1. **New sizes:**
   - `100ml Pour` and `170ml Bottle` read naturally wherever sizes show.
   - In the Plan 15 §4.2 shell rules, `100ml Pour` doesn't count as a bottle. A wine whose only size is a pour uses its wine bottle by colour.
2. **Label crops (Plan 13 §3):** make and check crops for the 19 new fronts and the new Fukucho Seafood front.
3. **Bottle shells:** add these to `content/bottles.json`. The designer picked them from the photos:

   | ID | Shell |
   |---|---|
   | `mizubasho-artist-series-dessert-sake-2022` | `sake-small` |
   | `hinemos-joker-persona-5-royal` | `sake-black` |
   | `hinemos-violet-persona-5-royal` | `sake-pink` |
   | `hinemos-crow-persona-5-royal` | `sake-frosted` |
   | `hinemos-mona-persona-5-royal` | `sake-small` |
   | `rokkon-junmai-ginjo-sapphire` | `sake-black` |
   | `yuho-ufo-kioke-junmai-muroka-nama-genshu-kimoto` | `sake-brown` |
   | `kirei-mannen-junmai-daiginjo-nama-genshu` | `sake-black` |
   | `koueigiku-hello-aiyama-muroka-nama-genshu` | `sake-black` |
   | `tatenokawa-malolac-junmai-daiginjo` | `sake-sparkling` |
   | `jozen-kiwi-yurai-kobo` | `sake-clear` |
   | `umifudo-sea-food` | `sake-clear` (matches the new main photo) |

   The rest keep their defaults:
   - Nabeshima, Hattanso, Summer Snowman and Umakara → `sake-green`;
   - WRY → `makgeolli`;
   - Grace → `wine-red`, and the two Obuse whites → `wine-white`. Confirm the Wine Detail Colours give these.
4. **Tests:** update `test_real_counts` to the new drink count (expected 325; confirm from the build) and to the category counts.
5. **Build and checks:** full pytest, 0 build errors, a clean privacy scan (no Notes, prices or original filenames in `docs/`) and the smoke checks at all sizes, including the map smoke.
6. **New arrivals:** confirm that the counter's New arrivals now start with the 2026-11-29 drinks.
7. **Screenshots** in `reports/updates/2026-11-29/`:
   - the welcome page (1440×900 and 390×844);
   - the drink pages for HINEMOS Joker, Grace Cabernet Franc (showing "100ml Pour"), HINEMOS Mona (showing "170ml Bottle") and Fukucho Seafood (the new main photo).
8. **Commit:** "Data: 2026-11-27/29 batch (Sake Mama, Sake Matsuri)". **No push.**
