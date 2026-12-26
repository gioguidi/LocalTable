# LocalTable 3.10 evaluation

**Keep 2.6.1 as the supported release.** On 160 new tables, the first 3.10 build placed 133 more numbers correctly than 2.6.1 and one fewer than 2.9. It fell short of the eight percentage points required over the release and showed no clear advantage over the previous candidate. An unmarked number still needs checking, especially when a heading spans several rows.

## First comparison

The first pass covered 2,332 printed amounts in 160 tables from 108 source documents or photographs. See [the score for each table](ACCURACY-3.10.csv).

| Measure | 2.6.1 | 2.9 | 3.10 |
| --- | ---: | ---: | ---: |
| Excel number in the right cell | 1,383 (59.3%) | 1,517 (65.1%) | 1,516 (65.0%) |
| Number recovered somewhere in the body | 1,824 (78.2%) | 1,846 (79.2%) | 1,844 (79.1%) |
| Negative amounts in the right cell, out of 226 | 110 | 117 | 117 |
| Wrong Excel number at a target | 286 | 201 | 201 |
| Of those, no cell warning | 202 | 129 | 129 |
| Unmarked mistakes per 1,000 targets | 86.6 | 55.3 | 55.3 |
| Text at target | 278 | 265 | 268 |
| Missing target | 385 | 349 | 347 |
| Additional numbers outside targets | 171 | 144 | 143 |
| Of those, no cell warning | 115 | 100 | 98 |
| Correct share of unmarked numbers including extras | 74.4% | 81.8% | 81.9% |
| Correct numbers with a cell warning | 464 (33.6%) | 490 (32.3%) | 486 (32.1%) |
| Tables with correct dimensions | 102 | 111 | 111 |
| Tables with correct dimensions and every amount in place | 63 | 77 | 76 |
| Tables passing the full check including text | 30 | 36 | 36 |
| Simulated automatic insertions | 2 | 1 | 1 |
| Of those, failed the full check | 1 | 0 | 0 |
| Median recognition time | 1.67 s | 1.68 s | 1.70 s |
| 95th percentile | 3.15 s | 3.12 s | 3.26 s |
| Longest recognition time | 3.50 s | 3.88 s | 4.09 s |

### Where the gains came from

| Source and number of tables | 2.6.1 | 2.9 | 3.10 |
| --- | ---: | ---: | ---: |
| 32 digital annual reports | 484/647 | 516/647 | 516/647 |
| 64 scans of printed reports | 407/872 | 497/872 | 499/872 |
| 24 table photographs | 113/232 | 113/232 | 113/232 |
| 8 receipts | 14/83 | 26/83 | 26/83 |
| 32 teaching examples | 365/498 | 365/498 | 362/498 |

The paired gain over 2.6.1 was **5.70 percentage points** (95% interval +2.36 to +9.98). Removing the largest contributor reduced it to 4.52 points. Excluding paper scans left 2.81 points. Against 2.9 the difference was **−0.04 points** (−0.39 to +0.24). Comparing these builds on the same images matters. Rates from [the previous study](ACCURACY-2.9.md) reflect a different mix of documents.

**Layout matters more than isolated digit errors in this sample.** On the 111 tables with the right dimensions, 3.10 placed 1,479 of 1,669 numbers correctly. On the other 49, it placed 37 of 663. Those 49 accounted for 120 of 129 unmarked wrong figures at target positions. These groups depend on the result, so their difference cannot predict how many digits a layout repair would recover.

Compared with 2.6.1, the first 3.10 pass gained 140 correct positions and lost seven. Six mistakes without a cell warning were new. Compared with 2.9, the restored heading on `630613-assets` put two more amounts in place, but two new positions had unmarked mistakes. Later rows were still joined. A trailing currency sign on `vfc-p095` produced an extra number in a shifted grid. Both tables still needed review. A fallback read of `textbook32-026` lost three correct amounts. All images produced output.

The simulated 2.6.1 insertion on `textbook32-015` left out the final figure. The only automatic insertion in each candidate, `textbook32-012`, passed the full check. One successful table gives little evidence about unattended use. Leave auto-insert off for financial statements and photos.

### Stability check

On the [reverse-order repeat](ACCURACY-3.10-repeat.csv), 3.10 placed 1,509 numbers (64.7%), 2.9 placed 1,507 (64.6%), and 2.6.1 placed 1,386 (59.4%). Against 2.6.1 the paired difference was +5.27 points (95% interval +1.81 to +9.67). Against 2.9 it was +0.09 points (−1.20 to +1.33). The 3.10 median was 1.72 seconds, the 95th percentile was 3.42 seconds, and the longest scan took 5.40 seconds.

Exactly four table and reader combinations changed counts between passes. In each, one pass used fallback recognition. On 3.10, the teaching example recovered three numbers while `633228-funds` lost ten. On 2.9, `637478-income` lost ten, and on 2.6.1, `635816-funds` gained three. Both runs left 129 wrong numbers without cell warnings on 3.10. The insertion counts were unchanged.

## What changed in 3.10

