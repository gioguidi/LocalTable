# Public annual reports, collection 36

The [frozen manifest](financial-test.json) covers one table excerpt from each of **20 additional issuers**. It contains 330 numeric targets in 133 populated financial rows, along with 14 printed dashes. Selection and verification used the printed tables and native PDF text. The recognition software played no part in either step.

Use these digital reports as a control alongside genuine paper scans. Compare readers on the same images and estimate uncertainty by issuer. After examining results, use this set for regression checks and reserve fresh reports for the next evaluation.

| Coverage | Count |
| --- | ---: |
| Tables with one, two, or three heading rows | 8, 10, 2 |
| Tables with three annual periods | 12 |
| Standalone section headings | 20 across 10 tables |
| Labels continued across lines | 2 in 2 tables |
| Values with thousands separators | 120 |
| Values with decimal points | 137 |
| Negative amounts | 54 across 11 tables |
| Explicit percentages | 17 across 3 tables |

## Reproduce the sample

Save the [source PDFs](#source-reports) under `dist/filings36-reports/` with the filenames below. Run the following from the project root using a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings36/test_filings36.py
python3.13 -IBS Tests/PublicFilings/filings36/rebuild.py \
  --sources dist/filings36-reports --work dist/filings36-test
(cd dist/filings36-test && shasum -a 256 -c LOCK.sha256)
```

Only the rebuild needs PDFs and Poppler. The [shared extractor](../filings23/rebuild.py) checks every PDF, reference grid, and image, then verifies both indexes before publishing the directory. Two runs produced byte-identical files. The SHA-256 digest of `LOCK.sha256` was `19528c652c199d595eb4b81911ec6560d1ff0c06b634f2059d8aa57aafe86877`. Report versions, fonts, and renderer changes can affect the digests. Keep downloads and generated images outside Git.

## Selection and limits

We followed [collection 35](../filings35/), taking uppercase alphabetic tickers from the first 18 pages of the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/). We screened earlier ticker and report IDs and excluded published candidates from collections 28 through 35. We also excluded the first 175, 160, 75, 145, and 85 candidates respectively in the selection orders for collections 31 through 35 to cover additional reports screened in those batches.

We ranked the remaining 654 tickers by the SHA-256 of `LocalTable filings36/` followed by the ticker. Rankings and availability can change. This list records the order through the final qualifying issuer.

VKTX, BOBS, WMS, AWR, QTWO, GRBK, NWN, LKQ, SCL, FLYW, AMC, RES, SYBT, WBI, BEN, IVT, ONC, SYNA, SNDR, TENB, TAP, AAON, PFG, MTX, CLX, ADI, USLM, UTHR, PLMR, CLH, AAT, TEM, DLB, DAR, PLSE, TRIN, W, PPTA, BLBD, CORZ, HE, RS, RLAY, AEE, PRIM, ACHR, SHW, PENN, ALGN, LOB, HLNE, SEB, EMR, LEGN, MP, FCX, CHRD, PAHC, WMK, LINE, DRS, MH, SSNC

Of those 63 candidates, 27 returned 2024 annual report PDFs under the 21 MB transfer ceiling. Requests that timed out after 20 seconds received one 65-second retry. Seven reports failed to yield an eligible excerpt. For future exclusions, the 17 further candidates screened in the same batch were NAVN, TTWO, CTVA, COHU, MMS, JBLU, ATRC, CLSK, DOCU, BCRX, ESQ, CAH, MORN, LFTO, CRVL, FFIN, OGS.

- Look for one label column and two or three consecutive annual periods ending in 2024. Starting at the dates, take up to ten consecutive populated financial rows, keeping intervening section headings. Require at least three populated rows, five numeric values, and a dollar sign
- Rank eligible excerpts by the SHA-256 of `LocalTable filings36/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the years, both in decimal. Take the first qualifying excerpt that passes the checks
- Skip clipped text, intertwined prose, additional label columns, ambiguous amounts, and unsupported headings. Include standalone dates, captions, and units when they form part of the table. On United States Lime & Minerals page 50 the line before the years was a sentence fragment, so the excerpt starts at the years
- Compare pairs of nonzero absolute amounts from the first two years. Skip a table if at least two distinct pairs recur and cover at least 40% of the smaller set. At NW Natural, page 125 triggered this conservative rule through two round-number pairs shared with an unrelated textbook table. We used the next qualifying excerpt on page 65
- Verify that none of the new image hashes or case names match the 4,850 previous benchmark images. Check normalized cell text against the 4,809 distinct previous reference grids. All 20 passed

The excerpts favor regular layouts with complete rows, visible currency, and readable native text. Some reports include proxy materials. The crops may omit a caption, unit, or note outside a table and may stop partway through a statement. These English-language reports use US number formats. Results have limited relevance to complete pages, other locales, sparse tables, or paper scans.

## Reference checks

Each `crop` records the left and top offsets, width, and height in pixels at 110 dpi. The `lineCount` includes the year line and subsequent physical lines. A `before` array assigns words by column on the immediately preceding line. A shared caption starts in the first covered column. The date row on Darling Ingredients page 92 has separate month and day headings. A `unit` line below the years counts as a heading.

The `joins` indices count from the year line. Darling Ingredients and Hamilton Lane each have a label continued on a second line. We joined the printed text and kept each line's amounts with that label. Footnote markers stay in their labels. Standalone section titles keep their rows. Empty spacers and decorative dot leaders are omitted. Dashes remain distinct from zeros and blanks.

We reviewed every rendered crop visually. Poppler word positions and a second extraction in layout mode agreed on each complete clip. MuPDF 1.26.5 character positions independently matched all 574 populated physical entries after aligning PDF page origins and normalizing Unicode, whitespace, and decorative dot leaders. The final grids contain 572 nonempty cells after the two label joins. MuPDF is optional for this additional verification and the reproducible build uses Poppler alone.

## Source reports

The issuers published these reports. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to each report remain with its owner. PDF page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [Advanced Drainage Systems](https://companiesmarketcap.com/annual-reports/8030.ar.en.2024.pdf) | `WMS.pdf` | 86 |
| [NW Natural Holdings](https://companiesmarketcap.com/annual-reports/7173.ar.en.2024.pdf) | `NWN.pdf` | 65 |
| [AMC Entertainment](https://companiesmarketcap.com/annual-reports/2936.ar.en.2024.pdf) | `AMC.pdf` | 121 |
| [RPC, Inc.](https://companiesmarketcap.com/annual-reports/3423.ar.en.2024.pdf) | `RES.pdf` | 43 |
| [Stock Yards Bancorp](https://companiesmarketcap.com/annual-reports/1080.ar.en.2024.pdf) | `SYBT.pdf` | 78 |
| [Schneider National](https://companiesmarketcap.com/annual-reports/3447.ar.en.2024.pdf) | `SNDR.pdf` | 80 |
| [Minerals Technologies](https://companiesmarketcap.com/annual-reports/7250.ar.en.2024.pdf) | `MTX.pdf` | 93 |
| [Analog Devices](https://companiesmarketcap.com/annual-reports/95.ar.en.2024.pdf) | `ADI.pdf` | 34 |
| [United States Lime & Minerals](https://companiesmarketcap.com/annual-reports/853.ar.en.2024.pdf) | `USLM.pdf` | 50 |
| [Palomar Holdings](https://companiesmarketcap.com/annual-reports/1526.ar.en.2024.pdf) | `PLMR.pdf` | 76 |
| [Clean Harbors](https://companiesmarketcap.com/annual-reports/7736.ar.en.2024.pdf) | `CLH.pdf` | 60 |
| [Darling Ingredients](https://companiesmarketcap.com/annual-reports/3087.ar.en.2024.pdf) | `DAR.pdf` | 92 |
| [Wayfair](https://companiesmarketcap.com/annual-reports/6744.ar.en.2024.pdf) | `W.pdf` | 79 |
| [Ameren](https://companiesmarketcap.com/annual-reports/88.ar.en.2024.pdf) | `AEE.pdf` | 149 |
| [Primoris Services Corporation](https://companiesmarketcap.com/annual-reports/1417.ar.en.2024.pdf) | `PRIM.pdf` | 106 |
| [Sherwin-Williams](https://companiesmarketcap.com/annual-reports/359.ar.en.2024.pdf) | `SHW.pdf` | 103 |
| [Hamilton Lane](https://companiesmarketcap.com/annual-reports/2080.ar.en.2024.pdf) | `HLNE.pdf` | 142 |
| [Seaboard Corporation](https://companiesmarketcap.com/annual-reports/2780.ar.en.2024.pdf) | `SEB.pdf` | 41 |
| [Freeport-McMoRan](https://companiesmarketcap.com/annual-reports/215.ar.en.2024.pdf) | `FCX.pdf` | 58 |
| [SS&C Technologies](https://companiesmarketcap.com/annual-reports/1099.ar.en.2024.pdf) | `SSNC.pdf` | 86 |
