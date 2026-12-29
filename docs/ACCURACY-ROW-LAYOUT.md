# Reading two-period statements and ruled tables

**Keep [LocalTable 2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed.** The new reader repaired a wrapped description on one financial statement. The improvement fell short of the [release criteria](PLAN-ROW-LAYOUT.md). This branch remains experimental.

[Per-image scores](ACCURACY-ROW-LAYOUT.csv) · [Frozen candidate](https://github.com/gioguidi/LocalTable/tree/28a34ba303b3054113747f6161e8f1b0ab8ea87b) · [Source documents](../Tests/PublicFilings/README.md#collection-42) · [Reproduction steps](../Tests/Architecture/README.md)

## What we tested

One failure can ruin a table even when the digits look right. A description wraps onto a new line, the reader gives the continuation its own row, and every number below it moves. The [annual statement reader](../Pane/annual_grid.py) uses two consecutive years and at least three pairs of amounts with consistent right edges to find the columns. It checks the ink under the amounts and keeps separate label columns when the layout supports them. It can rejoin wrapped text before digit verification.

The [ruled reader](../Pane/body_grid.py) now considers two numeric columns and tables without a standalone title. It can keep split parenthetical captions together. Both paths check whether the draft retains the original printed figures and require review. Neither uses totals to generate amounts. We kept Automatic number conversion, local processing, and the eight-second recognition budget.

The 39 public images contain 780 numeric targets from 31 documents. Of those, 23 paper scans contribute 520 targets. The 16 paper statements deliberately favor two-period schedules. The seven ruled paper tables are from the U.S. Geological Survey and Bureau of Labor Statistics. The only negative targets come from the digital classroom group. We selected no private screenshots, photographs, or native PDF imports. The results describe this sample, which includes several recurring layouts.

The comparison uses the complete research branch, including [earlier work](ACCURACY-BODY-GRID.md), with the same Swift binary and OCR assets as 2.12.0. Both use the Fin model and optional PP-OCRv5. A synthetic regression case prompted a [restart](PLAN-ROW-LAYOUT.md#protocol-amendment-before-the-complete-comparison). We verified that the input and scoring hashes matched. The results below cover both complete passes, with the order reversed on the second. Repeats measure consistency on the same images.

## Results

A correctly placed number must have the right sign, percentage scale, and cell address in the Excel preview. The [context check](../Tests/PublicFilings/ASSOCIATION.md) separately requires a unique label and matching heading path, amount, and currency. It can withhold credit for an ambiguous match. An unmarked error is an incorrect or extra number without an individual warning, even if a table-level warning blocks insertion. Times exclude initial preparation, preview conversion, and the simulated Excel insert.

| Measure | 2.12 first | New first | 2.12 repeat | New repeat |
| --- | ---: | ---: | ---: | ---: |
| Correct Excel numbers in place | 275/780 (35.3%) | 277/780 (35.5%) | 275/780 (35.3%) | 277/780 (35.5%) |
| Paper scans | 142/520 (27.3%) | 144/520 (27.7%) | 142/520 (27.3%) | 144/520 (27.7%) |
| Two-period paper statements | 109/209 (52.2%) | 112/209 (53.6%) | 109/209 (52.2%) | 112/209 (53.6%) |
| Correct with verified context | 61/780 (7.8%) | 63/780 (8.1%) | 61/780 (7.8%) | 63/780 (8.1%) |
| Complete numeric tables | 11 | 11 | 11 | 11 |
| Complete with labels and headings | 1 | 1 | 1 | 1 |
| Wrong or extra numbers without cell warnings | 102 | 101 | 102 | 101 |
| Correct numbers flagged | 96/275 (34.9%) | 98/277 (35.4%) | 96/275 (34.9%) | 98/277 (35.4%) |
| Correct grid dimensions | 23 | 24 | 23 | 24 |
| Read failures | 0 | 0 | 0 | 0 |
| All secondary checks finished | 26 | 24 | 26 | 24 |
| Automatic inserts attempted | 0 | 0 | 0 | 0 |
| Median recognition | 2.301 s | 2.366 s | 2.363 s | 2.576 s |
| 95th percentile | 4.260 s | 4.306 s | 4.300 s | 4.702 s |

| Measure | 2.12 first | New first | 2.12 repeat | New repeat |
| --- | ---: | ---: | ---: | ---: |
| Digital reports | 67/89 (75.3%) | 67/89 (75.3%) | 67/89 (75.3%) | 67/89 (75.3%) |
| Canadian reports | 63/95 (66.3%) | 66/95 (69.5%) | 63/95 (66.3%) | 66/95 (69.5%) |
| Reserve Bank reports | 46/114 (40.4%) | 46/114 (40.4%) | 46/114 (40.4%) | 46/114 (40.4%) |
| USGS and BLS tables | 33/311 (10.6%) | 32/311 (10.3%) | 33/311 (10.6%) | 32/311 (10.3%) |
| Classroom tables | 66/171 (38.6%) | 66/171 (38.6%) | 66/171 (38.6%) | 66/171 (38.6%) |

Both orders produced identical counts. The overall gain was **0.26 percentage points** against a five-point target. A paired 95% interval by source document spans −0.33 to +1.21 points. On paper the gain was **0.38 points** against an eight-point target, with an interval of −0.52 to +1.89. We resampled the 31 documents 10,000 times with seed 220. Shared publishers and recurring designs limit how far we can generalize.

All three new placements came from one Canadian schedule. Removing the Canadian group leaves 212/685 for 2.12 and 211/685 for the research build. The number of complete tables did not improve. Unmarked errors fell by just one, short of the 20% target. Among the 274 placements correct in both versions, four acquired warnings and one lost a warning. Recognition met the time targets. All previews required review, so this trial cannot establish safety for unattended Excel writes.

## How often did the new approach apply?

In a [separate native read](../Tests/Architecture/proposals42.csv), the two-period detector proposed a change on only two of 39 tables. Both were Canadian. Before verification, its drafts matched 24 of their 26 amounts in position under the reference number convention. The full 2.12 reader already got 22 of those 26 right. On this separate run the ruled detector proposed no changes. The other 37 images included 36 declined proposals and one without a single native grid. A fresh diagnostic cannot establish the exact route of an earlier timed read.

A separate trace through the frozen candidate located a failure on [Acrofund, page 4](https://archive.org/download/McGillLibrary-636291-23959/636291.pdf). On the same request, the first draft had 14 rows and three columns, with all 13 numbers in place. The two-period detector correctly left those amounts alone. A later layout fallback merged the years into one cell, creating a 14-row, two-column table. Neither full reader placed any of the 13 correctly as Excel numbers. We tested a safeguard after the trial.

## What changed in the preview

- **[Bureau of Municipal Research](../Tests/PublicFilings/scans42/README.md)**. The release split the balance description at “for the year” in the 1955 expenditure account. Rejoining it brought both balances and one total into position. Both readers still returned the printed `$12,049.65` as `$12.049.65`, leaving that cell as text
- **[Toronto Stock Exchange](../Tests/PublicFilings/scans42/README.md)**. Both readers placed all ten figures. The release duplicated part of the thousands heading. The research build placed the complete heading over the labels instead of the two years. The preview no longer flagged 1,952 under 1981. The number was correct, but the context screen identified a newly unmarked scale risk because of the heading placement. The table still required review
- **[Escanaba River](../Tests/PublicFilings/history42/README.md)**. Both readers dropped the title and shifted May into April’s row. April and May both showed a maximum of 3,390. The release gained a position match by coincidence. The research build returned `3,390 |` as text. We kept the one-position loss in both comparisons. Neither version earned context credit for the value

## Why another OCR pass alone is unlikely to solve this

The [offset check](../Tests/PublicFilings/offsets.py) found 451 of 780 amounts somewhere in the research preview, counting duplicates only up to their printed frequency. Of the 174 matches outside the right cell, **107 were one row away**, 38 were farther away in the same column, and 29 had ambiguous matches. None of the uniquely matched misplaced values required a column change. A repeated amount or coincidental match can inflate these counts.

With the answer key, the [row alignment diagnostic](../Tests/PublicFilings/alignment_limits.py) could place 411 amounts by choosing a single offset per table and 450 by allowing gaps while preserving row order. These figures illustrate where errors cluster. The app has no answer key and cannot choose shifts this way.

The other 329 targets were absent as matching typed values from the scored body. This includes text, missing cells, mismatches, and amounts that fell above the reference body. Switching all research previews to US format would raise placement from 277 to 323 but also raise unmarked errors from 101 to 115. [Classroom tables 003 and 007](../Tests/PublicFilings/textbooks42/README.md) alone gained 46 placements under US formatting. Users should check the printed separators before changing the format.

## Does a tighter capture help?

We selected 13 titled reports after seeing results and asked reviewers to mark cuts using the source pages and reference headings without showing them the OCR outputs. They found 11 possible cuts. On New York earnings and Acrofund, a cut would remove necessary information. The retained cuts kept the year and unit headings and all body rows. They still risk losing context. For example, the ADT cut removes the parent-company qualifier.

On [these 11 images](../Tests/Architecture/titles42.csv), we compared the original 2.12.0 previews with two reads of the cropped images in opposite orders. Both passes gave the same counts.

| Measure | Full excerpt | Title removed |
| --- | ---: | ---: |
| Correctly placed numbers | 77/153 | 80/153 |
| Unmarked wrong or extra numbers | 37 | 33 |
| Correct numbers flagged | 17 | 21 |
| Read failures or automatic insert attempts | 0 | 0 |

The Minneapolis assets table gained 12 placements and Boston earnings lost 10. Overall, three improved, two regressed, and six stayed level on placement. We kept automatic trimming off. These are exploratory checks on the same documents. They contribute no new targets to the main comparison.

## Protecting a correct first reading

The [follow-up change](https://github.com/gioguidi/LocalTable/commit/997d502d3ef1003b9837a234d31adb538dbc4114) checks whether the fallback merged two dates from a single estimated table with no cell boxes. It requires the first draft and the printed rows to agree on every cell from the dates down, including blanks. Text above the dates must agree line by line. It preserves those rows, checks the original image for masks, runs crop verification, and requires review. The [regression cases](../Pane/test_annual_grid.py) include a wrapped description, a changed sign, a missing value, reversed years, and masked ink.

A first attempt joined a wrapped description and failed the exact row check. We left the line breaks intact in the preservation path. In two development reruns of the eight Canadian statements, the number of placements rose from 66 to 78 of 95. All 12 gains came from Acrofund. The verifier preferred 48,687 to the printed 48,681 and flagged the conflict. It also flagged one more correct number. Secondary verification was partial. There was no new fully correct table, improvement in verified context, or automatic insertion.

The original preview combined the statement title with the date and split the first description over two rows. Those errors offset each other in the position score. This is why the 12 recovered placements still require review.

We reran all 39 images once with the safeguard and repeated the Canadian group. [The follow-up scores](../Tests/Architecture/periods42.csv) compare the original candidate with the revised code. On these known images, placements went from 277 to 289 of 780 and correct numbers flagged from 98 to 99. Only Acrofund changed on the recorded accuracy measures. The preview still omitted the second printed dollar sign. That put 11 unflagged values under an incomplete currency heading in the risk check. Their digits matched, but none earned context credit. Review stayed mandatory. This exercise cannot establish the gain on another issuer.

## Next experiment

Preserve the locations and text of the dates, currency, and unit headings separately from row labels. Before accepting a new grid, compare the old and new associations between each label, period, and value. Reject a layout that loses an established association. Test that rule on new publishers, including statements with negative amounts and mixed units. Keep number-format changes separate so that a better conversion rate cannot hide wrong rows.
