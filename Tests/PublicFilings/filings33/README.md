# Annual report replication, collection 33

The [test manifest](financial-test.json) fixes 16 excerpts from 16 additional issuers. They contain 206 financial amounts. Each report contributes one table, selected and checked against the source before OCR evaluation.

**Report this replication separately from [collection 32](../filings32/).** Freeze the readers and [scorer](../independent.py) before comparing versions. Treat issuers as the independent observations. Once results inform a change, reserve these cases for regression tests.

| Coverage | Count |
| --- | ---: |
| Tables with one, two, or three heading rows | 4, 8, 4 |
| Shared caption above the annual periods | 10 tables |
| Separate headings above each year | 2 tables |
| Three annual periods | 7 tables |
| Section headings | 6 tables |
| Wrapped labels | 1 |
| Amounts with grouping commas | 140 |
| Negative amounts | 29 |
| Amounts with decimal points | 49 |
| Printed dashes, scored as text | 10 |

## Reproduce the sample

Save the reports linked below to `dist/filings33-reports/` using the listed filenames. Run the following from the project root. Only the rebuild needs PDFs and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings33/test_filings33.py
python3.13 -IBS Tests/PublicFilings/filings33/rebuild.py \
  --sources dist/filings33-reports --work dist/filings33-test
(cd dist/filings33-test && shasum -a 256 -c LOCK.sha256)
```

Choose a fresh output directory. The [shared extractor](../filings23/rebuild.py) checks the source PDFs, reference grids, rendered PNGs, and both indexes before publishing the dataset. Report bytes, fonts, and renderer versions can change. Poppler warned of invalid font weights. Two builds still produced identical files, with a SHA-256 digest of `942cc4a6ba68da44126c2b0213a133898a44f22682edaa50b12bb08397851934` for `LOCK.sha256`. Keep downloads and generated files outside Git.

## Selection and limits

We followed [collection 32](../filings32/), using uppercase alphabetic tickers from the first 18 pages of the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/). We screened earlier ticker and report IDs and excluded the published candidate lists of collections 28, 29, and 30. We also excluded the first 175 candidates in collection 31’s order and the first 160 in collection 32’s order, including candidates screened beyond their published cutoffs.

We ranked the remaining 959 tickers by the SHA-256 of `LocalTable filings33/` followed by the ticker. Rankings and file availability change, so this list records the order through the final qualifying issuer.

OMC, CSL, SRPT, FIGR, FRSH, IDA, IVZ, MATX, TTD, TECH, EXPO, JJSF, AXGN, PTON, TER, AM, SPB, MCHP, NTAP, MANH, HMN, VCEL, EE, BNY, ASTS, PK, SIRI, KYN, ASH, APAM, LAUR, CCI, HTH, NTST, HIMS, AVT, ATEX, DCI, TCBK, PRDO, ACMR, APA, VIR, CWK, MGNI, ONTO, VEEV, CRAI, HTFL, DSGR, FCN

Of those 51 candidates, 21 returned 2024 annual report PDFs within the 21 MB transfer limit and 20-second timeout. Four reports lacked an eligible table or failed the text checks. A comparison of other tables in the candidate reports identified an additional issuer overlap. We excluded Bank of New York Mellon (BNY), which had already appeared as BK in [collection 23](../filings23/).

- Require one label column and two or three consecutive annual periods ending in 2024. Starting at the dates, take up to ten populated financial rows, allowing intervening section headings. Require at least three populated rows, five numeric amounts, and a dollar sign
- Rank candidate excerpts within a report by the SHA-256 of `LocalTable filings33/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the years, both in decimal. Take the first eligible excerpt that passes the checks
- Skip clipped text, intertwined prose, additional label columns, ambiguous amounts, and unsupported headings. On FTI Consulting page 72, the extractor could not separate a title and unit line printed side by side. Page 96 was the next eligible excerpt
- Compare nonzero magnitudes in pairs across the first two periods. Skip a table when at least two distinct pairs repeat and cover at least 40% of the smaller set. No PNG digest matched the 4,410 previous benchmark images

