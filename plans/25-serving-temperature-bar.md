# Plan 25: Serving temperature as zone blocks

Status: **Approved by the owner (2026-12-25):** asked for "the serving temperature … as a bar with the numbers and zones", saw four designs, and chose "B, Zone blocks". No push without the owner's word.

## 1. What the visitor sees

The **Serve** row of the Tasting Notes card (Plan 24 §3.2) becomes a full-width block, placed after Goes with and above the source line, so the card's source line covers it too. From top to bottom:

1. **Label:** "SERVE", in the same mono label style as the other rows.
2. **Heading:** display type, 24 px (20 px on phones), such as "5 to 15°C" or "Chilled or room temperature".
3. **The bar:** five equal boxes in one 3 px ink frame, with 3 px dividers. Each box has a colour strip about 30 px high, then the zone name (display, 16 px) and its range (mono, 11 px).
4. **Key:** "Best" and "Also works" swatches, shown only when a drink has both.
5. **Tip:** body text, only if there is one.

| Zone | Name | Range shown |
|---|---|---|
| `cold` | Cold | 0-10° |
| `cool` | Cool | 10-15° |
| `room` | Room | 15-25° |
| `warm` | Warm | 25-45° |
| `hot` | Hot | 45-60° |

- **Best** is solid `--accent`. **Also works** is the accent in diagonal stripes on `--card`. An unlit strip is plain `--card`, with its zone name in `--muted`.
- Meaning never rests on colour alone: lit names are in `--ink`, and the bar has `role="img"` with a label such as "Serving temperature. Best: room, hot. Also works: cold, warm."
- The five boxes stay in one row from 320 px up. No word is cut or split (Plan 22). If a range doesn't fit at 320 px, reduce the padding before the type.
- It works in light and dark, has no animation and adds nothing to click.
- **About page:** one sentence: "Serving zones are a guide. The words come from the label, brewery or shop named on the card."

## 2. Data

`content/palate.json` entries get an optional `temp` beside `serve`:

```json
"temp": { "best": ["cold", "cool"], "ok": [], "text": "5 to 15°C, well chilled", "tip": null }
```

- `best` and `ok` are lists of zone names, with no zone in both. `best` is never empty.
- `text` is the heading, up to 45 characters. **Degrees appear only when a source gives them.**
- `tip` is optional, up to 120 characters.
- `serve` stays as it is. It feeds search, and an entry with `serve` but no `temp` keeps today's text row.
- No `serve`, no block.

**Turning words into zones**

| Source says | Zones |
|---|---|
| Degrees | every zone the range covers |
| Well chilled | cold |
| Chilled (冷酒) | cold, cool |
| Lightly chilled, not too cold | cool |
| Over ice, on the rocks | cold |
| Room temperature (常温) | room |
| Warmed, gently warmed (燗, ぬる燗) | warm |
| Hot (熱燗) | hot |

A storage or opening instruction ("keep refrigerated", "chill to 5°C before opening") is not a serving temperature, so it gets no `temp`.

## 3. Values for the current entries

| ID | best | ok | text | tip |
|---|---|---|---|---|
| sugata-omachi | cold | | Well chilled | |
| akishika-moto-plus-one-junmai-muroka-nam | cold, cool, room | | Chilled or room temperature | |
| roman-satsuki-junmai-daiginjo-ikkai-hi-i | cold, cool, warm | | Chilled or warmed | |
| kagura-hae | cold, cool | | 5 to 15°C, well chilled | |
| harada-natsu | cold | | Over ice | |
| akebono-color-umeshu-brown-label | cold, warm | | On the rocks or warmed | Also good with soda. |
| nabeshima-junmai-daiginjo-aiyama | cool, room | | 10 to 20°C, lightly chilled | |
| dassai-blue-type-50-junmai-daiginjo | cool | | Lightly chilled | |
| endo-daiginjo | cold, cool, room | | Chilled or room temperature | |
| umifudo-sea-food | cold, cool | | Chilled | Serve in a wine glass. |
| koueigiku-hello-omachi-sumizake | cold, cool | | Chilled | |
| kabosu-umeshu-sakurayama | cold | | On the rocks | Also good mixed with water. |
| komesou-brocken-splash-junmai-muroka-genshu | cold, cool, room, warm | | Cold, room temperature or warm | Also good over ice. |
| koshi-no-kanbai-junmai-ginjo-sai-mikino- | cold, cool, warm | | Cold or warm | The brewery suggests warm in summer and chilled in winter. |
| kubota-senju-ginjo | cold, cool, warm | | Chilled or gently warmed | Chilled for a clear, light feel, or gently warmed for softness. |
| kudoki-jozu-juicy-karakuchi-kai | cool | | Not too cold | This lets the softness and sweetness come through. |
| mizubasho-natsusake-junmai-ginjo-origarami-namachozo | cold | | Well chilled | Suits hot weather. |
| nabeshima-blossoms-moon | cold | | Well chilled | Gas can build, so open with care. |
| niida-taruzake | warm | | Good warmed | Heavy chilling hides much of the cedar. |
| sawahime-daiginjo-tobingakoi-origarami-nama | cool | | Not too cold | Serve in a wine glass. |
| shichifukujin-super-dry-junmai | room, hot | cold, warm | Room temperature or hot | Chilled and gently warm also work. |
| tenmei-junmai-ginjo-hiire-black-label | cold, room, warm | | Chilled, room or gently warmed | |
| yoshidagura-u-night-and-dance-junmai | cold | | Well chilled | A wine glass suits it. |

**Text row only, no `temp`:** odayaka-sparkling (storage and opening advice) and taiheikai-sparkling (opening instruction).

These restate approved `serve` text, so no new claims are made. From now on, each research batch proposes `temp` along with `serve`, and the designer checks it against the source.

## 4. Checks

- **E19 (or the next free code):** `temp` has an unknown zone, a zone in both lists, an empty `best`, no `text`, a field that is too long, a price or a URL, or there is no `serve` beside it.
- **Tests:** every row of §3 matches the built data. Degrees in `text` must also appear in `serve`. Drinks without `temp` still render the text row.
- **smoke_brutal:** the bar at five sizes, light and dark: five boxes in one row, nothing cut off, the right strips lit. Measure the text's own edges, as in the Plan 22 fix.
- **Screenshots** at 390 and 1440, light and dark: shichifukujin-super-dry-junmai, kagura-hae, komesou-brocken-splash-junmai-muroka-genshu, tenmei-junmai-ginjo-hiire-black-label and odayaka-sparkling.
- One commit: "Plan 25: serving temperature as zone blocks".
