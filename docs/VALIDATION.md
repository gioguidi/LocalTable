# LocalTable 2.1 validation

**Review financial statements before inserting.** Across 188 new public images, 2.1 placed 1,671 of 2,882 amounts correctly (58.0%), up from 1,557 (54.0%) in 2.0.2. Only 32 complete tables matched, up from 29. All 188 needed review. Headings, units, and row placement still matter even when the individual figures look right.

[How to reproduce](DEVELOPMENT.md#benchmark) · [Filing sources](../Tests/PublicFilings/expansion/README.md) · [Original scans](../Tests/PublicFilings/archival/README.md) · [Earlier results](VALIDATION-2.0.md)

## First comparison on 172 public images

These results use the same images, fixed coordinates, and Automatic number conversion in both builds. The [scorer](../Tests/PublicFilings/independent.py) requires a numeric Excel value with the right sign, scale, and percentage flag in its printed row and column. A number preserved as text gets no credit. A complete table also needs the right dimensions, headers, labels, blanks, dashes, and required currency marks.

| Measure on 172 images | 2.0.2 | 2.1.0 |
| --- | ---: | ---: |
| Correct amounts at fixed positions | 1,468 / 2,528 | 1,582 / 2,528 |
| Wrong numbers at those positions | 258 | 243 |
| Text in place of a number | 410 | 348 |
| Missing amounts | 392 | 355 |
| Correct amounts marked orange | 387 | 374 |
| Wrong grid dimensions | 67 | 64 |
| All amounts and dimensions correct | 62 | 66 |
| Complete reference tables | 28 | 31 |
| Simulated automatic inserts | 14 | 0 |
| Automatic inserts with wrong amounts or positions | 2 | 0 |
| Median / slowest recognition, seconds | 1.65 / 3.11 | 1.63 / 3.60 |

**Check the whole grid, including cells without orange marks.** A follow-up count found an orange mark on only 67 of 243 wrong numeric positions in 2.1 (12 of 52 on paper). The readers can agree on a digit while placing it under the wrong year. The table-level review still stopped insertion.

On 2.0.2, 14 automatic inserts wrote 201 numeric body cells. Two of those tables accounted for 31 incorrect positions. Four tables had at least one error of any kind. In 2.1 a reconstructed grid must pass the independent alignment check before automatic insertion. **No automatic writes were attempted on these examples in 2.1**, so the error rate for automated financial imports remains unknown. The safer rule also withheld ten previously correct tables.

| Source | Correct amounts in 2.0.2 | Correct amounts in 2.1 | Complete tables in 2.1 |
| --- | ---: | ---: | ---: |
| 120 modern filing excerpts | 1,088 / 1,839 | 1,144 / 1,839 | 22 / 120 |
| 30 excerpts from three separate issuers | 307 / 463 | 355 / 463 | 9 / 30 |
| 22 historical paper scans | 73 / 226 | 83 / 226 | 0 / 22 |

The modern excerpts come from 15 fiscal 2024 reports. They are rasterized images of digitally typeset tables. Native PDF text was used to build and cross-check references, never to read the images. Their combined 2.1 result was **1,499 / 2,302 (65.1%)**. Tables with clean, recoverable PDF text are easier to select, which limits the comparison.

The paper scans come from 11 other companies. They contain 226 positive figures and five dashes. This subset cannot establish accuracy for losses or other negative amounts. On 16 of the 22 images, the grid dimensions were wrong. The 2.1 result was **83 / 226 (36.7%)**.

The images and references were locked and rebuilt before candidate scoring. An aggregate review of the earlier build's automatic writes informed the stricter layout rule. Treat that safety comparison as a regression check. The references were prepared and checked by software and AI assistants without independent human sign-off. Observations from the same company can share formatting and errors. This is a sample of table crops, not an estimate for all documents.

## Additional scanned annual reports

After freezing the reader, we added [16 income and cash flow excerpts from eight more companies](../Tests/PublicFilings/archival/README.md#income-and-cash-flows). We locked the crops, references, and checksums before reading them. These scans include irregular columns and negative amounts. The scorer counts two printed `(.6)` entries as text under the original scoring convention.

| Measure on 16 scans | 2.0.2 with third reader | 2.1 default | 2.1 with third reader |
| --- | ---: | ---: | ---: |
| Correct amounts in place | 89 / 354 | 89 / 354 | 89 / 354 |
| Of which correct negatives | 16 / 91 | 16 / 91 | 16 / 91 |
| Wrong numbers in place | 103 | 103 | 103 |
| Correct amounts marked orange | 22 | 19 | 19 |
| Wrong dimensions | 13 | 13 | 13 |
| Complete tables | 1 | 1 | 1 |
| Simulated automatic inserts | 0 | 0 | 0 |
| Median / slowest recognition, seconds | 1.94 / 3.36 | 1.44 / 3.34 | 1.89 / 3.36 |

The third reader took longer here and did not improve placement. In each run, only 27 of 103 incorrect numeric positions were marked orange. Another 36 amounts came back as text and 126 were missing. Across both paper sets, 2.1 with the third reader placed **172 of 580 amounts (29.7%)** correctly, up from 162 (27.9%). Only one of the 38 paper tables matched completely. Neither set represents camera photos or arbitrary scans.

## Previously seen public examples

The [18 formerly independent examples](../Tests/PublicFilings/independent/README.md) helped develop annual statement reconstruction. They now test regressions. The modern images went from 117 to 248 correct amounts out of 248, and the scans from 25 to 96 out of 96. Complete tables rose from 1 to 12 out of 18. Remaining discrepancies include dates, labels, and currency marks. The difference between these and the new documents shows why these results cannot be generalized.

The [41 familiar images](../Tests/PublicFilings/README.md) use pre-existing, reviewed layout maps for 25 excerpts. They include two resolutions of some inputs. Both versions scored all 1,074 mapped amounts correctly. Complete tables rose from 19 to 22. Correct figures marked orange **increased from 113 to 120**. Disputed amounts cannot confirm one another. The number of simulated automatic inserts fell from nine to zero. One of the prior nine had an incorrect date.

## Generated stress tests

The [two generated suites](../Tests/FINANCIAL_BENCHMARK.md) repeat layouts with different figures, fonts, rounding, compression, and tilt. These numbers compare the [published 2.0 baseline](VALIDATION-2.0.md) with a new 2.1 run. Only the 2.1 run used this session’s warm-up and timing conditions.

| Measure | 120 baseline images, 2.0 → 2.1 | 350 international images, 2.0 → 2.1 |
| --- | ---: | ---: |
| Correct numbers | 1,842 → 1,847 of 1,861 | 5,564 → 5,638 of 5,943 |
| Wrong numbers | 0 → 0 | 30 → 9 |
| Correct numbers marked orange | 62 → 49 | 1,083 → 722 |
| All scored cells correct | 111 → 113 | 230 → 285 |
| Simulated automatic inserts | 70 → 72 | 101 → 119 |
| Inserts with any scored error | 0 → 0 | 6 → 0 |

All 191 simulated automatic inserts in 2.1 matched the generated references. The 470 images represent a limited number of repeated layouts. Using that success rate to predict performance on real scans would be misleading.

## Test conditions and limitations

- Apple M1 Pro, macOS 27.3, Apple Vision and Tesseract with the optional PP-OCRv5 reader. A default installation uses two readers. We tested that configuration separately on the 16 additional scans
- Warm recognition took a median of 1.69 seconds across 247 public images (maximum 3.60) and 1.39 seconds across all 717 public and generated images (maximum 5.16). These times exclude model setup, loading the sidebar, worksheet writes, and conversion. The helper limits recognition to eight seconds per image or PDF page. A limit can yield a partial result
- Concurrent test runs stalled Vision and triggered fallback on unrelated inputs. The comparisons use sequential runs. A separate cold start missed a heading on the first familiar image. After warming up on the bundled example, we ran every image in sequence. Seventeen of the 247 public images used fallback and remain in the 2.1 results. Among the first 172 images, fallback ran on 12 images in 2.1 and none in 2.0.2. Timing and fallback can affect accuracy
- The refactor was also tested by replaying 529 saved OCR outputs. The requests, typed payloads, highlights, status, and write decisions matched before the intentional policy changes in both Automatic and US modes. This isolates conversion and the pane from OCR timing
- The [Excel tests](../Tests/ExcelSmoke/README.md) and pane replay use simulated workbook operations for automated comparisons. They measure write decisions. They cannot prove the behavior of every Excel version, add-in policy, or clipboard format
- Future experiments must use additional unseen issuers and scans. Keep original positioning errors and declined imports in the totals, with generated data reported separately
