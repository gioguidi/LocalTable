# LocalTable 2.4 validation

**Check the column headings and row alignment before inserting a scan.** On 150 new public tables, LocalTable 2.4 placed 68.0% of amounts in the correct cells, up from 63.8% in 2.3. Digital financial statements and textbook exercises improved. Photographs and historical scans scored the same in both versions.

## Independent test on 150 tables

We froze the reader, scoring rules, and input checksums before either version ran on these images. For each amount, the Excel number must match the reference cell, sign, and percentage scale. A correct amount saved as text fails this check. The totals give each amount equal weight.

| Public source | Tables | 2.3 placement | 2.4 placement | Whole tables, 2.3 → 2.4 |
| --- | ---: | ---: | ---: | ---: |
| [Digital annual reports and 10-Ks](../Tests/PublicFilings/filings24/README.md) | 50 | 615/953 (64.5%) | 708/953 (74.3%) | 12 → 13 |
| [Scans of printed reports](../Tests/PublicFilings/scans24/README.md) | 40 | 205/454 (45.2%) | 205/454 (45.2%) | 2 → 2 |
| [TabRecSet photos](../Tests/PublicFilings/photos24/README.md) | 30 | 434/657 (66.1%) | 434/657 (66.1%) | 2 → 2 |
| [OpenStax exercises](../Tests/PublicFilings/photos24/README.md) | 30 | 379/496 (76.4%) | 394/496 (79.4%) | 6 → 7 |
| **Total** | **150** | **1,633/2,560 (63.8%)** | **1,741/2,560 (68.0%)** | **22 → 24** |

The increase of **4.22 percentage points** exceeded the three-point goal. Six filings from four companies contributed 93 additional correct placements. Seven exercises from a single book contributed 15. The other 137 tables had the same number of correct amounts. No previously correct amount was lost.

In 10,000 paired resamples of the 64 documents and photo files, the 95% interval for the change was +1.12 to +8.06 points. Grouping all photographs together gave +1.20 to +9.79 points across 35 sources. Both intervals include improvements smaller than three points. These are selected excerpts with related layouts, so the size of the gain on a different collection remains uncertain.

| What reaches the preview | 2.3 | 2.4 |
| --- | ---: | ---: |
| Signed amounts recovered anywhere in the body | 2,078/2,560 (81.2%) | 2,136/2,560 (83.4%) |
| Correct dimensions | 107/150 | 113/150 |
| Dimensions and every amount correct | 58/150 | 66/150 |
| Negative amounts correct | 145/252 | 170/252 |
| Missing / text / wrong number | 303 / 306 / 318 | 271 / 260 / 288 |
| Extra numbers outside target positions | 159 | 138 |
| Correct numbers flagged | 602/1,633 (36.9%) | 608/1,741 (34.9%) |
| Wrong numbers without orange | 196 (76.6 per 1,000 targets) | 182 (71.1 per 1,000 targets) |
| Orange cells per table, including labels | 13.25 | 12.73 |
| Simulated automatic inserts / with any error | 5 / 1 | 5 / 1 |
| Median / 95th percentile / max seconds | 2.04 / 3.26 / 4.55 | 1.93 / 3.41 / 4.41 |

### Why a correct number still needs checking

On the 40 new paper scans, both readers recovered 383 of 454 signed amounts somewhere in the body. Only 205 were in the exact reference cell. A wrapped heading or an extra row can shift many amounts at once. Repeated values count once per matched occurrence. Position-independent recovery cannot tell which year or account a number belongs to.

We also checked whether unique labels, headings, and values agreed, allowing a shifted position. This matched 841 targets in 2.4 and 787 in 2.3. Only 941 of 2,560 targets in 2.4 had unambiguous matching labels and headings. This diagnostic cannot resolve many spanning captions, abbreviations, or repeated labels.

Of the 182 wrong amounts without an orange mark in 2.4, **179 appeared on tables with incorrect dimensions**. A layout warning can still block the table. An orange mark concerns an individual reading. Counts exclude separate number-format highlights. Six correct amounts lost their flags and 12 newly correct amounts had flags. No new wrong numeric position appeared without a flag. The 20% target for correct numbers flagged and the limit of 40 unmarked wrong amounts per 1,000 were both missed on this sample.

**Auto-insert is off by default.** With it enabled in the simulation, both versions proposed identical writes. All 95 numeric amounts in those five tables matched. One column heading contained an extra vertical line before “Hilton prices in dollars.” That is a whole-table failure in both versions. Five attempts are too few to establish that automatic insertion is reliable.

## Regression check on 165 earlier tables

These examples helped develop the repairs. We compared the stored 2.3 outputs with a fresh 2.4 run on identical pixels. The first 2.3 run included one unreadable photo. Its retry in 2.4 recovered ten amounts, so part of the difference could be normal run-to-run variation.

