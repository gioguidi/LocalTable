# Which table layout should LocalTable keep?

**Keep [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed.** The research branch improved the first placement score by 6.46 percentage points. The gains were concentrated in eight tables. Older scans, complete tables, verified labels and headings, and warning rates missed the [release criteria](PLAN-SELECTION.md).

[Per-image scores](ACCURACY-SELECTION.csv) · [Frozen candidate](https://github.com/gioguidi/LocalTable/tree/ea92df7a80aeb0a2741d4c2f22905f443dbce381) · [Public images and sources](../Tests/PublicFilings/README.md#collection-43) · [Reproduction steps](../Tests/Architecture/README.md#collection-43)

## What changed

We compared complete layouts on [237 previously studied images](../Tests/Architecture/alternatives43.csv). Before crop verification, the selected layouts placed 2,407 of 4,746 amounts under the reference number convention. With the answer key, the best available whole layout for each image placed 2,613. That optimistic 4.34-point gap came from 22 images. In 20 of those, the first layout was best or tied. This led to three small changes.

- [Keep the original rows](../Pane/layout_choice.py) when a later layout drops a corroborated year heading or splits a continuous schedule. Require the same body, physical text positions, and stable column edges. Keep review mandatory
- [Recheck a disputed digit](../Pane/ocr_verification.py) if PP-OCRv5 backs the original amount. An enlarged crop must also support the original digit. Preserve the warning, exclude masked cells and checked equations, and use only the remaining time
- [Interpret repeated dollar headings](../Pane/finance_formats.py) as evidence for comma grouping. A value printed as `5,614` under `$000` becomes 5614 with a separator warning. The reader never multiplies the printed value by 1,000

## How to read the comparison

The two passes use the **same 160 public images**, with reader order reversed. They cover 2,956 targets from 92 source URLs. Neither the reference grids nor any manual choices were supplied to the automatic reader. Both builds used the same Swift binary, Fin model, and optional PP-OCRv5 assets. The frozen [plan](PLAN-SELECTION.md) and [input manifests](https://github.com/gioguidi/LocalTable/tree/8dbb47ce8213f55976f489d22e31cfbc5ca76198/Tests/PublicFilings) preceded the first recognition run.

A placement requires an Excel number at the expected address with the correct sign and percentage scale. A complete numeric table also needs the right dimensions and no extra numbers. [Verified context](../Tests/PublicFilings/ASSOCIATION.md) checks row labels, sections, headings, and currency separately, so a correctly labeled row may earn context credit after a shift. Even a perfect copy can establish unique context for only 2,053 targets. The remaining 903 lack sufficient headings or distinct labels. The full denominator is retained.

| Measure | 2.12 first | Trial first | 2.12 repeat | Trial repeat |
| --- | ---: | ---: | ---: | ---: |
| Correct positions / 2,956 | 1,050 (35.5%) | 1,241 (42.0%) | 1,013 (34.3%) | 1,241 (42.0%) |
| Everyday examples / 1,232 | 530 | 671 | 502 | 671 |
| Paper scans / 1,194 | 227 | 277 | 227 | 277 |
| Correct with verified context / 2,956 | 329 | 384 | 299 | 384 |
| Complete numeric tables / 160 | 45 | 47 | 43 | 47 |
| Complete including headings and labels | 11 | 11 | 9 | 11 |
| Correct grid dimensions | 83 | 86 | 81 | 86 |
| All secondary checks finished | 109 | 98 | 109 | 98 |
| No table returned | 0 | 0 | 1 | 0 |
| Fallback used | 0 | 0 | 4 | 0 |
| Median recognition | 1.99 s | 2.02 s | 1.96 s | 1.94 s |
| 95th percentile | 3.49 s | 3.79 s | 3.98 s | 3.74 s |
| Maximum | 5.37 s | 6.11 s | 6.31 s | 5.13 s |

**Interpret the repeat cautiously.** While the release was processing classroom images, Apple Vision paused for Neural Engine model compilation. A local installation check also ran during this period. One image returned no table, and four images across the repeat used fallback. Removing those same five images from all four runs leaves 1,011 versus 1,162 of 2,852 in both orders, a **5.29-point** improvement. All original results remain in the main comparison.

Timing covers the warmed recognition call, including failures, on one Mac with varying shared load. It excludes preparation calls, waits for background preparation, conversion, and Excel. Some preparation waits exceeded a minute. Two recognition batches could run together. These measurements cannot guarantee the time from clicking to insertion.

## Where the gain came from

| First pass | 2.12 | Trial | Difference |
| --- | ---: | ---: | ---: |
| Annual reports | 352/456 | 352/456 | 0 |
| Classroom tables | 178/776 | 319/776 | +141 |
| Canadian paper reports | 122/371 | 122/371 | 0 |
| Reserve Bank paper reports | 102/221 | 102/221 | 0 |
| Historical health and tax statistics | 3/602 | 53/602 | +50 |
| Photographs | 175/239 | 175/239 | 0 |
| German and Austrian digital tables | 118/291 | 118/291 | 0 |

All 191 additional placements came from five classroom tables and three statistical scans. The 50 paper gains did not increase verified paper context. Only 17 paper amounts passed that stricter check in either build. The first-pass gain drops to 2.29 points without the classroom group and 3.38 points without the six chapters of one NYU textbook. Those chapters supply 502 of 776 classroom targets. Twenty photographs share a single source archive. The international scoring keys normalize decimal commas, while the pixels retain their original punctuation. This mix does not represent typical use.

The paired 95% intervals resample complete source URLs 10,000 times with seed 220. The overall gain was +6.46 points [+2.26, +11.25] on the first pass and +7.71 [+2.81, +13.48] on the repeat. Paper gained +4.19 points [0.00, +10.51] in both orders. URLs can share a publisher, layout, or textbook. The intervals reflect sampling within this collection and do not capture all of that dependence.

### What this iteration added

The headline comparison includes all research since 2.12.0. In [one additional pass](../Tests/Architecture/previous43.csv), the [preceding research build](https://github.com/gioguidi/LocalTable/tree/cb7f60d18168762756465982b07d58a172a00f03) placed 1,177 numbers. Three reads failed and two used fallback. The follow-up ran alongside part of the repeat and paused during model preparation. It had no reverse pass.

Removing the same five affected images on both sides leaves **1,177 versus 1,210 of 2,773**. The entire 33-number gain came from two [classroom examples](../Tests/PublicFilings/textbooks43/README.md) with repeated dollar headings. All 33 were correct and carried numeric warnings. The two examples do not justify clearing warnings for other tables. We found no additional placement gain from the new layout or disputed-digit rules in this matched comparison.

## Review and safety

| Measure | 2.12 first | Trial first | 2.12 repeat | Trial repeat |
| --- | ---: | ---: | ---: | ---: |
| Wrong or extra numbers | 1,159 | 1,032 | 1,137 | 1,032 |
| Without an OCR cell flag | 472 | 447 | 466 | 447 |
| Without either cell marker | 465 | 447 | 466 | 447 |
| Correct positions with OCR flags | 367 | 453 | 346 | 453 |
| Correct positions with either marker | 371 | 512 | 350 | 512 |
| Simulated automatic insertions | 1 | 1 | 1 | 1 |
| Simulated automatic insertions with table errors | 0 | 0 | 0 | 0 |

The registered metric uses individual OCR flags. The [supplemental check](../Tests/Architecture/selection_flags.py) also reconstructs [numeric warnings by group](../Tests/Architecture/markers43.csv) from saved conversion reports, including grouping and scale cautions. A cell can lack both markers while its entire table requires review. Wrong or extra numbers exclude text and missing cells. In the trial, 652 targets held the wrong number, 549 held text, and 514 were empty or missing. A further 380 numeric values appeared outside target positions.

Among 1,050 placements correct in both builds on the first pass, 11 OCR flags disappeared and eight appeared. Another 89 of the 191 newly correct numbers were flagged. The overall correct-number OCR flag rate rose from 35.0% to 36.5%. Including numeric warnings, the trial marked 41.3% of its correct placements. Wrong or extra numbers without OCR flags fell 5.3% on the first pass and 4.1% on the repeat. Both falls missed the 20% target.

The first pass exposed 21 newly wrong or extra numeric positions, five with neither individual marker. In the [1951 New York statement](../Tests/PublicFilings/banks43/README.md), a year landed in the position for 6,532,687. The table required review. The context screen found 18 additional possible scale issues and 11 possible period issues in each comparison. These can overlap and include disrupted headings. The repeat added one sign risk relative to fallback on a shifted classroom table. On the first pass both builds already showed the same positive 340,000 in the position for negative 1,150,000. Only one table qualified for simulated automatic insertion, so this sample cannot establish safety for unattended use.

## What a sidebar choice can and cannot fix

The [manual simulation](../Tests/Architecture/choices43.csv) replayed first-pass candidate scans in a simulated workbook with the actual sidebar and converter. It applied each choice wherever offered, without inspecting the answer. The format tests covered 46 column actions and 156 cells in 24 images. These are deliberately indiscriminate clicks, not measured user behavior.

| Consequence | US for every offered column | European for every offered column | Omit added blanks wherever offered |
| --- | ---: | ---: | ---: |
| Images affected | 24 | 24 | 4 |
| Correct positions gained | 75 | 0 | 0 |
| Previously correct positions lost | 0 | 33 | 19 |
| New wrong or extra numbers | 45 | 153 | 19 |

A format can turn an unrecognized text cell into a number on the wrong row. Removing a blank can shift every following row. **Compare the picture first.** The [controls](DEVELOPMENT.md#research-sidebar-controls) never trigger insertion on their own. Column choices apply only to the listed values. The user must confirm a change in section spacing before writing.

## Development checks and next decision

The [earlier Acrofund case](ACCURACY-ROW-LAYOUT.md) returned 48,681 after the targeted recheck, still flagged for review. In nine deliberately selected older examples, the new reader placed 8/10 Dallas amounts, 14/14 on a Canadian asset statement, and 21/21 on a split exercise. It placed only 6/48 on a Census example and 0/11 on another classroom exercise. These are development checks. They do not contribute to any of the scores above.

After the freeze, [additional checks](https://github.com/gioguidi/LocalTable/commit/00c582a) reset stale choices after edits, keep other warnings visible, and exclude rate and identifier headings from dollar proposals. Replaying all 320 saved candidate results through that revision changed no automatic or US conversion requests, payloads, OCR flags, confidence levels, or simulated write counts. A [later wording change](https://github.com/gioguidi/LocalTable/commit/40f158d) shows section starts and calls out the 1,000× risk. The [live Excel test](../Tests/ExcelSmoke/README.md) verified values, formats, overwrite protection, and Undo in a disposable workbook using an Apple Events adapter. It did not load the experimental ribbon or test the Office.js transport.

**Prioritize row placement.** The [answer-key diagnostic](../Tests/PublicFilings/alignment_limits.py) found 2,199 of the 2,956 amounts somewhere in the preview body, matching duplicates only once. With perfect knowledge of the answers, shifting whole rows while preserving order and columns could place at most 2,006 of them. The 765-position gap above the actual 1,241 is an upper bound. Matching a repeated value can be accidental. Next, test whether the original picture can distinguish titles, headings, and wrapped row labels before accepting the numbers. Require new public examples, preservation of signs and units, and fewer unnecessary warnings before considering a release.
