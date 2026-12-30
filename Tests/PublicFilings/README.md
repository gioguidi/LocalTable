# Financial tables from public reports

This optional benchmark measures how many printed amounts become usable Excel numbers. A separate check compares the rest of each table with the public report, including headings, units, labels, and printed dashes. It sends only PNG pixels to the local reader. The original PDFs, rendered images, and OCR results stay in a local work directory. Normal builds and tests fetch none of these reports.

| Input | Distinct excerpts | Amounts per pass |
| --- | ---: | ---: |
| [Apple 2023](https://s2.q4cdn.com/470004039/files/doc_earnings/2023/q4/filing/_10-K-Q4-2023-As-Filed.pdf), [Meta 2024](https://s21.q4cdn.com/399680738/files/doc_financials/2024/ar/Meta-12-31-2024-10K-ARS.pdf), [Walmart 2024](https://corporate.walmart.com/content/dam/corporate/documents/newsroom/2024/04/25/walmart-releases-2024-annual-report-and-proxy-statement/walmart-inc-2024-annual-report.pdf), and [Delta 2024](https://s2.q4cdn.com/181345880/files/doc_financials/2024/q4/DAL-12-31-2024-10K-2-11-25-Filed.pdf) Form 10-K tables | 10 | 272 at 150 dpi and the same 272 at 85 dpi |
| Scans of printed [Coca-Cola 1970](https://archive.org/download/cocacolacoannualreports/cocacola1970.pdf) and [Kellogg 2001](https://archive.org/download/kelloggcoannualreports/kellogg2001.pdf) annual reports | 6 | 129 at 150 and 200 dpi respectively |

The default set has **16 distinct excerpts, 401 amounts, and 26 images**. The two resolutions of each modern table overlap. Only the historical annual reports are paper scans.

The three development sets below contain **41 images of 25 excerpts** and **1,074 scored amount positions**. They use reviewed layout maps. The [18 previous independent images](independent/README.md) now serve as development cases with fixed positions.

For the 2.1 comparison we added [150 filing tables](expansion/README.md) and [22 historical scans](archival/README.md), followed by [16 additional scans with losses and cash flows](archival/README.md#income-and-cash-flows), with fixed positions. Keep them separate from the older cases and the [generated suites](../FINANCIAL_BENCHMARK.md). See [2.2 validation](../../docs/VALIDATION-2.2.md) for results and limitations.

## Collection 48

The [2.13 readiness check](../../docs/PLAN-READINESS.md) uses **48 public images with 1,258 amounts** across 37 source URLs. No user screenshots enter this sample. For the [paired comparison](../Architecture/README.md#collection-48), replace each guide’s standalone output and verification paths with the group directory under `$WORK/datasets` (e.g., `$WORK/datasets/financial-test`).

| Group | Tables | Source URLs | Amounts | Rebuild guide |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 8 | 8 | 149 | [US annual reports](filings48/README.md) |
| `history-test` | 8 | 8 | 318 | [Government paper scans](history48/README.md) |
| `textbook-test` | 8 | 8 | 200 | [Classroom tables](textbooks48/README.md) |
| `banks-test` | 8 | 4 | 143 | [Reserve Bank paper scans](banks48/README.md) |
| `international-test` | 8 | 8 | 351 | [International reports](international48/README.md) |
| `photos-test` | 8 | 1 | 97 | [Photographs](photos48/README.md) |

Two visual readings agreed on the 461 targets on paper and the 97 photographed amounts. The photos come from one archive, five chapters supply 163 classroom targets, and all eight bank tables have two numeric columns. Related layouts limit what a source-level comparison can tell us. Keep the printed values, including rounded subtotals.

## Collection 47

The [grid experiment](../../docs/PLAN-GRID.md) covers **48 public images and 1,282 amounts**. Each guide gives sources, crop selection, and instructions to rebuild the group in `$WORK/datasets` for the [paired comparison](../Architecture/README.md#collection-47).

| Group | Tables | Source URLs | Amounts | Rebuild guide |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 8 | 8 | 120 | [US annual reports](filings47/README.md) |
| `history-test` | 8 | 8 | 279 | [Government paper scans](history47/README.md) |
| `textbook-test` | 8 | 7 | 201 | [Classroom tables](textbooks47/README.md) |
| `banks-test` | 8 | 4 | 130 | [Reserve Bank paper scans](banks47/README.md) |
| `international-test` | 8 | 8 | 375 | [International reports](international47/README.md) |
| `photos-test` | 8 | 1 | 177 | [Photographs](photos47/README.md) |

Two independent readings checked the 409 figures on paper scans. The 177 photo targets come from one archive. One photographed table accounts for 63 targets, and five chapters of one textbook account for 145 classroom targets. Subtotals are cross-checks only. The reference keeps the printed value even where arithmetic suggests a source error, as in the [Ebro Foods report](international47/README.md).

The separate [boundary annotations](../Architecture/geometry/cuts47/) describe approximate visual gutters. They were prepared without seeing predictions and never enter the three readers.

## Collection 46

The [whole-table alignment experiment](../../docs/PLAN-ALIGNMENT.md) uses 48 previously unused public table images and **1,166 amounts**. Each guide links the sources and explains how to reconstruct the inputs under `$WORK/datasets` for the [paired comparison](../Architecture/README.md#collection-46).

| Group | Tables | Source URLs | Amounts | Rebuild guide |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 8 | 6 | 172 | [Digital US reports](filings46/README.md) |
| `history-test` | 8 | 8 | 275 | [US statistical scans](history46/README.md) |
| `textbook-test` | 8 | 8 | 213 | [Classroom tables](textbooks46/README.md) |
| `banks-test` | 8 | 4 | 120 | [Reserve Bank scans](banks46/README.md) |
| `international-test` | 8 | 8 | 286 | [Decimal-comma reports](international46/README.md) |
| `photos-test` | 8 | 1 | 100 | [Photographed tables](photos46/README.md) |

The 16 paper scans account for 395 positions. All eight real photos have ruled tables with at least four numeric rows and come from one archive. The sets favor legible print. Some reports and textbooks repeat a publisher or layout. The grids preserve printed values even when a subtotal differs because of rounding or a possible source error. Keep these cases separate from the older development sets.

## Collection 45

The [printed row experiment](../../docs/PLAN-GEOMETRY.md) covers **96 new public excerpts and 2,103 amounts**. Each guide describes the sources, selection, crop coordinates, and reconstruction checks. Use its group name under a fresh `$WORK/datasets` folder for the [three-reader comparison](../Architecture/README.md#collection-45). No examples are downloaded by the add-in.

| Group | Tables | Source URLs | Amounts | Rebuild guide |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 16 | 8 | 315 | [Digital US reports](filings45/README.md) |
| `history-test` | 16 | 16 | 605 | [Government paper scans](history45/README.md) |
| `textbook-test` | 16 | 10 | 303 | [Classroom tables](textbooks45/README.md) |
| `banks-test` | 16 | 8 | 226 | [Reserve Bank paper scans](banks45/README.md) |
| `international-test` | 16 | 16 | 472 | [Decimal-comma reports in seven languages](international45/README.md) |
| `photos-test` | 16 | 1 | 182 | [Ruled tables photographed in the wild](photos45/README.md) |

Two paper groups contribute 831 amounts. The 16 photographs share an archive, and ten show only two scored rows. Filings, books, and bank reports repeat publishers and layouts. These examples test specific problems. The sample mix differs from collection 44, so compare builds on the same images.

## Collection 44

The [heading study](../../docs/PLAN-ANCHORS.md) uses **300 public excerpts with 5,674 numeric targets**. Each guide links to the sources, describes the reference conventions, and explains how to rebuild and check the inputs locally. The repository stores reference data and crop instructions. The Excel add-in never downloads these examples.

| Group | Tables | Source URLs | Numbers | Inputs |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 60 | 35 | 1,033 | [Digital US annual reports](filings44/README.md) |
| `scans-test` | 30 | 8 | 590 | [Canadian financial scans](scans44/README.md) |
| `textbook-test` | 70 | 18 | 1,268 | [Course materials](textbooks44/README.md) |
| `history-test` | 40 | 29 | 1,034 | [Historical statistical tables](history44/README.md) |
| `international-test` | 30 | 30 | 702 | [Digital reports in eight languages](international44/README.md) |
| `banks-test` | 30 | 15 | 497 | [Reserve Bank scans](banks44/README.md) |
| `photos-test` | 40 | 2 | 550 | [35 camera tables and five receipts](photos44/README.md) |

The 100 paper scans have 2,121 numeric targets. The 40 photographs come from two archives. Some editions share comparative years, and seven textbook chapters contribute 552 numbers. No personal screenshots or generated images are in these counts. See [reproduction and scoring](../Architecture/README.md#collection-44).

## Collection 43

The [layout selection experiment](../../docs/PLAN-SELECTION.md) covers **160 public excerpts and 2,956 numeric targets**. It groups 70 filing and classroom tables as everyday examples and uses 60 paper scans, 20 photos, and 10 decimal-comma tables as stress cases. This targeted mix does not estimate how often users encounter each layout.

| Group | Tables | Source URLs | Numbers | Inputs and selection |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 30 | 30 | 456 | [Digital annual reports](filings43/README.md) |
| `scans-test` | 20 | 5 | 371 | [Canadian paper reports](scans43/README.md) |
| `banks-test` | 20 | 10 | 221 | [Federal Reserve Bank scans](banks43/README.md) |
| `history-test` | 20 | 20 | 602 | [US health and tax statistics scans](history43/README.md) |
| `textbook-test` | 40 | 16 | 776 | [Classroom tables](textbooks43/README.md) |
| `photos-test` | 20 | 1 | 239 | [Camera photos of ruled tables](photos43/README.md) |
| `international-test` | 10 | 10 | 291 | [German and Austrian decimal-comma tables](international43/README.md) |
| Total | 160 | 92 | 2,956 | |

Resample by source URL, keeping all 20 photos from one archive together. Six chapters of one textbook contribute 502 targets. Report the decimal-comma group separately and normalize only its scoring key. Both readers receive the original images. Keep manual format and layout choices out of the Automatic scores.

## Collection 42

The [two-period statement experiment](../../docs/ACCURACY-ROW-LAYOUT.md) uses 39 public images from 31 new documents. The 23 paper scans include 16 financial statements and seven ruled statistical tables. These are targeted examples, with few negative numbers. Two Canadian schedules share one page. Treat a document as one unit when resampling.

| Group | Tables | Sources | Numbers | Inputs and selection |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 8 | 8 | 89 | [Digital annual reports](filings42/README.md) |
| `scans-test` | 8 | 4 | 95 | [Canadian paper reports](scans42/README.md) |
| `banks-test` | 8 | 4 | 114 | [Reserve Bank scans](banks42/README.md) |
| `history-test` | 7 | 7 | 311 | [USGS and Bureau of Labor Statistics scans](history42/README.md) |
| `textbook-test` | 8 | 8 | 171 | [Classroom tables](textbooks42/README.md) |
| Total | 39 | 31 | 780 | [Reproduce the comparison](../Architecture/README.md) |

## Collection 41

The [independent grid experiment](../../docs/ACCURACY-BODY-GRID.md) covers **740 numeric targets** in 39 tables from 30 new public documents. The 23 paper scans contribute 481 targets. These are new documents drawn from familiar sources. They measure performance on the sampled layouts. Keep all tables from one report together when resampling.

| Group | Tables | Sources | Numbers | Inputs and selection |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 8 | 8 | 117 | [Digital annual reports](filings41/README.md) |
| `scans-test` | 8 | 3 | 109 | [Canadian paper reports](scans41/README.md) |
| `banks-test` | 8 | 4 | 88 | [Federal Reserve paper reports](banks41/README.md) |
| `history-test` | 7 | 7 | 284 | [Census paper scans](history41/README.md) |
| `textbook-test` | 8 | 8 | 142 | [Classroom exercises](textbooks41/README.md) |

Use the [paired procedure](../Architecture/README.md) to compare both readers. The [boundary check](../Architecture/geometry/README.md#supplemental-comparison-on-ruled-scans) separately measures whether the reader found the correct printed cells. Run both against the locked inputs.

## Collection 40

The [3.0 pilot](../../docs/ACCURACY-3.0.md) uses 39 new public table images, with 915 numeric targets from 30 documents. A document can supply several tables. Keep those together in the statistical analysis. This smaller pilot has no camera photos. Use it for regression tests once you have seen the results.

| Group | Tables | Sources | Numbers | Inputs and selection |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 8 | 8 | 113 | [Digital annual reports](filings40/README.md) |
| `scans-test` | 8 | 3 | 161 | [Canadian paper reports](scans40/README.md) |
| `banks-test` | 8 | 4 | 161 | [Federal Reserve paper reports](banks40/README.md) |
| `history-test` | 7 | 7 | 361 | [Census paper scans](history40/README.md) |
| `textbook-test` | 8 | 8 | 119 | [Public classroom exercises](textbooks40/README.md) |

Use the [pilot procedure](../Architecture/README.md) to repeat the image test. To recalculate the comparisons and paired intervals from the published counts without downloading anything, run this from the repository root.

```sh
python3.13 -IBS Tests/Architecture/report.py docs/ACCURACY-3.0.csv
```

## Collection 39

The [2.16 experiment](../../docs/ACCURACY-2.16.md) compares two readers on 120 new images from 89 public documents or photographs. There are 2,311 numeric targets, including 1,558 on paper. Use this collection for regression testing after seeing the results.

| Group | Images | Sources | Numbers | Inputs and selection |
| --- | ---: | ---: | ---: | --- |
| `financial-test` | 20 | 20 | 290 | [Digital annual reports](filings39/README.md) |
| `scans-test` | 32 | 11 | 490 | [Canadian annual reports on paper](scans39/README.md) |
| `banks-test` | 14 | 7 | 211 | [Federal Reserve reports from FRASER](banks39/README.md) |
| `history-test` | 14 | 14 | 857 | [U.S. Census paper scans](history39/README.md) |
| `photos-test` | 20 | 20 | 160 | [Table photos and receipts](photos39/README.md) |
| `textbook-test` | 20 | 17 | 303 | [Course materials](textbooks39/README.md) |

A source is one document or individual photograph. Count multiple pages from one report together when resampling. The [McGill sampling extension](scans39/alternates.md) was fixed before reading the extra pages. The [course references](textbooks39/README.md) also include 35 printed entries that the fixed scoring rules treat as text. Keep printed values even if the table does not add up.

To repeat the image test, follow the six source guides and verify each `LOCK.sha256`. Compare [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0) with [the frozen reader](https://github.com/gioguidi/LocalTable/tree/1958111d027f5437d2ebd1a69ba9425ed7f00fd8) using the [paired procedure](#version-27) and [test plan](../../docs/PLAN-2.16.md). Keep the models identical. Alternate the first reader in the table order above, then reverse the order within each group. Run [context scoring](ASSOCIATION.md) separately from the position check. Only use [alignment limits](alignment_limits.py) after scoring.

To check the published totals and confidence intervals without OCR or downloading images, run this from the repository root.

```sh
python3 -IBS Tests/PublicFilings/read_results.py docs/ACCURACY-2.16.csv
```

## Collection 38

The [2.15 comparison](../../docs/ACCURACY-2.15.md) covers 120 crops from 93 public documents or photographs. Of 2,304 numeric targets, 1,369 come from 60 historical paper scans. The course material also includes 18 printed entries that the fixed scorer treats as text. The linked source notes include selection rules, rebuild instructions, and limitations.

| Group | Tables | Amounts | Sources and reproduction |
| --- | ---: | ---: | --- |
| `financial-test` | 20 | 327 | [Digital annual reports](filings38/README.md) |
| `scans-test` | 32 | 532 | [McGill annual report scans](scans38/README.md) |
| `banks-test` | 14 | 234 | [Federal Reserve reports from FRASER](banks38/README.md) |
| `history-test` | 14 | 603 | [Historical U.S. Census scans](history38/README.md) |
| `photos-test` | 20 | 222 | [Table photos and receipts](photos38/README.md) |
| `textbook-test` | 20 | 386 | [Teaching material](textbooks38/README.md) |

Use the [test plan](../../docs/PLAN-2.15.md) and [paired comparison procedure](#version-27) with signed [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0) and the [research build](https://github.com/gioguidi/LocalTable/tree/ab05fb5bd0024e0661e8fc43bb99317a99881d86). Verify the six `LOCK.sha256` files. Keep the optional models identical and alternate the first reader by group in table order. Reverse the order within each group for the repeat. Score all failures and keep each pass separate.

[Context scoring](ASSOCIATION.md) checks the amount together with labels, headings, and units. [Alignment limits](alignment_limits.py) use the answer key only **after** scoring to measure what shifting entire rows could possibly recover. Run `python3.13 -IBS Tests/PublicFilings/alignment_limits.py path/to/reader/*-test` on each scored reader directory. Treat this collection as development data once results are known.

## Collection 37

The [2.14 evaluation](../../docs/ACCURACY-2.14.md) uses 120 images from 91 public documents or individual photographs. The 2,241 printed figures include 1,369 on historical paper. For each group, the source notes explain selection, verification, limitations, and how to rebuild the images.

| Group | Tables | Amounts | Sources and reproduction |
| --- | ---: | ---: | --- |
| `financial-test` | 20 | 341 | [Digital annual reports](filings37/README.md) |
| `scans-test` | 32 | 513 | [McGill annual report scans](scans37/README.md) |
| `banks-test` | 14 | 190 | [Federal Reserve reports from FRASER](banks37/README.md) |
| `history-test` | 14 | 666 | [Historical U.S. Census scans](history37/README.md) |
| `photos-test` | 20 | 222 | [Table photos and receipts](photos37/README.md) |
| `textbook-test` | 20 | 309 | [Teaching material](textbooks37/README.md) |

Use the [frozen protocol](../../docs/PLAN-2.14.md) and [paired comparison procedure](#version-27) with the signed [2.12.0 baseline](https://github.com/gioguidi/LocalTable/tree/v2.12.0) and the [research build](https://github.com/gioguidi/LocalTable/tree/2f4cc6fe0c683c88d6c7ef7674b86397008f5b6e). Verify each group's `LOCK.sha256`. Keep the same optional readers in both builds. Rotate the first reader by group in the order above. Repeat on the same images in reverse reader order. Report both passes and the paper subset separately.

[Context scoring](ASSOCIATION.md) checks row labels, column headings, units, and signed Excel values independently of absolute row position. Keep the existing placement, unmarked-error, and whole-table scores alongside it. Use collection 37 only for regression after inspecting results.

## Collection 36

The [2.13 comparison](../../docs/ACCURACY-2.13.md) uses 120 new images from 89 documents or photographs. The 1,857 scored amounts include 1,080 on scanned paper. Each archive has its own selection notes, reference data, verification tests, and rebuild instructions.

| Group | Tables | Amounts | Rebuild instructions |
| --- | ---: | ---: | --- |
| `financial-test` | 20 | 330 | [Digital annual reports](filings36/README.md) |
| `scans-test` | 32 | 453 | [McGill annual report scans](scans36/README.md) |
| `banks-test` | 14 | 168 | [Federal Reserve reports from FRASER](banks36/README.md) |
| `history-test` | 14 | 459 | [Historical U.S. Census scans](history36/README.md) |
| `photos-test` | 20 | 184 | [Table photos and receipts](photos36/README.md) |
| `textbook-test` | 20 | 263 | [Teaching material](textbooks36/README.md) |

Verify each group's `LOCK.sha256` before recognition. Use the [paired comparison procedure](#version-27) with the signed [2.12.0 baseline](https://github.com/gioguidi/LocalTable/tree/v2.12.0) and the frozen candidate. Keep the optional readers identical. Alternate the starting reader by group in the order above. Repeat on the same images with the starting reader reversed. Report both passes and the paper subset separately. The score for the primary comparison uses Automatic conversion without accepting any suggestions.

Each table was checked against earlier benchmarks for duplicates. These archives can still share designs with older reports. Keep paper scans separate from the digital controls. Use the collection for regression testing after seeing its results.

## Collection 35

The [2.12 experiment](../../docs/ACCURACY-2.12.md) uses 120 new images with 2,155 scored numeric positions. The three paper archives contain 60 scans and 1,210 numbers. Selection and transcription use public sources. Synthetic drawings exercise individual code paths separately. No personal screenshots or workbooks are included.

| Group | Tables | Amounts | Rebuild instructions |
| --- | ---: | ---: | --- |
| `financial-test` | 20 | 314 | [Digital annual reports](filings35/README.md) |
| `scans-test` | 32 | 534 | [McGill annual report scans](scans35/README.md) |
| `banks-test` | 14 | 230 | [Federal Reserve reports from FRASER](banks35/README.md) |
| `history-test` | 14 | 446 | [Historical U.S. Census scans](history35/README.md) |
| `photos-test` | 20 | 298 | [16 table photos and four receipts](photos35/README.md) |
| `textbook-test` | 20 | 333 | [Teaching material](textbooks35/README.md) |

Use the [paired comparison procedure](#version-27) with the same model assets, scoring files, and verified `LOCK.sha256` manifests across readers. Warm up each build on the bundled example. Run the groups in the order listed. Start with [2.6.1](https://github.com/gioguidi/LocalTable/tree/v2.6.1), [2.11 with the manual insertion safeguard](https://github.com/gioguidi/LocalTable/tree/d560f628b81ecac8dfa7e5ea2713cde5e163d628), then 2.12. Move the first reader to the end for each subsequent group. Reverse each group's reader order for the second pass. Keep both runs separate and include failed reads. Use just `scans-test banks-test history-test` for the paper comparison.

Each image is new to this benchmark. Several sources share a publisher or recurring layouts with older cases. The group notes discuss selection limits, formatting outside the scorer's coverage, arithmetic discrepancies, and second readings. Once scored, use this collection for regression testing only.

## Collection 34

The [2.11 evaluation](../../docs/ACCURACY-2.11.md) covers 240 new public excerpts and 4,095 scored amounts. Half the images are scans of printed pages. The [plan](../../docs/PLAN-2.11.md) predates the experiment. Keep these cases separate from the previous 4,490 images and from synthetic unit tests.

| Group | Tables | Amounts | Rebuild instructions |
| --- | ---: | ---: | --- |
| `financial-test` | 40 | 691 | [Digital annual reports](filings34/README.md) |
| `scans-test` | 64 | 862 | [McGill annual report scans](scans34/README.md) |
| `banks-test` | 28 | 447 | [Federal Reserve reports from FRASER](banks34/README.md) |
| `history-test` | 28 | 979 | [Historical U.S. Census scans](history34/README.md) |
| `photos-test` | 40 | 415 | [32 table photos and eight receipts](photos34/README.md) |
| `textbook-test` | 40 | 701 | [Teaching material](textbooks34/README.md) |

Use the [paired comparison procedure](#version-27) with the same model assets and scoring files. Check each group’s `LOCK.sha256` and individual image hashes before recognition. Start with 2.6.1, [2.10](https://github.com/gioguidi/LocalTable/commit/0768a9eb732de5a8d0343dd1d5ea6950189d0949), then 2.11. Move the first reader to the end for each subsequent group in the order above. Repeat with the order reversed inside each group. Report the runs separately. For paper scans, run the comparison again on `scans-test banks-test history-test` together.

The references preserve printed discrepancies, including two bank totals that disagree with the line items. The scorer excludes some currency formats. See the group notes for coverage and selection limits. Use new documents to evaluate changes informed by this comparison.

## Collection 33

The [second 2.10 comparison](../../docs/ACCURACY-2.10.md#second-comparison) reserves another 80 public tables. The readers use the same local models, scoring, and rotation as [collection 32](#collection-32). Each source group has a separate input lock. No image hash matched the previous 4,410. These sources share archives and document styles with earlier tests.

| Group | Tables | Amounts | Reconstruction |
| --- | ---: | ---: | --- |
| `financial-test` | 16 | 206 | [Digital annual reports](filings33/README.md) |
| `scans-test` | 32 | 434 | [Scans of printed annual reports](scans33/README.md) |
| `photos-test` | 16 | 120 | [12 table photos and four receipts](photos33/README.md) |
| `textbook-test` | 16 | 241 | [Textbooks and other teaching material](textbooks33/README.md) |

Keep the two comparisons separate. The second uses a revised reader. Rerunning these images measures stability. Use new documents for future accuracy claims.

## Collection 32

The [2.10 comparison](../../docs/ACCURACY-2.10.md) uses 160 new images. Compare the candidate separately with [2.6.1](https://github.com/gioguidi/LocalTable/tree/v2.6.1) and [2.9](https://github.com/gioguidi/LocalTable/tree/f35d2fbff8a5ed631b752214b8c2bd01c1e1bcdf). The 4,250 prior inputs are development data.

| Group | Tables | Amounts | Reconstruction |
| --- | ---: | ---: | --- |
| `financial-test` | 32 | 647 | [Digital annual reports](filings32/README.md) |
| `scans-test` | 64 | 872 | [Scans of printed annual reports](scans32/README.md) |
| `photos-test` | 32 | 315 | [24 table photos and eight receipts](photos32/README.md) |
| `textbook-test` | 32 | 498 | [Textbooks and other teaching material](textbooks32/README.md) |

Use the [paired comparison procedure](#version-27) and identical local model files. Verify the input locks and start with 2.6.1, 2.9, and 2.10 on the financial group. Rotate the first reader to the end for each subsequent group. Reverse each group’s order on the repeat. Score every image in Automatic at its printed coordinates, including failed reads. Keep repeated observations separate and group uncertainty by source document or original photo.

## Collection 31

The [2.9 evaluation](../../docs/ACCURACY-2.9.md) compares 200 new public images with the [2.6.1 release](https://github.com/gioguidi/LocalTable/tree/v2.6.1) and [revised 2.8](https://github.com/gioguidi/LocalTable/tree/034d816b6e2646de7f0188193e009421cb29f4aa). The 4,050 older images are development data. Keep them out of the comparison.

| Group | Tables | Sources and reconstruction |
| --- | ---: | --- |
| `financial-test` | 40 | [Digital annual reports](filings31/README.md) |
| `scans-test` | 80 | [Scanned annual reports](scans31/README.md) |
| `photos-test` | 40 | [30 photographed tables and 10 receipts](photos31/README.md) |
| `textbook-test` | 40 | [Textbooks and teaching guides](textbooks31/README.md) |

Rebuild the four groups separately and verify each lock. Use the [paired comparison procedure](#version-27) with the same model assets and scoring code throughout. Run the readers in order 2.6.1, 2.8, 2.9 on financial reports. Move the first reader to the end for each subsequent group in the order shown above. Repeat with the order reversed within each group. Count failures, report each pass separately, and keep the original coordinates and percentage scale.

## Collection 30

The [2.8 follow-up](../../docs/ACCURACY-2.8.md) checks the build that preserves separate date rows. The primary comparison exposed the original problem, so its 240 tables can only serve as regression cases for the revised build. The follow-up uses 120 new inputs with 2,002 numeric positions. Keep the two studies separate.

| Group | Tables | Sources and reconstruction |
| --- | ---: | --- |
| `financial-test` | 30 | [Annual reports with multirow headings](filings30/README.md) |
| `scans-test` | 30 | [Scanned schedules with dated columns](scans30/README.md) |
| `photos-test` | 30 | [Photographs of ruled tables](photos30/README.md) |
| `textbook-test` | 30 | [Textbook amounts and quantities](textbooks30/README.md) |

Use the same rotating order and scoring as [collection 29](#collection-29). Run each reader once per image with the same model files. Use the revised build in place of the first candidate. Do not select or exclude cases based on recognition.

## Collection 29

The [2.8 study](../../docs/ACCURACY-2.8.md) compares the public release, the prior research build, and the new candidate. Rebuild the four groups below into separate folders. Verify the input locks, then use the [same readers and scoring procedure](#version-27) for each comparison. Collection numbers are independent of release numbers.

| Group | Tables | Sources and reconstruction |
| --- | ---: | --- |
| `financial-test` | 50 | [Digital annual reports](filings29/README.md) |
| `scans-test` | 100 | [Historical paper scans](scans29/README.md) |
| `photos-test` | 50 | [Photographed tables and receipts](photos29/README.md) |
| `textbook-test` | 40 | [Textbooks](textbooks29/README.md) |

Use the [2.6.1 release](https://github.com/gioguidi/LocalTable/tree/v2.6.1) first on financial reports, followed by [the previous research build](https://github.com/gioguidi/LocalTable/tree/e5e2bd4f8412e8b3406538ff9b1c28595e78d512) and [the frozen 2.8 candidate](https://github.com/gioguidi/LocalTable/tree/0efb100d9bea8d91469c1d9fcb85948b639b82d4). Move the first reader to the end of the sequence for each subsequent group in the order shown above. Repeat with the order reversed within each group. Run `compare.py`, `quality.py`, `impact.py`, and `readiness.py` separately for each pair and pass. Keep every failure.

## Collection 28

Use the [650-table study](../../docs/ACCURACY.md) to compare the previous candidate with the released 2.6.1 reader. Those images and the earlier 370 examples now serve as development data.

| Group | Tables | Sources and reconstruction |
| --- | ---: | --- |
| `financial-test` | 150 | [Digital annual reports](filings28/README.md) |
| `scans-test` | 200 | [Historical paper scans](scans28/README.md) |
| `photos-test` | 150 | [100 photographed tables and 50 receipts](photos28/README.md) |
| `textbook-test` | 150 | [Six textbooks](textbooks28/README.md) |

Use the same [paired comparison procedure](#version-27) below, starting with 2.6.1 on digital reports and photos. Reverse the order on a separate repeat. Keep the four sets under separate group directories for each version and pass. Use the same optional readers in both versions, include failed reads, and keep both runs.

Run the additional check below from the research checkout against each archived result directory. It counts proposed separator changes, including proposals that overlap red or orange marks. **Matched** counts proposals that became correct numbers at the printed position. **Clear** counts all correctly positioned numbers without either a cell mark or a separator proposal. A separate table warning may still require review. **Writes** counts simulated automatic inserts on tables with separator proposals.

```sh
python3.13 -IBS Tests/PublicFilings/suggestions.py dist/new \
  financial-test scans-test photos-test textbook-test
```

## Version 2.7

The 2.7 test collection includes 500 public examples. The candidate missed its accuracy targets. Version 2.6.1 includes the maintenance changes that passed the safety checks. We removed a proposed warning suppression rule and ran the final build on the 370 test images again. Those images are now regression cases. A comparison of the two published tags tests the release change, and cannot recreate the original blind trial.

Rebuild each set from the source links below and verify `shasum -a 256 -c LOCK.sha256` inside each output directory. In each pair, the two releases must have identical images and references. Keep development cases separate and send only the PNG bytes to the reader.

| Source | Development | Held out |
| --- | ---: | ---: |
| [Annual reports](filings27/README.md) | 30 | 90 |
| [Paper scans](scans27/README.md) | 40 | 120 |
| [Camera photos and receipts](photos27/README.md) | 40 | 100 |
| [Textbooks](textbooks27/README.md) | 20 | 60 |

Follow the [paired comparison instructions](#version-23) for `v2.6.0` and `v2.6.1`. Keep the same optional readers enabled in both builds. Warm each reader using the bundled example. Run the new test groups in the order shown above. Alternate which version goes first, starting with 2.6 on annual reports. Repeat all four groups with the opposite order and report the two runs separately. Retain all errors. The repeat uses the same sources and cannot enlarge the test sample.

```sh
for check in compare quality impact
do
  python3.13 -IBS "Tests/PublicFilings/$check.py" dist/old dist/new \
    financial-test scans-test photos-test textbook-test
done
for dir in dist/old dist/new
do
  python3.13 -IBS Tests/PublicFilings/readiness.py "$dir" \
    financial-test scans-test photos-test textbook-test
done
```

Precision counts correct unmarked body numbers over all unmarked body numbers, including extras. Coverage divides the same numerator by all expected amounts, including omissions and failed reads. Ready counts exact tables for which the simulator attempted an automatic write. These outcomes use an Excel mock. See [measurements and limitations](../../docs/VALIDATION.md).

## Version 2.6

Rebuild the four groups from the linked instructions. In each output directory, run `shasum -a 256 -c LOCK.sha256`. Keep the labels outside the reader. Each version receives the same PNG pixels.

| Group | Development | Held out |
| --- | ---: | ---: |
| [financial](filings26/README.md) | 35 | 75 |
| [scans](scans26/README.md) | 30 | 70 |
| [photos](photos26/README.md) | 35 | 65 |
| [textbook](textbooks26/README.md) | 35 | 65 |

Use the [paired comparison commands](#version-23) with tags `v2.5.0` and `v2.6.0`. Run the four `-dev` groups separately. Version 2.6 has no reserve group. To reproduce the 550 earlier cases, use the 2.5 development and test sets and the 2.4 test set in separate directories. These are regression checks. See [results and limitations](../../docs/VALIDATION-2.6.md).

To separate changes to warnings from changes to recognition, run the following after both versions have finished.

```sh
python3.13 -IBS Tests/PublicFilings/impact.py dist/old dist/new \
  financial-test scans-test photos-test textbook-test
```

The `orange` field includes every unresolved cell mark, including red priority flags. The comparison counts warnings cleared or added at positions that both versions got right. It also shows how much the result changes when the document contributing the most additional correct positions is removed.

## Version 2.5

We collected 400 new public examples. Use the rebuild instructions for each dataset and verify each generated directory with `shasum -a 256 -c LOCK.sha256`. Keep these images, labels, and outputs in a separate directory for each release.

| Group | Development | Blind test |
| --- | ---: | ---: |
| [financial](filings25/README.md) | 40 | 80 |
| [scans](scans25/README.md) | 30 | 70 |
| [photos](photos25/README.md) | 30 | 60 |
| [textbook](photos25/README.md) | 30 | 60 |

Use the [paired comparison commands](#version-23) with tags `v2.4.0` and `v2.5.0`. Run the four `-dev` groups separately from the four `-test` groups. The test compares both readers on the same 270 images at the original cell coordinates. For the 150 regression tables, use the **2.4 test inputs** with the same readers. Exclude the 2.4 reserve. See [what changed and where the reader still fails](../../docs/VALIDATION-2.5.md).

## Version 2.4

The [filings](filings24/README.md), [scans of printed reports](scans24/README.md), and [photographs and textbooks](photos24/README.md) have 300 public tables in total.

| Input | Development | Test | Reserve |
| --- | ---: | ---: | ---: |
| financial | 35 | 50 | 15 |
| scans | 26 | 40 | 14 |
| photos | 20 | 30 | 10 |
| textbook | 19 | 30 | 11 |

Use each set’s rebuild instructions and verify its `LOCK.sha256` before running recognition. The group names combine the input with `-dev`, `-test`, or `-reserve`. Keep the 2.4 inputs in a separate directory from earlier releases with the same group names. Follow the [commands below](#version-23) with tags v2.3.0 and v2.4.0, using only the four test groups for the comparison on 150 new tables. Run the development groups separately. Leave the reserve out of both comparisons.

To reproduce the 165-table regression check, use the **2.3** test inputs and the same two versions. Read the [results and limitations](../../docs/VALIDATION-2.4.md) before comparing across sources. Amounts from the same statement often move together when a row shifts. A test used to refine the reader becomes development data for future versions.

## Version 2.3

The 310 new public crops include [140 filing tables](filings23/README.md), [60 scans of printed annual reports](scans23/README.md), and [50 photographs and 60 textbook tables](photos23/README.md). Rebuild each group using its own pinned inputs. The development and initial test sets contain 95 and 165 tables respectively. One filing in the first test prompted a correction. Treat that set as a regression check for the revised reader. We tested the revision separately on 50 additional filings from ten new companies. Use new sources for subsequent independent evaluations.

Use a separate checkout and staged runtime for each tag, copies of the same input directories, and the same optional reader and layout model. Run sequentially after preparation. The following example reads and scores the financial test group. Repeat it with each remaining group directory.

```sh
python3.13 -IBS - <<'READER'
from pathlib import Path
import json, sys
runtime = Path("dist/pane/stage").resolve()
work = Path("dist/financial-test").resolve()
sys.path[:0] = [str(runtime), str(Path("Tests/PublicFilings").resolve())]
import benchmark
benchmark.check_runtime(runtime)
benchmark.read_images(runtime, work, json.loads((work / "images.json").read_bytes()))
READER
python3.13 -IBS Tests/PublicFilings/independent.py --work dist/financial-test
```

With completed group directories under `dist/old` and `dist/new`, use the same scorer for both versions. The first command measures signed numbers at printed coordinates and whole tables. The second adds position-independent recovery, unique row and column matches, and warning counts. Repeat with only `financial-reserve` for the independent check, and with the four `-dev` groups for development results. Compare explicit header and row-label cells only. This diagnostic cannot infer missing context from a spanning year or section title.

```sh
python3.13 -IBS Tests/PublicFilings/compare.py dist/old dist/new \
  financial-test scans-test photos-test textbook-test
python3.13 -IBS Tests/PublicFilings/quality.py dist/old dist/new \
  financial-test scans-test photos-test textbook-test
python3.13 -IBS Tests/PublicFilings/compare.py dist/old dist/new financial-reserve
python3.13 -IBS Tests/PublicFilings/quality.py dist/old dist/new financial-reserve
```

## Version 2.2

The [145 filing tables](filings22/README.md), [118 actual scans](scans22/README.md), and [70 photos and 70 textbook tables](photos22/README.md) bring the public suite to **650 images**. These are individual crops. Multiple images can share a company, template, or page.

- The first run used 100 development images, 150 held out, and three additional Federal Reserve scans. A regression in the first holdout led to a narrower layout rule. All 253 now count as regression cases
- The final check used 150 more images, including all 50 filings reserved in advance. The reserve names `extra-dev` and `extra-held` reflect the original source lists. Neither was used for tuning. Keep both in this final check

Follow the group directions above to rebuild the images and run the reader with `--run`. Use a fresh output directory for each group. Compare extracted amounts at fixed coordinates using the same version of [the scorer](independent.py) on both sides. For example, with the group directories saved under `dist/old` and `dist/new`, run the following command.

```sh
python3.13 -IBS Tests/PublicFilings/compare.py dist/old dist/new \
  extra-dev extra-held paper-final camera-final education-final
```

The [comparison](compare.py) rechecks images, scores, and references. It reports groups separately, then pools counts over images and amounts. It uses a paired bootstrap by source document to show how much the observed differences depend on which sources were included. See [2.2 validation](../../docs/VALIDATION-2.2.md) for the limits of this comparison.

## Prepare the images

From the project root, use a separate environment to render the PDFs. This step needs PyMuPDF and Poppler’s `pdftoppm`. The reference images used PyMuPDF 1.26.5 and Poppler 26.12.0. Rendering may vary with library versions. Skip dependency installation if those tools are already available.

```sh
brew install poppler python@3.13
python3.13 -m venv dist/filing-tools
dist/filing-tools/bin/python -m pip install pymupdf==1.26.5
```

The following command downloads six public PDFs and checks their [pinned digests](sources.json) before rendering. It does not upload local data.

```sh
dist/filing-tools/bin/python Tests/PublicFilings/prepare.py --work dist/filings --download
```

For an offline rerun, omit `--download`. The default cache is `dist/filings/sources`. Use `--sources PATH` for an existing directory with the filenames for the selected reports in `sources.json`. A missing or changed PDF stops preparation. [Cases](cases.json) use one-based PDF pages. Modern `rect` coordinates are left, top, right, and bottom in PDF points from the top left. Historical `crop` coordinates are left, top, width, and height in pixels at the given resolution.

## Run locally

Use the [normal Mac build tools](../../docs/INSTALL.md#dependencies) and Node.js 20 or later. Run from the checkout matching the sidebar version. The following commands build the staged helper, exercise it, and score the results. After staging and preparing the images, the benchmark needs no network connection.

```sh
set -e
source Pane/python.sh
./Pane/stage.sh
"$PYTHON" -I -B -S Tests/PublicFilings/benchmark.py --work dist/filings --root dist/pane/stage
"$PYTHON" -I -B -S Tests/PublicFilings/score.py --work dist/filings --json dist/filings/scores.json
```

For the installed reader configuration, replace `--root dist/pane/stage` with `--root "$HOME/Library/Application Support/LocalTable"`. The runner verifies the image hashes from preparation. It calls the local helper code directly, then feeds each recognition result to the [sidebar test host](../../Pane/test_pane.js) twice, once in Automatic mode and once in US mode. The mock counts calls to insert at a simulated empty destination. It does not access Excel or the system clipboard. `readSeconds` covers recognition only. Use a different work directory for each run you want to keep.

## Optional holdout

Use `--holdout` on all three commands to run a separate set of **five additional excerpts, 102 source amounts, and seven images**. The holdout uses different tables from four of the same reports, so individual figures may recur. Report the two sets separately. An improvement on either set does not establish performance on new issuers.

| Source | PDF page | Excerpt | Amounts |
| --- | ---: | --- | ---: |
| Apple 2023 | 38 | Net sales by product and service | 18 |
| Walmart 2024 | 57 | Comprehensive income | 37 |
| Coca-Cola 1970 | 7 | Earned surplus | 10 |
| Coca-Cola 1970 | 10 | Source of working capital | 18 |
| Kellogg 2001 | 38 | Long-term debt | 19 |

Both modern tables are rendered at 150 and 85 dpi, giving 55 scored amounts per resolution. The three archival scans add 47 amounts. The [holdout references](holdout/cases.json) were transcribed from the source images and checked against their printed totals. The [image hashes](holdout/image-hashes.json) let you compare your rendering with the reference files.

After staging the helper, use a fresh work directory and reuse the PDF cache from the default run.

```sh
set -e
source Pane/python.sh
dist/filing-tools/bin/python Tests/PublicFilings/prepare.py --holdout --work dist/filings-holdout --sources dist/filings/sources
"$PYTHON" -I -B -S Tests/PublicFilings/benchmark.py --holdout --work dist/filings-holdout
"$PYTHON" -I -B -S Tests/PublicFilings/score.py --holdout --work dist/filings-holdout --json dist/filings-holdout/scores.json
```

To prepare just the holdout from scratch, replace `--sources dist/filings/sources` with `--download`. Only the four required PDFs are fetched. With `--holdout`, the scorer uses the [holdout map](holdout/layout.json) unless you supply `--layout`.

## Optional check on two additional issuers

Use `--issuers` separately from `--holdout`. The [four excerpts](issuers/cases.json) cover operating results and assets from [Amazon 2024](https://s2.q4cdn.com/299287126/files/doc_financials/2025/ar/Amazon-2024-Annual-Report.pdf) (PDF pages 49 and 51), plus comprehensive income and equity from [Microsoft 2023](https://www.microsoft.com/investor/reports/ar23/index.html) ([PDF copy](https://www.annualreports.com/HostedData/AnnualReportArchive/m/NASDAQ_MSFT_2023.pdf), pages 45 and 48). The same 122 amounts appear at 150 and 85 dpi, giving eight images. Both reports are digital. The references were transcribed before OCR and checked against the printed totals.

```sh
set -e
source Pane/python.sh
dist/filing-tools/bin/python Tests/PublicFilings/prepare.py --issuers --work dist/filings-issuers --download
"$PYTHON" -I -B -S Tests/PublicFilings/benchmark.py --issuers --work dist/filings-issuers
"$PYTHON" -I -B -S Tests/PublicFilings/score.py --issuers --work dist/filings-issuers --json dist/filings-issuers/scores.json
```

In the initial 150 dpi Amazon assets run, the 2024 header landed above the currency symbol, one column left of the amounts. The [map](issuers/layout.json) scores the two columns of amounts. The additional check below catches misplaced year headers even if every number is correct.

## Check entire public tables

After the benchmark, run [score_tables.py](score_tables.py) against the saved outputs. This requires no additional OCR, downloads, or Excel access. Use only the commands for the sets you prepared.

```sh
source Pane/python.sh
"$PYTHON" -I -B -S Tests/PublicFilings/score_tables.py --work dist/filings --json dist/filings/tables.json
"$PYTHON" -I -B -S Tests/PublicFilings/score_tables.py --holdout --work dist/filings-holdout --json dist/filings-holdout/tables.json
"$PYTHON" -I -B -S Tests/PublicFilings/score_tables.py --issuers --work dist/filings-issuers --json dist/filings-issuers/tables.json
```

The [main](references.json), [holdout](holdout/references.json), and [additional issuer](issuers/references.json) references cover all 25 public excerpts and 41 images. Each label corresponds to one amount row in its set’s `cases.json`. Section keys identify the next one-based amount row, and `dollars` lists the amount rows with a printed dollar sign in each year column. A `null` source amount indicates a printed dash. Only visible information counts. The Apple cash flow crop starts below its year headings.

- `complete` and `attemptsWithMisses` retain the existing numeric definitions. `fullTables` also requires the expected year and date over each amount column, period and scale text, ordered sections, row labels, footnote markers, dashes, currency symbols, and no unexpected nonempty cells
- `attemptsWithTableErrors` counts simulated Auto-insert calls failing any of those checks, including numeric misses. Inspect `problems` in the JSON file to distinguish a missing caption from a wrong amount. A single discrepancy can affect several counters. Failed reads and missing mapped rows or columns fail the table check
- The check uses the typed grid and compares currency symbols in the pane input before conversion removes them. It tolerates blank separators, wrapped labels, case differences, equivalent apostrophes and dashes, whitespace, and trailing dot leaders on the 1970 statements. It does not compare visual formatting or verify the workbook after insertion

### Archived 1.9.0 comparison

For archived runs, supply the corresponding [main](layout-1.9.0.json), [holdout](holdout/layout-1.9.0.json), or [additional issuer](issuers/layout-1.9.0.json) map to either scorer (e.g., `--layout Tests/PublicFilings/issuers/layout-1.9.0.json` with `--issuers`). Current maps allow an extra heading row where the reader recovered a caption and a second row where the 150 dpi Apple sales excerpt split dates from years. Only the grid coordinates changed. Source amounts and year order remain fixed.

| Automatic mode in 1.9.0 | Main | Holdout | Additional issuers |
| --- | ---: | ---: | ---: |
| Images | 26 | 7 | 8 |
| All amounts correct and numeric | 23 | 6 | 7 |
| All content checks passed | 3 | 0 | 4 |
| Simulated Auto-insert calls | 6 | 0 | 2 |
| Calls with a numeric miss | 0 | 0 | 0 |
| Calls with any content mismatch | 6 | 0 | 0 |

Of eight simulated writes, five omitted a period heading and one omitted a section title. One of the five also lost two printed dashes. Both Microsoft comprehensive income images passed every check. These are retrospective checks on development examples. The references were reviewed against public images after the 1.9.0 results were available.

## Synthetic financial suite

Run this suite independently of PDF preparation. It uses the same staged reader, Node.js host, and timing boundary as the public sets. The [generator](../benchmark_financial.py) creates 12 types of financial tables with 10 renderings each. Each image uses different figures, with two to four years in ascending or descending order. The [Swift renderer](../render_financial.swift) uses standard Mac fonts, grids, horizontal rules, plain and banded rows, JPEG compression, and slight rotation. These are synthetic images, including those with simulated scan artifacts.

Use the [normal Mac build tools](../../docs/INSTALL.md#dependencies), Node.js 20 or later, and a fresh work directory. Skip staging if you have already built this checkout.

```sh
set -e
source Pane/python.sh
./Pane/stage.sh
"$PYTHON" -I -B -S Tests/benchmark_financial.py --root dist/pane/stage --work dist/financial
```

Use `--limit 2` for a smoke test or `--render-only` to inspect the images without recognition. Rendering does not access the network, Excel, or the clipboard. The optional reader configuration depends on the chosen `--root`. To test just the references and scorer, run `python3.13 -I -B -S Tests/test_benchmark_financial.py`.

The inputs cover income, balance sheets, cash flow, allowances, expenses, euro amounts with decimal commas, yields, production costs, per-share figures, rounded revenue, returns, and leases. Cash and allowance balances carry forward across years. The rounded revenue tables show independent rounding, so each printed total differs by one from the sum of its printed components. Only the **printed** amount receives credit.

Compare `images/`, `references.json`, `images.json` (SHA-256 digests), and `outputs/` under the work directory. Figures are reproducible from the named seeds. Rendering can vary by macOS or font version. The runner passes only pixels to the reader. It writes the aggregate and per-image results for Automatic mode to `scores.json`.

- `typed` requires an exact signed Excel number at the original row and column and a matching percentage flag. For example, 4.105% must produce 0.04105 with that flag. Currency formatting is outside this score
- `wrongNumber`, `text`, and `missing` count all other outcomes. A failed read leaves every amount in the denominator. A shifted figure is scored at its actual output position, without realignment
- `layoutErrors` counts images with a changed grid size, a split, or no table. `complete` requires the correct dimensions and every amount correct. `attemptsWithMisses` counts simulated insertions that failed this test
- `labelErrors` counts exact text mismatches in headings and row labels, including case changes. `attemptsWithLabelErrors` records simulated insertions with any such mismatch. Both are separate from numeric accuracy
- `typedOrange`, `otherOrange`, and `orange` measure preview warnings as in the public sets. Median and maximum seconds cover recognition only

## Review queue comparison

**Release 1.8.0** produced 406 orange flags across 41 images, compared with 694 in 1.7.1. Correct numbers flagged for review fell from 456 to 224. Of 1,074 labeled positions, 1,043 received the correct Excel number (97.1%), 10 held matching text, 20 held other text, and one was missing. No labeled position received an incorrect number. Seven more values became numbers in the 85 dpi Walmart comprehensive income excerpt after the signed attribution check. Five of the seven retained an OCR warning.

Median recognition time was 2.15 seconds after model preparation, with a maximum of 3.82 seconds. Four images used fallback. Four were eligible for simulated Auto-insert, all with their mapped numbers correct. The other 37 required review. The reported times exclude Excel writes. This is a development benchmark, not an independent estimate of accuracy on new documents.

### Intermediate runs

All runs used the same Mac with PP-OCRv5 enabled, Automatic mode, a simulated Excel host, and all 41 images above. Counts cover all table blocks after conversion checks. Orange flags count OCR differences in the preview. Separate numeric warnings may also mark a cell. The first development pass changed the review queue. The second improved the crops and allowed individually verified amounts to clear in partially checked tables.

| Measure | 1.7.1 | First pass | Second pass, first run | Second pass, repeat |
| --- | ---: | ---: | ---: | ---: |
| Orange flags across all cells | 694 | 509 | 426 | 412 |
| Correct numeric amounts flagged orange | 456 | 317 | 224 | 225 |
| Other labeled amounts flagged orange | 25 | 25 | 33 | 25 |
| Correct numbers out of 1,074 labeled amounts | 1,036 | 1,036 | 1,027 | 1,036 |
| Wrong numbers in labeled positions | 0 | 0 | 0 | 0 |
| Images using fallback | 4 | 4 | 5 | 4 |
| Images eligible for Auto-insert | 2 | 2 | 4 | 4 |
| Auto-insert attempts with missed reference amounts | 0 | 0 | 0 | 0 |

The second pass took a median of 2.10 seconds on the first run and 2.02 seconds on the repeat, after Vision preparation and before Excel writes. The first run used fallback on one extra image, the 85 dpi Walmart comprehensive income excerpt. Nine more amounts stayed as text. The pane blocked Auto-insert on that image in both runs.

On the repeat, 17 reference positions matched as text, 20 contained other text, and one was missing. Comparing the repeat with the first development pass, 95 correct numbers lost their orange flags and three gained flags. All mapped numeric values matched between those runs. The Apple and Meta assets excerpts became eligible for Auto-insert. Check headings separately because the score only covers labeled amounts. These examples informed development and cannot predict error rates on new documents.

## 1.7.0 development results

On the same Mac, we compared the five-second recognition limit with a 9.8-second experiment across all three sets. The experiment allowed up to 6.7 seconds for the main Vision request instead of 2.1 seconds. Both runs used Automatic number conversion and the optional reader. The 41 images cover 25 distinct excerpts and 625 source amounts. Rendering the 16 digital excerpts twice produces 1,074 amount positions in all.

| Measure | 1.6.1 | 1.7.0 candidate | Longer trial |
| --- | ---: | ---: | ---: |
| Correct Excel numbers | 1,034 | 1,036 | 1,036 |
| Incorrect Excel numbers | 2 | 0 | 0 |
| Correct amounts left as text | 17 | 17 | 17 |
| Other text or missing | 21 | 21 | 21 |
| Images with all scored amounts correct | 29 | 30 | 30 |
| Simulated automatic insertions | 2 | 2 | 2 |
| Median recognition time | 2.15 s | 2.09 s | 2.20 s |
| Slowest recognition | 6.28 s | 4.14 s | 8.47 s |

Timing covers local image recognition after model preparation and excludes Excel writes. These images informed development. Results can change with model readiness, hardware, and layout. Across the two candidate runs, the Apple sales images missed one year heading each, and one Amazon heading was misplaced. Only two images qualified for simulated automatic insertion. Review dates, labels, and scales before relying on a financial import.

## Results on one Apple M1 Pro

Both runs used Automatic number conversion with the optional reader enabled. Only amounts in the expected positions with the correct sign and type count as correct. Text, missing cells, and incorrect numeric proposals all count against the score.

| Measure | Original 1.6.0 | Original 1.6.1 | Holdout 1.6.0 | Holdout 1.6.1 |
| --- | ---: | ---: | ---: | ---: |
| Correct numbers | 650 / 673 | 658 / 673 | 117 / 157 | 135 / 157 |
| Correct amounts left as text | 6 | 6 | 28 | 11 |
| Other text or missing | 17 | 9 | 11 | 10 |
| Incorrect numbers | 0 | 0 | 1 | 1 |
| Images with all scored amounts correct | 18 / 26 | 20 / 26 | 3 / 7 | 4 / 7 |
| Images using fallback | 3 | 3 | 1 | 1 |
| Simulated insertions | 1 | 1 | 0 | 0 |
| Median recognition time | 2.30 s | 2.14 s | 2.18 s | 2.17 s |

The original set informed development. The separate excerpts come from the same reports. In both holdout runs, the fallback reader proposed 78,822,222 for a printed dividend of 75,822,222 on a 1970 report. The pane stopped for review. Even the better aggregate score leaves material errors possible. Forcing US formatting produced five incorrect numbers on the original set in 1.6.1.

Timing starts after model preparation and excludes Excel writes. A separate cold-start trial used fallback across the original set and produced different table layouts, so the standard coordinates could not score it. In a cold-start synthetic test, five incorrect numbers appeared across 23 images. When the pane says **Image fallback**, verify the readings or retry after Vision is ready.

## Check alignment before interpreting results

Compare `images/NAME.png` with `outputs/NAME.json` under the work directory, especially `automatic.request.cells`. The [default map](layout.json) tracks the reviewed positions. In 1.9.0 the lower-resolution cash flow statement from Meta preserves the date heading and the first line of the wrapped adjustment label. It uses the same 20-row layout as the full-size image. Earlier versions used 18 rows for this excerpt. Its reference figures and year columns are unchanged. For the older baseline, use `--layout Tests/PublicFilings/layout-1.5.0.json`. The scorer rejects changed dimensions, changed table splits, repeated coordinates, and mixed runs. It cannot detect semantic row shifts that preserve the same dimensions.

If a layout differs, copy `layout.json` into the work directory and update the affected entries after inspecting the image and proposed grid. Keep the reference amounts unchanged. `shape` gives the full grid height and width, and `blocks` lists those dimensions for each detected table before stacking. `rows` and `columns` map source amount rows and year columns to one-based grid positions, including any separator rows. Use `null` for a lost or merged position. Never join fragments or move an amount to improve a score. Rerun `score.py` with `--layout dist/filings/layout.json`.

- `typed` counts exact signed numeric matches without a percentage flag. `rightText` counts correctly preserved amounts held as text
- `wrongNumber` counts incorrect numeric values or percentage flags. `otherText` and `missing` count other strings and absent values. A failed scan counts all its amounts as missing
- `complete` counts images with every scored amount correct and numeric. `attempts` counts mock insert calls. `attemptsWithMisses` counts calls on images with at least one amount that was wrong, absent, or left as text
- `readFailures` counts images with no table. `fallbackImages` counts images where at least one table used two Tesseract passes without Vision. Report these alongside accuracy, since machine load and model preparation can change both
- Each new replay records `automatic.orange` and `us.orange` in the output JSON. These are zero-based row and column pairs for orange preview cells, including blank rows between stacked tables. The scorer reports the total as `orange`, the subset on correct numeric amounts as `typedOrange`, and the subset on all other mapped amounts as `otherOrange`. The last two counts exclude headers and unscored cells. The summary omits these columns if any image lacks preview data. Excel highlights can also include separate number warnings
- Source dashes, headers, row labels, footnotes, and extra cells outside mapped positions do not contribute to the amount score. Even a fully correct amount score does not verify the whole worksheet

To test both scorers without any documents or OCR, run the following from the repository root.

```sh
python3.13 -I -B -S Tests/PublicFilings/test_score.py
python3.13 -I -B -S Tests/PublicFilings/test_score_tables.py
```
