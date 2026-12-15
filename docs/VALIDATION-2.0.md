# LocalTable 2.0 validation

**Use the preview for financial statements.** On previously unseen images, 2.0 preserved only one complete reference table out of 18. It did better on familiar tables, especially on headers and small amounts. A correct amount can still appear under the wrong year.

## New documents first

The [source and reproduction guide](../Tests/PublicFilings/independent/README.md) identifies seven issuers absent from the development set. Two separate preparations fixed the selection rules, crops, and reference grids before testing the reader. The same images went through 1.9 and 2.0. Only image pixels went to OCR. No test screenshot came from a user.

- **12 modern filings** include three different statements per issuer for Home Depot, Verizon, Comcast, and Target. Each crop covers the period headings and ten consecutive body rows, rendered once at 110 dpi. The transcription was checked against native PDF words and their coordinates
- **Six historical scans** are original-resolution crops from Ford, GE, and PepsiCo annual reports from 1970. The references were transcribed visually and checked against 16 arithmetic relationships. Printed totals were never used to reconstruct a number
- The reference checks were performed by software and AI assistants without independent human sign-off. These are deliberately small, difficult samples. Rows from a single issuer share layouts and errors. No percentage here predicts success on an arbitrary document

The [primary score](../Tests/PublicFilings/independent.py) requires the right signed numeric value and percentage flag at the **printed row and column**. Extra header rows can shift an entire table. If a number moves to the wrong coordinate, that counts against the score even when its digits are correct. A complete table also requires the right shape, headers, labels, dashes, blanks, and visible currency markers. Font and styling are outside the test.

| Metric | Filings 1.9 | Filings 2.0 | Scans 1.9 | Scans 2.0 |
| --- | ---: | ---: | ---: | ---: |
| Correct numbers at the expected position | 117/248 | 117/248 | 25/96 | 25/96 |
| Wrong number at that position | 68 | 69 | 43 | 43 |
| Text instead of a number | 18 | 17 | 3 | 3 |
| Missing | 45 | 45 | 25 | 25 |
| All amounts and grid dimensions correct | 4/12 | 4/12 | 0/6 | 0/6 |
| Complete reference tables | 1/12 | 1/12 | 0/6 | 0/6 |
| Eligible for Auto-insert | 0/12 | 0/12 | 0/6 | 0/6 |
| Median recognition, seconds | 1.89 | 2.32 | 2.37 | 2.64 |
| Slowest, seconds | 2.21 | 4.01 | 3.15 | 3.56 |

**Default installation.** A separate 2.0 run without PP-OCRv5 produced 117/248 and 25/96 correct numbers at the expected positions, with 1/18 complete tables and 0/18 simulated automatic writes. Its median recognition times were 1.18 and 1.91 seconds, respectively. Across both sets, the default flagged 39 correct fixed-position numbers, compared with 34 with the third reader. The same cases were reused, so this comparison is exploratory.

<details>
<summary>See all 18 images by issuer and statement</summary>

The figures below count correct numbers in their reference positions on 2.0. A dash means that statement was outside the sample. The only complete reference table was Comcast’s cash flow excerpt.

| Issuer | Income | Assets | Cash flows |
| --- | ---: | ---: | ---: |
| Home Depot | 0/24 | 0/16 | 4/24 |
| Verizon | 8/22 | 16/16 | 0/19 |
| Comcast | 25/25 | 16/16 | 19/19 |
| Target | 29/30 | 0/16 | 0/21 |
| Ford | 0/16 | 4/16 | – |
| General Electric | 0/16 | 9/16 | – |
| PepsiCo | 10/16 | 2/16 | – |

For example, the Home Depot income excerpt put “Fiscal” and the year on separate rows. This moved the numbers down a row and yielded zero fixed-position matches. Orange markers identify disputed readings, so they miss many of these layout errors. Only 14 of 112 wrong numeric positions carried an orange flag on 2.0. Check the whole table when a layout warning appears.

</details>

**Why do the scores look so different from older tests?** The earlier maps allow a reviewed layout for each image. These new references use a single logical row for a wrapped heading before looking at any output. A later diagnostic allowed wrapped lines and required an unambiguous row label and year. Under that looser rule, filings moved from 178 to 179 verified amounts out of 248. Scans stayed at 45 of 96. Eight amounts with no printed row label received no credit. This check cannot establish exact dates or units. It was designed after seeing failures, so the fixed-position results above remain primary.

On 2.0, 57 of 69 wrong filing positions and 22 of 43 wrong scan positions contained a value verified for a different row or column. Some figures really were wrong. Both versions fused digits into three amounts absent from the printed Target cash flow table. The total orange cell count across the 18 images fell from 134 to 131. **Both versions flagged 37 correctly matched figures** in the later row-and-year check. No automatic writes were attempted here, so these tests cannot estimate the error rate of automatic writes.