- Keep the right year above each column when two sets of figures share the same years. Check the original table and positioned words before restoring a title or a line of units
- Reconnect a heading that the reader separated from a block of amounts. Require aligned years, matching printed rows, a small gap, and consistent column positions
- Combine a date split over several lines when a reporting period and the individual column positions support it. Keep shared captions separate
- Offer Excel numbers for some dollar amounts that picked up a second currency sign and for some grouped values in scaled annual statements. A subtotal must reconcile independently in multiple columns to support the latter. Rounded totals may fail this check. They never supply missing digits
- Resolve some border warnings beside long decimals or numbers with multiple thousands separators when repeated readings confirm the figure. Retain conflicting digits, signs, and ambiguous scales for review

Repaired tables and proposed number conversions still require confirmation. The reader uses the existing local models with no new setup or online inference.

## How we tested

We compared [2.6.1](https://github.com/gioguidi/LocalTable/tree/v2.6.1), [2.9](https://github.com/gioguidi/LocalTable/tree/f35d2fbff8a5ed631b752214b8c2bd01c1e1bcdf), and the frozen 3.10 build. Each reader used the same local model files, including the optional reader. The earlier runtimes matched the checksums from the [2.9 comparison](ACCURACY-2.9.md). We set the minimum release gain at eight percentage points over 2.6.1, with further gains over 2.9, improvement across sources, fewer unmarked errors, and no new erroneous automatic writes. The longer-term targets are 90% correct placement, 95% recovery anywhere, 96% correct dimensions, 80% of tables with all numbers and dimensions correct, at most 8% of correct numbers flagged, and at most five unmarked mistakes per 1,000 figures.

We reserved [160 fresh public tables](../Tests/PublicFilings/README.md#collection-32). No input image matched the hashes of the previous 4,250. Selection and transcription used the source documents without product readings. We froze the readers, images, references, and scoring procedure before running the first comparison. We rotated the reader order across groups, then reversed it within each group. A repeated scan measures stability and adds no independent observations. We retained failed reads. The paired intervals use 10,000 resamples of whole documents or original photographs. Bigger tables carry more weight. A few rows can move together when a heading changes.

**Scope.** The 64 paper scans are two excerpts per report from a single historical archive. One annotator transcribed these and checked printed arithmetic on every excerpt. Most reports date from 1970–1980, and 58 crops have two data columns. The 32 modern annual reports and 32 teaching examples are rendered PDF excerpts. Some of the teaching scenarios are related. Seventeen of the 32 photos have just two rows. A single receipt contributes 42 of the 83 receipt targets. There are no explicit percentage targets in the photos. These examples cannot establish an accuracy rate for all users or unseen document families.

**Scoring.** In Automatic mode the [scorer](../Tests/PublicFilings/independent.py) requires a numeric value in the exact printed position with the correct sign and percentage scale. Digits stored as text earn no credit. [Recovery anywhere](../Tests/PublicFilings/quality.py) matches repeated amounts only once per occurrence within that table. Correct dimensions require every row to have the expected width and the table to have the expected height. Whole-table accuracy also considers text, headings, and currency omissions. Cell warnings include red and orange. A layout or format warning can still prevent an unmarked number from being written. The benchmark simulates Excel insertion.

**Timing.** We measured the recognition call on a warmed Apple M1 Pro. The timer stops before sidebar replay, Excel number conversion, and workbook insertion. The production recognition deadline remains eight seconds.

**Reproduction.** Rebuild the [four groups](../Tests/PublicFilings/README.md#collection-32) from the pinned sources and verify the hashes. See the [paired comparison](../Tests/PublicFilings/compare.py) and [unmarked output check](../Tests/PublicFilings/readiness.py). The [primary scores](ACCURACY-3.10.csv) contain one row per table and build. Filter to a single build, then divide the sum of `placed` by the sum of `amounts`. For review burden divide `markedCorrect` by `placed`. The two fields `unmarkedWrong` and `unmarkedExtra` distinguish misplaced or incorrect numbers from additional numbers. The `cluster` column groups related pages. Keep these cases for regression tests and reserve new sources for future comparisons.

## Development and safety checks

These older inputs were deliberately selected because they illustrated known problems or prior simulated insertions. Their gains cannot predict the improvement on new documents.

| Development controls | 2.9 | 3.10 |
| --- | ---: | ---: |
| Correct positions on 30 targeted layouts and number formats | 247/539 | 490/539 |
| Unmarked mistakes at those positions | 107 | 0 |
| Correct positions on six border cases | 107/111 | 107/111 |
| Correct numbers flagged on those six tables | 52 | 44 |
| Correct positions on 63 earlier auto-insert cases | 797/806 | 797/806 |
| Simulated automatic insertions on those 63 cases | 61 | 60 |

The targeted repairs added 243 correct numbers with no lost positions, including 61 with cell warnings. None of the 36 targeted cases qualified for automatic insertion in either version.

The two versions produced the same output on the 60 shared automatic writes. Those writes contained no incorrect numeric values. Both substituted `x` for `×` in one label. For `textbook26-044`, the first 3.10 scan added four warnings and blocked an insertion. Replaying both archived readings through both versions reproduced the decision for each reading. In a separate retry both readers returned ten correct numbers and allowed the write. We kept the original results.

Both the standard and offline packages passed the same 889 Python, 177 JavaScript, and 18 Swift tests. A disposable workbook in Excel 16.118.1 verified numeric types, visible formatting, literal text, overwrite prevention, Undo, and protection for edited cells. This checks the write path with known inputs. It does not drive the ribbon or certify the registered Office.js transport.