This small replication covers English-language digital reports with US number formats, including proxy materials. Some crops show only the start of a longer statement and can omit a preceding caption, scale, or note. Requiring complete numeric rows, visible currency, and readable native text favors regular financial layouts. No table has explicit percentages. Results do not establish performance on whole pages, sparse tables, other locales, photographs, or scanned paper.

## Reference checks

Each `crop` records the left offset, top offset, width, and height in pixels at 110 dpi. The `lineCount` includes the year line and subsequent physical lines. A `before` array assigns words by column on the immediately preceding line. Shared captions start in the first covered column. On J&J Snack Foods page 63, `[0, 2, 2]` places each month and day above its own year. A `unit` line below the dates also counts as a heading.

The `joins` index counts from the year line. On Laureate Education page 100, a continuation joins the preceding label while keeping its printed amounts in place. The next section title retains a separate row. Printed footnote markers remain with labels. Empty spacer lines and decorative dot leaders are omitted. Dashes remain distinct from zeros and blanks.

Poppler word boxes and a second extraction in layout mode agreed on the complete text of each clip. During preparation we independently checked MuPDF 1.26.5 character positions and Apple PDFKit selections for every nonempty cell. All 378 physical entries matched after normalizing Unicode, whitespace, and dot leaders. The resulting grids have 377 nonempty cells, including 216 figures and dashes.

We inspected every rendered crop for clipping, column alignment, heading spans, and wrapped labels. PDFKit included three extra object placeholders in a whole-crop selection on Cushman & Wakefield page 112. Its individual cell selections matched. Native parsers can share errors in the PDF text layer. Only Poppler is needed to reproduce the references.

## Source reports

The issuers published these reports. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to each report remain with its owner. Page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [IDACORP](https://companiesmarketcap.com/annual-reports/7407.ar.en.2024.pdf) | `IDA.pdf` | 93 |
| [Matson](https://companiesmarketcap.com/annual-reports/3275.ar.en.2024.pdf) | `MATX.pdf` | 67 |
| [Bio-Techne](https://companiesmarketcap.com/annual-reports/6534.ar.en.2024.pdf) | `TECH.pdf` | 80 |
| [J&J Snack Foods](https://companiesmarketcap.com/annual-reports/1991.ar.en.2024.pdf) | `JJSF.pdf` | 63 |
| [Peloton](https://companiesmarketcap.com/annual-reports/1495.ar.en.2024.pdf) | `PTON.pdf` | 107 |
| [Manhattan Associates](https://companiesmarketcap.com/annual-reports/1807.ar.en.2024.pdf) | `MANH.pdf` | 66 |
| [Horace Mann Educators](https://companiesmarketcap.com/annual-reports/7429.ar.en.2024.pdf) | `HMN.pdf` | 94 |
| [Excelerate Energy](https://companiesmarketcap.com/annual-reports/3138.ar.en.2024.pdf) | `EE.pdf` | 101 |
| [Laureate Education](https://companiesmarketcap.com/annual-reports/1910.ar.en.2024.pdf) | `LAUR.pdf` | 100 |
| [NETSTREIT](https://companiesmarketcap.com/annual-reports/52499.ar.en.2024.pdf) | `NTST.pdf` | 79 |
| [TriCo Bancshares](https://companiesmarketcap.com/annual-reports/911.ar.en.2024.pdf) | `TCBK.pdf` | 102 |
| [Cushman & Wakefield](https://companiesmarketcap.com/annual-reports/7672.ar.en.2024.pdf) | `CWK.pdf` | 112 |
| [Onto Innovation](https://companiesmarketcap.com/annual-reports/7110.ar.en.2024.pdf) | `ONTO.pdf` | 163 |
| [Veeva Systems](https://companiesmarketcap.com/annual-reports/6768.ar.en.2024.pdf) | `VEEV.pdf` | 139 |
| [CRA International](https://companiesmarketcap.com/annual-reports/6386.ar.en.2024.pdf) | `CRAI.pdf` | 74 |
| [FTI Consulting](https://companiesmarketcap.com/annual-reports/7538.ar.en.2024.pdf) | `FCN.pdf` | 96 |
