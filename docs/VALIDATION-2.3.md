# LocalTable 2.3 validation

**Check the headings and column alignment before inserting.** LocalTable 2.3 recovered more numbers in these tests. A correct transcription can still land under the wrong heading, and that kind of mistake often has no orange cell warning.

## Independent check on 50 new financial tables

After the first test prompted a fix, we froze the revised reader and tested it on [five excerpts from each of ten other companies](../Tests/PublicFilings/filings23/README.md#replication-sample). Both versions received the same image pixels. Neither received the PDF text or reference answers.

| Result | 2.2 | 2.3 |
| --- | ---: | ---: |
| Correct numeric values in the right cells | 774/1,020 (75.9%) | 792/1,020 (77.6%) |
| Correct amounts with an orange flag | 96/774 (12.4%) | 106/792 (13.4%) |
| Wrong numbers without an orange flag | 45 | 45 |
| Right dimensions and all amounts correct | 25/50 | 25/50 |
| Whole tables correct | 4/50 | 4/50 |
| Median / 95th percentile / maximum | 2.21 / 3.34 / 3.65 s | 2.01 / 3.67 / 4.54 s |

All 18 additional correct amounts came from one Xcel Energy schedule. The estimated improvement was 1.76 percentage points, with a paired 95% bootstrap interval of 0 to 5.24 points across issuers. This gives limited evidence of an improvement across different companies. Neither version attempted an automatic insert.

Seven of the newly recovered amounts had an orange flag. Among previously correct amounts, four gained a flag and one lost a flag. The new warning rule alone changed no flags here. In both builds, all 45 wrong numbers without orange were on tables with incorrect dimensions.

## Mixed sample of 165 tables

The first candidate scored 1,824 of 2,469 amounts. It treated hanging indents as extra rows on a filing and lost 18 correct values. Eleven wrong positions on that schedule had no orange mark. The table still required review. We changed the rule to require a printed section heading ending in a colon on that line. **The following rerun is a regression test.** The filing that triggered the change remains in the totals.

| Source | Images | 2.2 correct numbers | 2.3 correct numbers | Whole tables, 2.2 → 2.3 |
| --- | ---: | ---: | ---: | ---: |
| [Digital filings](../Tests/PublicFilings/filings23/README.md) | 55 | 678/969 (70.0%) | 690/969 (71.2%) | 9 → 10 |
| [Scans of printed reports](../Tests/PublicFilings/scans23/README.md) | 40 | 262/455 (57.6%) | 268/455 (58.9%) | 4 → 4 |
| [TabRecSet photos](../Tests/PublicFilings/photos23/README.md) | 30 | 218/316 (69.0%) | 218/316 (69.0%) | 2 → 2 |
| [OpenStax statistics tables](../Tests/PublicFilings/photos23/README.md) | 40 | 644/729 (88.3%) | 666/729 (91.4%) | 13 → 15 |
| **Total** | **165** | **1,802/2,469 (73.0%)** | **1,842/2,469 (74.6%)** | **28 → 31** |

Ten tables improved on numeric placement. No previously correct amount was lost. The gain was 1.62 percentage points, with a paired 95% bootstrap interval of 0 to 3.03 points when grouping by source. The interval describes this sample and cannot remove the effect of reusing a test case. Both versions failed to read one photo. We included it in the totals.

| Measure | 2.2 | 2.3 |
| --- | ---: | ---: |
| Correct dimensions | 128/165 | 129/165 |
| Right dimensions and all amounts correct | 69/165 | 75/165 |
| Negative amounts correct | 129/191 | 129/191 |
| Missing / returned as text / wrong numeric value | 231 / 227 / 209 | 228 / 193 / 206 |
| Extra numbers outside target positions | 148 | 145 |
| Correct numbers flagged | 545/1,802 (30.2%) | 531/1,842 (28.8%) |
| Wrong numbers without orange, per 1,000 targets | 64.8 | 64.0 |
| Orange cells per image, including labels | 8.95 | 8.64 |
| Automatic attempts / attempts with errors | 2 / 0 | 2 / 0 |
| Median / 95th percentile / maximum | 2.39 / 4.67 / 7.61 s | 2.00 / 3.20 / 4.95 s |

The revised reader fell short of our goals of 75% placement, 25% whole tables, at most 20% of correct amounts flagged, and at most 50 wrong numbers without orange per 1,000 targets. It met the goals of 75% correct dimensions and median recognition under 3.5 seconds. Only two tables qualified for automatic insertion, so there is little evidence about the error rate of automatic writes.

## What the orange flags mean

Orange marks a cell for review. A correct number under an incorrect heading can still require review. We measure unnecessary warnings by counting flags on amounts that match their printed positions, signs, and percentage scales. This measure cannot tell whether an entire table is trustworthy.

With OCR and conversion held fixed, the updated policy cleared **47 orange flags** on correct amounts, including 30 in the textbook, ten in photos, and seven in filings. It cleared no incorrect amounts or automatic insertion blocks in this replay. In the full comparison, 31 newly recovered amounts and two previously correct amounts gained a flag. That left **14 fewer flags on correct amounts** overall.

One reason to keep the other checks is the warning about retaining a number in a numeric column. On the mixed sample, the recorded decision mentioned this reason for 139 correct numbers, 20 wrong ones, and ten other outputs at numeric targets. Clearing that entire category could hide real errors.

The 2.3 reader returned 206 wrong numbers at target positions. Of those, 158 had no orange flag, including 152 on tables with incorrect dimensions. Neither the mixed rerun nor the additional filings introduced a newly unmarked wrong position. Missing amounts, text, and extra numbers are counted separately. Layout or formatting warnings can still block an insert.

## Why the scores differ

The [fixed-position scorer](../Tests/PublicFilings/independent.py) requires a number in the original row and column, with the correct sign and percentage scale. A number stored as text earns no credit. A complete table also needs the right dimensions. The whole-table check adds headings, row labels, dollar signs, blanks, dashes, and other text.

Ignoring position, version 2.3 recovered 2,176 of 2,469 amounts (88.1%) in the table body. We match repeated amounts only as many times as they appear in both grids. This score can credit a number in the wrong year. On paper scans it was 438/455 (96.3%), compared with 268/455 (58.9%) in the right cell.

Explicit labels matched uniquely for 1,085 of 2,469 target positions. For 966 of those, the returned amount also matched at the intersection.

The [label comparison](../Tests/PublicFilings/quality.py) is a limited check. A blank cell below a spanning heading does not preserve the meaning of its parent. Split tables, ambiguous labels, and missing headings can prevent a match. We keep the whole set of numeric targets in the denominator.

## How we tested

- We compared the released 2.2 reader with the 2.3 code using Automatic number mode, PP-OCRv5, and the financial Table Transformer on both sides. All recognition ran locally. We included failures, kept references fixed, and checked image hashes. No personal screenshots or generated tables contributed to these scores
- [Rebuild and comparison instructions](../Tests/PublicFilings/README.md#version-23) cover all 310 public images. We kept the 95 development cases separate from the 165 mixed examples and 50 additional filings. Correct placements on the 95 development images rose from 1,114 to 1,138 of 1,548. Both versions produced 21 whole matches, three failed reads, and three correct automatic attempts on that set.
- The images are selected English-language excerpts. The [paper scans](../Tests/PublicFilings/scans23/README.md) are short, upright schedules from 1964–1996. The [photos and exercises](../Tests/PublicFilings/photos23/README.md) favor legible tables. Camera and photographer identities are unavailable. The 40 test exercises share a single book. Several pages from the same report can fail for the same reason
- Times cover sequential recognition after warm-up on an Apple M1 Pro running macOS 27.3. They exclude initial preparation, number conversion, and Excel writes. We kept the eight-second recognition budget. A separate cold preparation attempt failed and a retry took nearly three minutes. Background work varied between runs, so small timing differences do not demonstrate a speedup
- Automatic inserts are simulated by the pane test harness. A separate disposable workbook in Excel 16.118 verified the write path for grouped numbers, negative amounts, percentages, leading zeros, and formula-like text, plus Undo and protection of edited cells

Earlier releases used different images. Compare each version on the same inputs. See [2.2 validation](VALIDATION-2.2.md) and [2.1 validation](VALIDATION-2.1.md).
