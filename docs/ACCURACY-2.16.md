# LocalTable 2.16 research results

**Keep [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed.** The 2.16 experiment recovered 103 more positions in development. It recovered zero on fresh images, and one disputed digit got worse. Both readers met the speed targets. The candidate missed the [accuracy requirements](PLAN-2.16.md).

[Candidate source](https://github.com/gioguidi/LocalTable/tree/1958111d027f5437d2ebd1a69ba9425ed7f00fd8) · [Public inputs](../Tests/PublicFilings/README.md#collection-39) · [First pass](ACCURACY-2.16.csv) · [Reverse order](ACCURACY-2.16-repeat.csv) · [Context and risk counts](ACCURACY-2.16-context.csv)

## Comparison on new images

We ran each reader twice on the same 120 images, reversing the starting reader for each group on the second pass. The scorer uses the Excel preview in Automatic number mode. It requires the right value, sign, and percentage scale in the expected cell. Numbers stored as text do not count.

| Measure | 2.12.0 | 2.16 | Minimum improvement or limit |
| --- | ---: | ---: | ---: |
| Correct with verified context | 274/2,311 (11.9%) | 274/2,311 (11.9%) | +5 points |
| Correct at printed positions | 694/2,311 (30.0%) | 694/2,311 (30.0%) | +3 points |
| Correct on historical scans | 217/1,558 (13.9%) | 217/1,558 (13.9%) | +5 points |
| Exact dimensions, all amounts, no extras | 33/120 | 33/120 | +3 points |
| Unmarked errors per 1,000 targets | 167.0 | 167.0 | 15% fewer |
| Correct amounts flagged | 209/694 (30.1%) | 209/694 (30.1%) | No increase |
| Median warm recognition, first pass | 2.18 s | 2.21 s | ≤3 s |
| 95th percentile, first pass | 4.09 s | 4.28 s | ≤6 s |

The repeat produced the same counts. There were no newly correct positions, lost correct positions, or changes in which errors went unmarked. Both versions placed 74 of 147 negative amounts correctly. They matched the full text and numbers in 13 tables. One additional course table had the right dimensions and every target correct, but two extra numbers disqualified it from the strict count.

The [context check](../Tests/PublicFilings/ASSOCIATION.md) could link only 345 targets to identifiable labels, periods, and units. It confirmed 274. The rest of the 2,311 targets stay in the denominator, even when context is unresolved. Unmarked errors include 257 wrong numbers at expected positions and 129 extra numbers with no individual warning. A table-level warning may still have blocked insertion.

The paired 95% intervals for the change in context, placement, and paper placement were all 0.00 to 0.00 percentage points. Every source had the same score under both readers. Resampling those sources cannot establish equivalence on other documents. We used 10,000 draws of 89 documents or photographs with seed 220. Grouping photos by their two archives gave 71 groups and the same result.

## Why the change fell short

**The new rule declined every layout in the diagnostic replay.** Both readers produced identical initial cell grids on every paired image. After scoring, we replayed layout detection separately to trace the new checks. Of 120 images, 50 passed the geometry check, 41 yielded a draft, 19 agreed on the numeric rows, and 14 also preserved heading order. None justified a rebuild. The replay matched the saved cell grids on 118 images, so these intermediate counts are diagnostic.

**One wrong digit was hidden by the placement metric.** In [McGill scan 635248](../Tests/PublicFilings/scans39/scans-test.json), the line for refinery settlements shows 2,542,676. Both readers put it one row too high. The release retained 2,542,676, while the candidate selected 2,042,676. Both flagged the dispute and blocked automatic insertion. The exact-position score penalized both equally. This was the only change in Automatic preview values on either pass.

Four isolated replays of the same observations reproduced the cause. Sending the [layout warning](../Pane/server.py) into the worker also suppressed the [enlarged digit check](../Pane/ocr_verification.py). With the warning, both reads chose the wrong digit. Without it, both chose the right digit. All four still marked the cell uncertain. Keep the warning and insertion block. A future reader should test digit verification independently of the layout decision.

**Several lines of printed text can form one heading.** In Census table `census121-b`, both readers used eight rows above the first amount. The reference uses four. All 40 amounts were present and in the right columns, but four rows too low. This gives zero fixed-position credit, even though a user could recognize the correct body.

| Source | Targets | Correct in place | Best single shift | Ordered rows with gaps | Anywhere in body |
| --- | ---: | ---: | ---: | ---: | ---: |
| Digital annual reports | 290 | 176 | 208 | 216 | 230 |
| McGill scans | 490 | 110 | 274 | 302 | 338 |
| FRASER scans | 211 | 106 | 129 | 163 | 163 |
| Census scans | 857 | 1 | 427 | 510 | 532 |
| Photos and receipts | 160 | 100 | 101 | 102 | 112 |
| Course tables | 303 | 201 | 227 | 232 | 239 |
| **2.16 total** | **2,311** | **694** | **1,366** | **1,525** | **1,614** |

The last three columns use the answer key **after scoring**. [The diagnostic](../Tests/PublicFilings/alignment_limits.py) first chooses a vertical shift per table, then allows gaps between rows while retaining order and column positions, then counts matching amounts anywhere in the scored body. Repeated numbers can match by chance. These are optimistic limits. They are not achieved recognition scores. The release had one more match in each of these columns, on the Canadian statement above. All four receipts contributed zero correct positions among 18 targets. The 16 table photographs accounted for all 100 correct positions in that group.

In a separate exploratory check, we aligned the preview's first review row with the reference's first numeric row. We left the grid alone when the preview had multiple tables or no such row inside the scored body. This used reference information that the add-in cannot see. It gained 329 positions on 17 tables and lost 42 on six, including 25 losses across two bank scans. An automatic shift would be risky.

**Next experiment.** Use printed ruling lines and the spacing between columns to distinguish a multi-line heading from the start of the numeric body. When that decision is ambiguous, test an optional preview that lets the user confirm the first row and see how the first and last amounts line up. Measure the actual time to correct the table, wrong years and units, and the final Excel values. Keep the original preview available. Test on new sources before considering another release.

## Timing, review, and insertion

- Reversing the order gave median times of 2.05 s and 2.06 s, and 95th percentiles of 4.29 s and 3.92 s for 2.12 and 2.16. The slowest of all 480 reads took 5.19 s. Warm times exclude preparation, Excel startup, and insertion. All 24 preparation calls succeeded, with a maximum of 1.38 s
- Neither reader timed out, failed, used fallback, or reported an optional reader warning. Both completed secondary checks on 79 images per pass. The candidate showed a first review row on 70 images and a last row on 69. Only one image per pass offered the reversible title choice
- Replaying the candidate in the older sidebar without the extra review metadata changed zero values, flags, or insertion decisions. All 480 diagnostic views passed the display checks
- In each mode and pass, both readers simulated four automatic inserts with no table errors. No reconstructed or review-required table was automatically inserted. Four successes cannot establish safety for unattended use
- Manually forcing US format increased placement from 694 to 781 but raised unmarked errors from 386 to 457 in both builds. A single locale does not suit the whole collection

## How the reader changed

A correct number under the wrong year can be worse than an unreadable cell. The [candidate](https://github.com/gioguidi/LocalTable/tree/1958111d027f5437d2ebd1a69ba9425ed7f00fd8) checks where the amounts end on the page and compares those positions with the initial grid. The same mapping must explain complete rows near the top, middle, and bottom, including the intervening figures and section breaks.

It can then restore missing periods or labels, or put a detached currency symbol back with its amount. It keeps the original crops for unchanged figures, including apparent blanks where a second reader might find a printed dash. A repaired table always needs review. The [implementation notes](DEVELOPMENT.md#verifying-numeric-rows-in-the-216-experiment) describe the limits.

## What worked during development

On 59 deliberately selected earlier examples, placement rose from 265 to 368 of 1,376 printed figures. Eight images accounted for all 103 gains. No correct position was lost. Unmarked wrong or extra numbers fell from 323 to 290. The reader flagged 37 of the new correct amounts and three previously correct amounts. The [context check](../Tests/PublicFilings/ASSOCIATION.md) rose from 146 to 189. These examples influenced the design and cannot establish how well it works on new documents.

On a separate 70-image safety set, both readers simulated the same 63 automatic insertions with identical payloads. One existing label used “x” for “×” in a formula description. Its amounts were correct. The safety checks ran alongside other development work and supply no latency estimate.

## How to check the comparison

The [120 public inputs](../Tests/PublicFilings/README.md#collection-39) include 60 historical scans. New image hashes, identifiers, and normalized reference grids were checked against 5,210 earlier images and 5,169 distinct prior grids. Both readers received image pixels only. The optional local models were identical. No personal screenshots were used.

We grouped multiple pages from one report together. The 32 Canadian images come from 11 companies, below the original sampling goal of 16. The [selection record](../Tests/PublicFilings/scans39/README.md) explains the change. Census accounts for 857 of the 1,558 paper amounts. The course tables include 35 printed entries that the fixed scoring rules treat as text. Four receipts offer limited evidence about receipt performance.

Each package configuration passed 1,230 Python, 189 JavaScript, and 18 Swift tests. The full configuration was timed. Excel 16.118.1 on Mac read back the numeric value `5500` as `5,500`, negative currency as `($42.50)`, and a percentage as `12.5%`. A disposable workbook also verified literal formula-like text, leading zeros, overwrite protection, Undo, and protection for a later edit. The test used the Excel adapter with a simulated selection. It did not click the ribbon or measure human correction time.

Recompute the headline results and paired intervals from the published CSVs with Python 3.13 and the repository checkout.

```sh
python3 -IBS Tests/PublicFilings/read_results.py docs/ACCURACY-2.16.csv
```
