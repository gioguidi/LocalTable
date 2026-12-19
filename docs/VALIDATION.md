# LocalTable 2.2 validation

**Use the preview to check the whole table.** Version 2.2 placed 117 more numbers correctly than 2.1 across 150 fresh images. Most gains came from financial reports. Just 23 of 150 tables matched completely, including labels and headings. A correct number under the wrong year remains a serious risk.

[Rebuild and compare](../Tests/PublicFilings/README.md#version-22) · [Install](INSTALL.md) · [Earlier results](VALIDATION-2.1.md)

## Final test on 150 fresh images

Both readers saw identical pixels. The test used Automatic number mode, with PP-OCRv5 enabled on both versions. The final 2.2 build also had the financial layout model. Neither build received PDF text, workbook data, or reference answers.

| Source | Images | 2.1 correct numbers | 2.2 correct numbers | Whole tables, 2.1 → 2.2 |
| --- | ---: | ---: | ---: | ---: |
| [US reports from six issuers](../Tests/PublicFilings/filings22/README.md) | 50 | 389/752 (51.7%) | 489/752 (65.0%) | 4 → 8 |
| [Historical paper, 20 companies](../Tests/PublicFilings/scans22/README.md) | 40 | 50/287 (17.4%) | 67/287 (23.3%) | 0 → 0 |
| [TabRecSet photographs](../Tests/PublicFilings/photos22/README.md) | 30 | 295/389 (75.8%) | 295/389 (75.8%) | 5 → 5 |
| [OpenStax macroeconomics exercises](../Tests/PublicFilings/photos22/README.md) | 30 | 527/580 (90.9%) | 527/580 (90.9%) | 10 → 10 |
| **Total** | **150** | **1,261/2,008 (62.8%)** | **1,378/2,008 (68.6%)** | **19 → 23** |

The [fixed-position scorer](../Tests/PublicFilings/independent.py) requires a numeric Excel value at the printed coordinates, with its original sign, scale, and percentage flag. A number left as text earns no credit. A whole table also needs the right dimensions, headers, labels, currency marks, blanks, and dashes. Two photos had no usable output in either build. Both count in the totals.

| What happened | 2.1 | 2.2 |
| --- | ---: | ---: |
| Correct row and column counts | 86 | 99 |
| Correct dimensions and all amounts in place | 50 | 61 |
| Correct negative numbers | 88/131 | 96/131 |
| Wrong number at an expected position | 205 | 180 |
| Of those, without an orange OCR mark | 155 | 138 |
| Expected amount left as text / missing | 213 / 329 | 175 / 275 |
| Extra numeric entries outside the targets | 201 | 168 |
| Correct numbers marked orange | 448/1,261 | 466/1,378 |
| Simulated automatic inserts / incorrect | 1 / 0 | 1 / 0 |
| Median / 95th percentile / maximum seconds | 1.99 / 3.10 / 4.12 | 2.06 / 3.29 / 6.51 |

The count of correct figures with orange marks **increased by 18**. Their share fell from 35.5% to 33.8%. The replay counts orange OCR marks separately from other number warnings and the warning for the whole grid. A misplaced figure need not trigger an individual warning. The one automatic insert was a textbook example. One attempt cannot establish safety. Keep Auto-insert off for financial work.

The overall gain was **5.83 percentage points**. A paired bootstrap with 10,000 draws over 57 document or photo groups put the middle 95% of differences between +1.35 and +12.90 points. Grouping all photos together gave +1.39 to +14.56 points. These intervals describe variation in this selected mix. They cannot predict accuracy on an arbitrary scan. One textbook contributed 580 numbers. Photos were identified by sight and may share source material. The textbook shares authors and a publisher with an earlier book. The 40 historical scans have no explicit minus signs. Eight asterisk-marked decreases are text targets.

## How the model earned its place

[Microsoft Table Transformer Fin](../Tests/StructureModel/README.md) proposes row and column boundaries. Apple Vision supplies the initial text. The local crop readers can check disagreements. The model never generates replacement amounts. Both new repair paths require review.

We reran the same 2.2 reader with only the layout model removed. On the 50 fresh filings, placement fell from 489 to 389 correct amounts and complete tables from eight to four. The model added about 0.22 seconds to the median on that set. The model file is 115,844,179 bytes. The isolated worker used about 500 MiB of peak resident memory in a separate one-image check.

Across the 50 fresh and 57 earlier evaluation filings combined, enabling the model raised placement from 1,129 to 1,306 of 1,727, reduced wrong positions from 174 to 126, and increased the median from 1.88 to 2.25 seconds. This combined comparison includes previously inspected data.

On 150 earlier filing images, the general and financial Table Transformer variants got the dimensions right 138 and 147 times respectively. The previous reader got 102 right. Neither model reliably recovered paper layouts. A separate four-second on-device Apple Foundation Models pilot got both dimensions right on zero of 12 earlier crops, with one timeout. The previous reader got four right. This small pilot tested only grid dimensions.

## Why we used a second evaluation set

The first 250 additions comprised 100 development images and 150 reserved for evaluation. The first candidate improved on those 150 from 1,425 to 1,491 correct amounts out of 2,099, but completely correct tables fell from 23 to 22. One proposed row split displaced 24 correct numbers under a wrapped textbook heading. A separate rule treated a paper section heading as part of the next label. Review stopped both writes.

We restricted row-only repairs and froze the reader again. On those same 150 images, the revised build got 1,521 amounts and 24 whole tables right. It recovered the lost figures. Those are regression results. The final test above uses separate images, including 50 previously reserved filings. No new tuning followed that test. The 15 international examples in the earlier evaluation used English and US-style numbers. They do not demonstrate support for other locales.

Three additional dense [Federal Reserve tables](../Tests/PublicFilings/scans22/README.md) from one publication were a separate stress test. Both versions got **0 of 248 amounts** in the correct positions. One image produced no usable grid. Avoid importing an entire dense page as a single table.

## Regression checks

Across all 400 additions outside the Federal Reserve stress test, correct placement rose from 3,461 to 3,781 of 5,327 amounts. Whole tables rose from 58 to 66. Both builds would have inserted three tables automatically. No scored errors occurred in those three. The 400 include development examples and the first holdout, so use the final 150 for the main comparison.

The [41 familiar images](../Tests/PublicFilings/README.md) use reviewed maps of the earlier layouts. Both builds placed 1,074 of 1,074 mapped numbers correctly, marked 120 correct numbers orange, and matched 22 whole tables. The target of 60 or fewer unnecessary marks remains unmet. Both got all 344 amounts right on 18 additional development images.

On the **188 images introduced with 2.1**, comparing archived 2.1 output with a new 2.2 run, modern filings improved from 1,499 to 1,878 of 2,302 numbers. The 38 scanned pages improved from 172 to 242 of 580. Whole tables across the two groups rose from 32 to 46. Neither version would have inserted any of these 188 automatically.

For a separate [generated regression check](../Tests/FINANCIAL_BENCHMARK.md), we replayed the same saved OCR on 470 generated tables to isolate conversion and review logic. Wrong numeric values fell from nine to five and orange marks on correct numbers fell from 771 to 746. Write decisions were unchanged. All 191 simulated automatic inserts matched the scored references. Replayed text and repeated templates do not establish end-to-end reliability on new scans.

## Test conditions

- Apple M1 Pro, macOS 27.3, sequential recognition using the eight-second per-image budget. The reports include failed reads and fallback. Recognition times exclude preparation, number conversion, and writing to Excel. A separate Vision preparation call took about seven seconds on the final reader. A first use can take longer than a warm scan
- Inputs and references were frozen before scoring each new group. Public source pages and rendered crops were checked by software and AI assistants, without independent human sign-off. Digital filings were rendered as images. The photo and paper groups are separate from digital documents. No private screenshots were used
- [Pane replay](../Tests/PublicFilings/replay.cjs) exercised the write decision against a simulated Excel host. The [live Excel check](../Tests/ExcelSmoke/README.md) verified cell types, accounting and percentage formatting, overwrite protection, and Undo in Excel 16.118 through an automation adapter. It did not drive the ribbon or verify Office.js event delivery
- [Source manifests and rebuild steps](../Tests/PublicFilings/README.md#version-22) include 650 public images in total. Treat all published examples as regression cases for future work

The goals of 85% placement on modern filings, 65% on paper, 50% whole tables, and 25% safe automatic insertion were missed on the final set. Median recognition under three seconds, a maximum under eight seconds, and more than 450 public examples were achieved on the measurements above.