## Previously used public reports

The [development suite](../Tests/PublicFilings/README.md) has 25 excerpts, including nine paper scans. Rendering 16 digital excerpts twice gives 41 images. The 1,074 positions include repeated observations. Nineteen maps changed to account for restored heading lines. Amounts stayed fixed, and the previous maps remain available. The complete-table scorer was applied retrospectively to archived 1.9 outputs.

| Measure | 1.9 | 2.0 |
| --- | ---: | ---: |
| Correct numbers | 1,066/1,074 | 1,074/1,074 |
| Correct numbers flagged | 127 | 113 |
| All mapped amounts correct | 36/41 | 41/41 |
| Complete reference tables | 7/41 | 19/41 |
| Simulated automatic writes | 8 | 9 |
| Automatic writes with amount errors | 0 | 0 |
| Automatic writes with any table error | 6 | 1 |
| Median recognition, seconds | 1.84 | 2.03 |
| Slowest, seconds | 3.28 | 4.12 |

The remaining automatic table error was punctuation in a date. Other tables lost dashes, currency marks, or labels. These images informed development. The numeric result should never be presented as general OCR accuracy.

## Generated stress tests

See the [generator, scoring definitions, and commands](../Tests/FINANCIAL_BENCHMARK.md). The baseline repeats known scenarios. The new international suite varies the figures, fonts, tilt, and compression for 25 scenarios with 14 renderings each. It covers different decimal conventions, accounting signs, independent rounding, percentages, and deliberate blanks. Simulated scan effects miss many defects in paper documents.

| Metric | Baseline | International |
| --- | ---: | ---: |
| Images | 120 | 350 |
| Printed amounts | 1,861 | 5,943 |
| Correct numbers | 1,842 | 5,564 |
| Correct numbers flagged | 62 | 1,083 |
| Wrong numbers | 0 | 30 |
| Text instead of a number | 17 | 339 |
| Missing | 2 | 10 |
| All scored cells correct | 111 | 230 |
| Simulated automatic writes | 70 | 101 |
| Writes with layout or amount errors | 0 | 0 |
| Writes with text errors | 0 | 6 |
| Median recognition, seconds | 0.913 | 1.514 |
| Slowest, seconds | 3.553 | 4.207 |

On the same 120 baseline images, 1.9 also produced 1,842 correct numbers. It flagged 66 of those and attempted 68 automatic writes.

In the international set, 14 of the 30 wrong numbers had no orange cell warning. The pane stopped all 30 from being written automatically. The 101 automatic write attempts included 1,491 correct amounts and six tables with incorrect labels. All 70 deliberate blank positions were preserved. Do not treat a lack of cell warnings as proof that the table is right.

## Test conditions and limits

- Apple M1 Pro, Automatic number conversion, Apple Vision and Tesseract with the optional PP-OCRv5 reader enabled for both versions unless stated otherwise. Warm wall times cover local recognition. They exclude installation, conversion, and worksheet writes. The Mac was in use during some tests. An earlier development build had five failed reads under concurrent load. The eight-second cap applies per image or selected PDF page
- Inputs and runtime files were hashed before running the new cases. After measurement, the wording of a number-format warning changed from “Italian” to “European” to match the picker. Recognition and review rules stayed fixed. Failed reads remain in the denominators. The benchmark [replays](../Tests/PublicFilings/replay.cjs) actual sidebar logic with Auto-insert enabled and a simulated empty destination. It records the proposed typed values and whether insertion was attempted. Auto-insert starts off in the product
- A separate exploratory Apple Foundation Models test checked 23 previously flagged public crops. It got 20 correct, matching the existing result count. Median time was 2.59 seconds **per cell**, with a 12.52-second first call. One reading changed 500 to 5,000. This small, selected sample did not justify adding the model
- [Live Excel checks](../Tests/ExcelSmoke/README.md) on Excel 16.118 used disposable workbooks. The Home button opened an idle pane. The sample inserted at C3, a repeat write stopped, and Undo restored the range. A separate Excel adapter check verified numbers, literal text, percentages, formats, and edited-cell protection. The installed clipboard endpoint read a synthetic PNG. Excel did not reliably expose a synthetic table through ⌘V. Use **From Clipboard** instead
- The PDF tests cover the local service, supported permissions, selected pages, and skipped-page warnings. Browser tests simulated Excel at three pane widths. The image scores above do not establish full-page PDF accuracy or typing fidelity for every Excel locale

Future comparisons should use new issuers, physical scans, and independently checked labels. Freeze rules before running OCR. Preserve misses, report all attempted writes, and compare both correct flags and unflagged mistakes. Once used to change the reader, move a case to development.