| Source | Tables | 2.3 placement | 2.4 placement | Goal |
| --- | ---: | ---: | ---: | ---: |
| [Digital filings](../Tests/PublicFilings/filings23/README.md) | 55 | 690/969 (71.2%) | 817/969 (84.3%) | 80% |
| [Paper scans](../Tests/PublicFilings/scans23/README.md) | 40 | 268/455 (58.9%) | 332/455 (73.0%) | 70% |
| [Photos](../Tests/PublicFilings/photos23/README.md) | 30 | 218/316 (69.0%) | 230/316 (72.8%) | 75% |
| [Textbooks](../Tests/PublicFilings/photos23/README.md) | 40 | 666/729 (91.4%) | 681/729 (93.4%) | 95% |
| **Total** | **165** | **1,842/2,469 (74.6%)** | **2,060/2,469 (83.4%)** | **80%** |

Twenty-eight tables improved. One lost two correctly placed amounts, which became text in an EOG Resources tax schedule. Four Lam Research excerpts contributed 76 of the 218 net gains. Separating dates printed above year labels moved entire rows into the expected positions. On the paper scans, both versions found the same 438 of 455 signed amounts somewhere in the table. All 64 net gains there were in placement.

| Measure | 2.3 | 2.4 | Goal |
| --- | ---: | ---: | ---: |
| Correct dimensions | 129/165 | 145/165 (87.9%) | 87% |
| Dimensions and every amount correct | 75/165 | 95/165 (57.6%) | 55% |
| Whole table correct | 31/165 | 38/165 (23.0%) | 25% |
| Negative amounts correct | 129/191 | 143/191 | |
| Missing / text / wrong number | 228 / 193 / 206 | 138 / 164 / 107 | |
| Extra numbers outside target positions | 145 | 86 | |
| Correct numbers flagged | 531/1,842 (28.8%) | 535/2,060 (26.0%) | ≤20% |
| Wrong numbers without orange per 1,000 targets | 64.0 | 33.2 | ≤40 |
| Orange cells per table, including labels | 8.64 | 8.44 | |
| Simulated automatic inserts / with errors | 2 / 0 | 2 / 0 | 0 errors |
| Median / 95th percentile / max seconds | 2.00 / 3.20 / 4.95 | 1.84 / 2.94 / 3.66 | Median ≤3.5, max ≤9 |

The share of correct numbers flagged fell, but the count rose by four. Among amounts correct in both runs, 62 lost a flag and six gained one. Another 60 newly correct amounts had flags. Of 82 remaining wrong numeric values with no orange mark, 76 occurred on tables with incorrect dimensions. No previously flagged wrong number lost its mark while staying wrong.

Replaying the warning change alone on the archived 2.3 readings reduced correct flags from 531 to 485. This isolates the effect of checking whether another row shows the same vertical border. It changed no numbers or automatic decisions. In the end-to-end run, the new reader also changed the grid and which amounts were recovered.

## How we tested

- We separated [300 additional public tables](../Tests/PublicFilings/README.md#version-24) into 100 development examples, 150 independent tests, and 50 unused reserve cases. The PNG hashes differ from all 1,430 earlier images checked. No private screenshots or generated cases contributed to these scores
- The development score rose from 1,103 to 1,120 of 1,609 amounts. Both versions matched 12 entire tables. One of two simulated inserts in each version lacked a final blank reference row. All nine numeric targets on it matched. We kept the original reference and counted that layout failure
- The new financial test uses 13 issuers and the historical test uses 20 other companies. All 30 test exercises come from one book. TabRecSet capture methods were inferred visually, and some photographs may share a publication. The samples favor legible English tables and US number formats. Performance on full pages, phone photos, or other languages may differ
- The readers received identical image pixels. Reference labels, source PDF text, and test answers were unavailable to them. Both versions used Automatic number conversion, the local PP-OCRv5 reader, and the same financial Table Transformer model. Whole matches also require headings, labels, other text, blank cells, and printed dollar signs. We kept read failures in the scores
- Timings cover sequential recognition on an Apple M1 Pro running macOS 27.3 after warm-up. They exclude first-use preparation, conversion, and Excel writes. A build overlapped part of the earlier-table rerun. The independent comparison ran separately. Small differences in timing can reflect background work. A cold start can take much longer
- A separate disposable workbook test in Excel 16.118 verified numeric and percentage formats, leading zeros, formula-like text, overwrite protection, Undo, and preservation of user edits. This exercises the Excel write path with a test adapter. The hundreds of recognition comparisons used a simulated workbook

See the [reproduction instructions](../Tests/PublicFilings/README.md#version-24), [2.3 validation](VALIDATION-2.3.md), and [2.2 validation](VALIDATION-2.2.md).
