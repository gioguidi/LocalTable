# LocalTable 2.10 evaluation

**Keep 2.6.1 as the supported release.** The 2.10 candidate did not establish an improvement over 2.9. It gained 5.70 percentage points over 2.6.1 on 160 new tables. After revision it gained 2.00 points over 2.6.1 on [80 additional tables](#second-comparison). Neither reached the minimum of eight points. The review burden also increased on the second sample.

The [first build](https://github.com/gioguidi/LocalTable/tree/8c196f0e6d440d845d3a271c7ff29cb1c9998549) and the revision used different evaluation samples. Compare readers within each sample. Repeats measure stability and add no new tables. The [displacement analysis](#where-the-missing-figures-went) describes what went wrong when the digits were present.

The candidate version was corrected to 2.10.0 after testing. The archived builds retain their original labels. The exported scores differ only in the candidate name.

## First comparison

The first pass covered 2,332 printed amounts in 160 tables from 108 source documents or photographs. See [the score for each table](ACCURACY-2.10.csv).

| Measure | 2.6.1 | 2.9 | 2.10 |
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

| Source and number of tables | 2.6.1 | 2.9 | 2.10 |
| --- | ---: | ---: | ---: |
| 32 digital annual reports | 484/647 | 516/647 | 516/647 |
| 64 scans of printed reports | 407/872 | 497/872 | 499/872 |
| 24 table photographs | 113/232 | 113/232 | 113/232 |
| 8 receipts | 14/83 | 26/83 | 26/83 |
| 32 teaching examples | 365/498 | 365/498 | 362/498 |

The paired gain over 2.6.1 was **5.70 percentage points** (95% interval +2.36 to +9.98). Removing the largest contributor reduced it to 4.52 points. Excluding paper scans left 2.81 points. Against 2.9 the difference was **−0.04 points** (−0.39 to +0.24). Comparing these builds on the same images matters. Rates from [the previous study](ACCURACY-2.9.md) reflect a different mix of documents.

**Layout matters more than isolated digit errors in this sample.** On the 111 tables with the right dimensions, 2.10 placed 1,479 of 1,669 numbers correctly. On the other 49, it placed 37 of 663. Those 49 accounted for 120 of 129 unmarked wrong figures at target positions. These groups depend on the result, so their difference cannot predict how many digits a layout repair would recover.

Compared with 2.6.1, the first 2.10 pass gained 140 correct positions and lost seven. Six mistakes without a cell warning were new. Compared with 2.9, the restored heading on `630613-assets` put two more amounts in place, but two new positions had unmarked mistakes. Later rows were still joined. A trailing currency sign on `vfc-p095` produced an extra number in a shifted grid. Both tables still needed review. A fallback read of `textbook32-026` lost three correct amounts. All images produced output.

The simulated 2.6.1 insertion on `textbook32-015` left out the final figure. The only automatic insertion in each candidate, `textbook32-012`, passed the full check. One successful table gives little evidence about unattended use. Leave auto-insert off for financial statements and photos.

### Stability check

On the [reverse-order repeat](ACCURACY-2.10-repeat.csv), 2.10 placed 1,509 numbers (64.7%), 2.9 placed 1,507 (64.6%), and 2.6.1 placed 1,386 (59.4%). Against 2.6.1 the paired difference was +5.27 points (95% interval +1.81 to +9.67). Against 2.9 it was +0.09 points (−1.20 to +1.33). The 2.10 median was 1.72 seconds, the 95th percentile was 3.42 seconds, and the longest scan took 5.40 seconds.

Exactly four table and reader combinations changed counts between passes. In each, one pass used fallback recognition. On 2.10, the teaching example recovered three numbers while `633228-funds` lost ten. On 2.9, `637478-income` lost ten, and on 2.6.1, `635816-funds` gained three. Both runs left 129 wrong numbers without cell warnings on 2.10. The insertion counts were unchanged.

## Changes in the first build

- Keep the right year above each column when two sets of figures share the same years. Check the original table and positioned words before restoring a title or a line of units
- Reconnect a heading that the reader separated from a block of amounts. Require aligned years, matching printed rows, a small gap, and consistent column positions
- Combine a date split over several lines when a reporting period and the individual column positions support it. Keep shared captions separate
- Offer Excel numbers for some dollar amounts that picked up a second currency sign and for some grouped values in scaled annual statements. A subtotal must reconcile independently in multiple columns to support the latter. Rounded totals may fail this check. They never supply missing digits
- Resolve some border warnings beside long decimals or numbers with multiple thousands separators when repeated readings confirm the figure. Retain conflicting digits, signs, and ambiguous scales for review

Repaired tables and proposed number conversions still require confirmation. The reader uses the existing local models with no new setup or online inference.

## How we tested the first build

We compared [2.6.1](https://github.com/gioguidi/LocalTable/tree/v2.6.1), [2.9](https://github.com/gioguidi/LocalTable/tree/f35d2fbff8a5ed631b752214b8c2bd01c1e1bcdf), and the frozen 2.10 build. Each reader used the same local model files, including the optional reader. The earlier runtimes matched the checksums from the [2.9 comparison](ACCURACY-2.9.md). We set the minimum release gain at eight percentage points over 2.6.1, with further gains over 2.9, improvement across sources, fewer unmarked errors, and no new erroneous automatic writes. The longer-term targets are 90% correct placement, 95% recovery anywhere, 96% correct dimensions, 80% of tables with all numbers and dimensions correct, at most 8% of correct numbers flagged, and at most five unmarked mistakes per 1,000 figures.

We reserved [160 fresh public tables](../Tests/PublicFilings/README.md#collection-32). No input image matched the hashes of the previous 4,250. Selection and transcription used the source documents without product readings. We froze the readers, images, references, and scoring procedure before running the first comparison. We rotated the reader order across groups, then reversed it within each group. A repeated scan measures stability and adds no independent observations. We retained failed reads. The paired intervals use 10,000 resamples of whole documents or original photographs. Bigger tables carry more weight. A few rows can move together when a heading changes.

**Scope.** The 64 paper scans are two excerpts per report from a single historical archive. One annotator transcribed these and checked printed arithmetic on every excerpt. Most reports date from 1970–1980, and 58 crops have two data columns. The 32 modern annual reports and 32 teaching examples are rendered PDF excerpts. Some of the teaching scenarios are related. Seventeen of the 32 photos have just two rows. A single receipt contributes 42 of the 83 receipt targets. There are no explicit percentage targets in the photos. These examples cannot establish an accuracy rate for all users or unseen document families.

**Scoring.** In Automatic mode the [scorer](../Tests/PublicFilings/independent.py) requires a numeric value in the exact printed position with the correct sign and percentage scale. Digits stored as text earn no credit. [Recovery anywhere](../Tests/PublicFilings/quality.py) matches repeated amounts only once per occurrence within that table. Correct dimensions require every row to have the expected width and the table to have the expected height. Whole-table accuracy also considers text, headings, and currency omissions. Cell warnings include red and orange. A layout or format warning can still prevent an unmarked number from being written. The benchmark simulates Excel insertion.

**Timing.** We measured the recognition call on a warmed Apple M1 Pro. The timer stops before sidebar replay, Excel number conversion, and workbook insertion. The production recognition deadline remains eight seconds.

**Reproduction.** Rebuild the [four groups](../Tests/PublicFilings/README.md#collection-32) from the pinned sources and verify the hashes. See the [paired comparison](../Tests/PublicFilings/compare.py) and [unmarked output check](../Tests/PublicFilings/readiness.py). The [primary scores](ACCURACY-2.10.csv) contain one row per table and build. Filter to a single build, then divide the sum of `placed` by the sum of `amounts`. For review burden divide `markedCorrect` by `placed`. The two fields `unmarkedWrong` and `unmarkedExtra` distinguish misplaced or incorrect numbers from additional numbers. The `cluster` column groups related pages. Keep these cases for regression tests and reserve new sources for future comparisons.

## Development and safety checks for the first build

These older inputs were deliberately selected because they illustrated known problems or prior simulated insertions. Their gains cannot predict the improvement on new documents.

| Development controls | 2.9 | 2.10 |
| --- | ---: | ---: |
| Correct positions on 30 targeted layouts and number formats | 247/539 | 490/539 |
| Unmarked mistakes at those positions | 107 | 0 |
| Correct positions on six border cases | 107/111 | 107/111 |
| Correct numbers flagged on those six tables | 52 | 44 |
| Correct positions on 63 earlier auto-insert cases | 797/806 | 797/806 |
| Simulated automatic insertions on those 63 cases | 61 | 60 |

The targeted repairs added 243 correct numbers with no lost positions, including 61 with cell warnings. None of the 36 targeted cases qualified for automatic insertion in either version.

The two versions produced the same output on the 60 shared automatic writes. Those writes contained no incorrect numeric values. Both substituted `x` for `×` in one label. For `textbook26-044`, the first 2.10 scan added four warnings and blocked an insertion. Replaying both archived readings through both versions reproduced the decision for each reading. In a separate retry both readers returned ten correct numbers and allowed the write. We kept the original results.

Both the standard and offline packages passed the same 889 Python, 177 JavaScript, and 18 Swift tests. A disposable workbook in Excel 16.118.1 verified numeric types, visible formatting, literal text, overwrite prevention, Undo, and protection for edited cells. This checks the write path with known inputs. It does not drive the ribbon or certify the registered Office.js transport.

## Second comparison

We kept the first comparison above and reserved [80 more public tables](../Tests/PublicFilings/README.md#collection-33) for one revision. That revision used only older examples for development. It keeps the following checks on the Mac.

- If a section label and its first amount share a row, check that two indented items align with the printed amounts and that the heading has no amount alongside it. Leave competing interpretations alone
- Decline to join separated headings across a change in currency, units, or scale
- Propose numeric values for some columns of annual counts, quantities at different dollar prices, and amounts under separate financial headings. Each proposal still requires confirmation
- Check proposed numbers against subtotals using the original printed precision. Previously, a second dollar sign could hide a mismatch. For example, when a repaired amount is $900 and costs are $200, the preview now warns if the statement reports a gross profit of $600

The same model files, mode, scoring scripts, and reader rotation apply. None of the 80 new images matched the previous 4,410 hashes. There are 55 document or photo groups. The 32 scans come from 16 further annual reports in the same archive. The other excerpts cover 16 digital reports, 12 table photographs, four receipts, and 16 teaching examples from seven PDFs. Only 11 targets in the photographs are percentages, and only one teaching example contains negatives. Repeated layouts and related scenarios limit the reach of this comparison. Keep the two samples separate.

### Results on the additional 80 tables

**The revision tied 2.9 on every table for correct positions.** The paired difference from 2.6.1 was +2.00 percentage points (95% interval −2.16 to +7.17). Removing the largest positive source reduced it to +0.20 points. [Per-table scores](ACCURACY-2.10-replication.csv) include both comparison versions.

| First pass | 2.6.1 | 2.9 | Revised 2.10 |
| --- | ---: | ---: | ---: |
| Correct cell, out of 1,001 | 579 (57.8%) | 599 (59.8%) | 599 (59.8%) |
| Number recovered somewhere in the body | 805 (80.4%) | 817 (81.6%) | 817 (81.6%) |
| Negative amounts in the right cell, out of 57 | 26 | 31 | 31 |
| Wrong number at a target | 144 | 133 | 133 |
| Of those, no cell warning | 98 | 95 | 95 |
| Text at target | 79 | 76 | 76 |
| Missing target | 199 | 193 | 193 |
| Additional numbers outside targets | 86 | 89 | 89 |
| Of those, no cell warning | 66 | 69 | 69 |
| Correct share of unmarked numbers including extras | 72.3% | 72.2% | 72.2% |
| Correct numbers with a cell warning | 151 (26.1%) | 174 (29.0%) | 174 (29.0%) |
| Tables with correct dimensions | 50 | 50 | 50 |
| Tables with correct dimensions and every amount in place | 33 | 34 | 34 |
| Tables passing the full check including text | 11 | 12 | 12 |
| Simulated automatic insertions | 1 | 1 | 1 |
| Of those, failed the full check | 0 | 0 | 0 |
| Median recognition time | 1.57 s | 1.58 s | 1.60 s |
| 95th percentile | 2.89 s | 2.85 s | 2.91 s |
| Longest recognition time | 3.60 s | 3.29 s | 3.45 s |

| Source | 2.6.1 | 2.9 | Revised 2.10 |
| --- | ---: | ---: | ---: |
| Digital reports | 168/206 | 186/206 | 186/206 |
| Scans of printed reports | 155/434 | 153/434 | 153/434 |
| Table photographs | 46/97 | 46/97 | 46/97 |
| Receipts | 0/23 | 4/23 | 4/23 |
| Teaching examples | 210/241 | 210/241 | 210/241 |

The revised reader gained 33 correct positions over 2.6.1 and lost 13. Only four images changed their correct counts. One digital report accounted for 18 of the 20 net gains. One paper scan, `636957-income`, lost 13 correct positions and gained two. It accounted for ten of the 11 newly unmarked wrong figures. Correct numbers acquired ten new warnings at unchanged positions. The only simulated automatic write, `textbook33-012`, passed the full check. There were no failed reads or fallbacks in this pass.

Across the 30 tables with incorrect dimensions, only 32 of 385 numbers were in place. These tables accounted for 92 of the 95 unmarked mistakes at expected positions. Counting unmarked extra numbers as well left both the release and the revision with 164 unmarked errors. The review burden increased and the candidate did not meet the release criteria.

### Second stability check

On the [reverse-order repeat](ACCURACY-2.10-replication-repeat.csv), 2.10 and 2.9 each retained 599 correct positions. The release improved to 590 after gaining 11 positions on `639937-assets`. The gain over 2.6.1 narrowed to 0.90 percentage points (95% interval −3.91 to +6.33). The revised reader marked one additional incorrect number on `637288-income`, leaving 94 unmarked at expected positions. Its median, 95th percentile, and maximum rose to 2.04, 3.90, and 7.67 seconds. There were no failed reads, fallbacks, or new automatic writes.

### Revised development checks

The revised build retained the results on the 30 targeted layouts and six border cases. Across the 63 earlier automatic insertion cases, the revision made exactly the same 61 simulated writes as 2.9, with identical values and formats, including the existing label difference.

We separately selected 13 older tables that illustrated the additional changes. On seven scans the revised reader placed 91 of 92 amounts, up from four in the first 2.10 build. On six teaching examples it placed 107 of 119, up from 39. In total it gained 155 positions, lost none, and introduced no new wrong numbers. Cell warnings remained on 45 of the gains, and one previously correct figure acquired a warning. None of these 13 tables qualified for automatic insertion in either build. This targeted test is useful for detecting regressions. It cannot establish how often these layouts occur.

The standard and offline builds each passed 925 Python tests, 177 JavaScript tests, and 18 Swift tests. The Python count includes four tests of the displacement diagnostic added after scoring. It runs separately from recognition and leaves the scores unchanged.

## Where the missing figures went

After scoring, we used a separate [diagnostic](../Tests/PublicFilings/offsets.py) to locate numbers that appeared elsewhere. It compares signed Excel numbers and percentage scale within each table body. When an amount occurs more than once in either grid, the diagnostic counts the remaining matches as ambiguous. A missing value may still be visible as text. This analysis uses the answer key and cannot be used to move values in a real import.

| Printed targets, first pass | First 2.10 on 160 tables | Revised 2.10 on 80 tables |
| --- | ---: | ---: |
| Correct | 1,516 | 599 |
| Missing as a matching Excel number | 488 | 184 |
| Same column, one row away | 157 | 89 |
| Same column, two or more rows away | 71 | 75 |
| Same row, wrong column | 41 | 14 |
| Both row and column differ | 43 | 34 |
| Repeated value, displacement unclear | 16 | 6 |
| Total | 2,332 | 1,001 |

The largest identifiable placement problem in both samples was a vertical shift. In particular, paper scans accounted for 151 of the 164 same-column displacements on the second sample. Future work should test whether an independent count of printed lines can distinguish section titles and wrapped labels from rows of amounts. A coincidental numeric match can also look like a shift. These counts do not estimate a possible gain.
