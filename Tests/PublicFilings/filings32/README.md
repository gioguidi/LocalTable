# Public annual reports, collection 32

The [test manifest](financial-test.json) fixes 32 excerpts from 32 new issuers. They contain 647 financial amounts. Each report contributes one table, selected and checked against the source before OCR evaluation.

Freeze the readers and [scorer](../independent.py) before comparing versions. Group by issuer for uncertainty estimates. If results inform a change, reserve these cases for regression tests.

| Coverage | Count |
| --- | ---: |
| Tables with one, two, or three heading rows | 12, 16, 4 |
| Shared caption above the annual periods | 18 tables |
| Separate dates above each year | 1 table |
| Three annual periods | 25 tables |
| Section headings | 21 tables |
| Wrapped labels, including section titles | 6 across 5 tables |
| Amounts with grouping commas | 362 |
| Negative amounts | 137 |
| Amounts with decimal points | 199 |
| Explicit percentages | 3 |
| Printed dashes, scored as text | 20 |

## Reproduce the sample

Save the reports linked below to `dist/filings32-reports/` using the listed filenames. Run the following from the project root. Only the rebuild needs PDFs and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings32/test_filings32.py
python3.13 -IBS Tests/PublicFilings/filings32/rebuild.py \
  --sources dist/filings32-reports --work dist/filings32-test
(cd dist/filings32-test && shasum -a 256 -c LOCK.sha256)
```

Choose a fresh output directory. The [shared extractor](../filings23/rebuild.py) checks the source PDFs, reference grids, rendered PNGs, and both indexes before publishing the dataset. Report bytes, fonts, and renderer versions can change. Poppler warned of invalid font weights. Two builds still produced identical files, with a SHA-256 digest of `ec0070275cbd76db71c8dc6cf8699841f722f603d5a96509c5eab4005fae5b62` for `LOCK.sha256`. Keep downloads and generated files outside Git.

## Selection and limits

We followed [collection 31](../filings31/), using uppercase alphabetic tickers from the first 18 pages of the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/). We screened earlier ticker and report IDs and excluded the published candidate lists of collections 28, 29, and 30. We also excluded the first 175 candidates in collection 31’s order, including 42 beyond its published cutoff that were screened in that run.

We ranked the remaining 1,119 tickers by the SHA-256 of `LocalTable filings32/` followed by the ticker. Rankings and file availability change, so this list records the order through the final qualifying issuer.

DXC, FND, SHAK, GEL, MPWR, CSR, CYTK, WSO, NSP, PGNY, THC, WHD, UVE, VSTS, BOH, QUBT, VFC, GPI, SBRA, INVX, RJF, GIC, ULTA, MWA, CTRE, WAB, CASH, TDY, AEO, CECO, CHYM, HROW, PEGA, NNI, AMPH, BURL, CRWD, TDS, REYN, CHD, SNDA, BY, ACCV, CACI, YOU, STOK, WKC, LNC, GPK, STLD, FNF, AOS, HQY, SUNB, UMBF, PFGC, AMBA, EXC, HLT, CVCO, GTES, CURB, PLUS, JMKE, JEF, DMLP, FELE, AADX, NEOG, WSC, STAA, VG, CQP, LPLA, APLD, DY, IBKR, LLYVA, MANE, XMTR, KTOS, BHVN, ASAN, CZR, TRU, VYLR, RDNT, FOX, KNTK, AVGO, LW, EYE, DYN, TALO, ARCB, BELFB, UNFI, ALK, SYRE, CW, BX, ALNY, FAF, TTEK, SOLS, ESAB, CHRW, VNOM, FANG, SCCO, MAR, WWD, MAIR, RAPP, ENR, RXRX, REPL, ETR, NI, AKR

Of those 120 candidates, 42 returned 2024 annual report PDFs within the 21 MB transfer limit and 20-second timeout. Ten reports lacked an eligible table or failed the text checks. Issuer separation uses the reporting companies at the time of the statement. For example, Marriott International appears here, and Marriott Vacations Worldwide appears in [collection 30](../filings30/).

- Require one label column and two or three consecutive annual periods ending in 2024. Starting at the dates, take up to ten populated financial rows, allowing intervening section headings. Require at least three populated rows, five numeric amounts, and a dollar sign
- Rank candidate excerpts within a report by the SHA-256 of `LocalTable filings32/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the years, both in decimal. Take the first eligible excerpt that passes the checks
- Skip clipped text, intertwined prose, additional label columns, ambiguous amounts, and unsupported headings. On NiSource page 123, an extra classification column disqualified the first candidate. On Teledyne page 74, the crop ends at the total before a new set of annual headings
- Compare nonzero magnitudes in pairs across the first two periods. Skip a table when at least two distinct pairs repeat and cover at least 40% of the smaller set. No PNG digest matched the 4,250 previous benchmark images

This sample covers English-language digital reports with US number formats. Some crops show only the start of a longer statement and can omit a preceding caption, scale, or note. Requiring complete numeric rows, visible currency, and readable native text favors regular financial layouts. Only Curtiss-Wright has explicit percentages. Results do not establish performance on whole pages, sparse tables, other locales, photographs, or scanned paper.

## Reference checks

Each `crop` records the left offset, top offset, width, and height in pixels at 110 dpi. The `lineCount` includes the year line and subsequent physical lines. A `before` array assigns words by column on the immediately preceding line. Shared captions start in the first covered column. On Shake Shack page 115, `[0, 2, 2]` places each month and day above its own year. A `unit` line below the dates also counts as a heading.

The `joins` indices count from the year line. Each continuation joins the preceding label while keeping its printed amounts in place. Standalone section titles retain a row. Printed footnote markers remain with labels. Empty spacer lines and decorative dot leaders are omitted. Only explicit percent signs change the scale.

Poppler word boxes and a second extraction in layout mode agreed on the complete text of each clip. During preparation we independently checked MuPDF 1.26.5 character positions for every nonempty cell, including the six separate lines later joined to their labels. All 1,073 physical entries matched after normalizing Unicode, whitespace, and dot leaders. The resulting grids have 1,067 nonempty cells, including 667 figures and dashes. We inspected every rendered crop for clipping, column alignment, heading spans, and wrapped labels.

Apple PDFKit also matched the normalized text of every nonempty cell in 31 crops. On Performance Food Group page 82, PDFKit returned no text for the selected region. We checked all 30 amounts against the rendering and both other parsers. Native parsers can share errors in the PDF text layer. Only Poppler is needed to reproduce the references.

## Source reports

The issuers published these reports. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to each report remain with its owner. Page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [Shake Shack](https://companiesmarketcap.com/annual-reports/6980.ar.en.2024.pdf) | `SHAK.pdf` | 115 |
| [Centerspace](https://companiesmarketcap.com/annual-reports/65257.ar.en.2024.pdf) | `CSR.pdf` | 57 |
| [Cytokinetics](https://companiesmarketcap.com/annual-reports/2387.ar.en.2024.pdf) | `CYTK.pdf` | 41 |
| [Watsco](https://companiesmarketcap.com/annual-reports/6746.ar.en.2024.pdf) | `WSO.pdf` | 34 |
| [VF Corporation](https://companiesmarketcap.com/annual-reports/392.ar.en.2024.pdf) | `VFC.pdf` | 95 |
| [Sabra Health Care REIT](https://companiesmarketcap.com/annual-reports/1266.ar.en.2024.pdf) | `SBRA.pdf` | 75 |
| [Raymond James Financial](https://companiesmarketcap.com/annual-reports/519.ar.en.2024.pdf) | `RJF.pdf` | 119 |
| [Mueller Water Products](https://companiesmarketcap.com/annual-reports/7231.ar.en.2024.pdf) | `MWA.pdf` | 63 |
| [Pathward Financial](https://companiesmarketcap.com/annual-reports/1748.ar.en.2024.pdf) | `CASH.pdf` | 132 |
| [Teledyne Technologies](https://companiesmarketcap.com/annual-reports/6876.ar.en.2024.pdf) | `TDY.pdf` | 74 |
| [CECO Environmental](https://companiesmarketcap.com/annual-reports/2496.ar.en.2024.pdf) | `CECO.pdf` | 91 |
| [Church & Dwight](https://companiesmarketcap.com/annual-reports/139.ar.en.2024.pdf) | `CHD.pdf` | 101 |
| [Byline Bancorp](https://companiesmarketcap.com/annual-reports/3037.ar.en.2024.pdf) | `BY.pdf` | 105 |
| [World Kinect](https://companiesmarketcap.com/annual-reports/80281.ar.en.2024.pdf) | `WKC.pdf` | 84 |
| [Steel Dynamics](https://companiesmarketcap.com/annual-reports/1087.ar.en.2024.pdf) | `STLD.pdf` | 95 |
| [HealthEquity](https://companiesmarketcap.com/annual-reports/6246.ar.en.2024.pdf) | `HQY.pdf` | 77 |
| [Performance Food Group](https://companiesmarketcap.com/annual-reports/7064.ar.en.2024.pdf) | `PFGC.pdf` | 82 |
| [Ambarella](https://companiesmarketcap.com/annual-reports/2655.ar.en.2024.pdf) | `AMBA.pdf` | 83 |
| [Cavco Industries](https://companiesmarketcap.com/annual-reports/2502.ar.en.2024.pdf) | `CVCO.pdf` | 84 |
| [ePlus](https://companiesmarketcap.com/annual-reports/2300.ar.en.2024.pdf) | `PLUS.pdf` | 51 |
| [Jefferies Financial Group](https://companiesmarketcap.com/annual-reports/7361.ar.en.2024.pdf) | `JEF.pdf` | 113 |
| [Neogen](https://companiesmarketcap.com/annual-reports/6090.ar.en.2024.pdf) | `NEOG.pdf` | 89 |
| [Interactive Brokers](https://companiesmarketcap.com/annual-reports/6163.ar.en.2024.pdf) | `IBKR.pdf` | 66 |
| [Xometry](https://companiesmarketcap.com/annual-reports/72162.ar.en.2024.pdf) | `XMTR.pdf` | 59 |
| [Curtiss-Wright](https://companiesmarketcap.com/annual-reports/7675.ar.en.2024.pdf) | `CW.pdf` | 16 |
| [First American Financial Corporation](https://companiesmarketcap.com/annual-reports/7588.ar.en.2024.pdf) | `FAF.pdf` | 42 |
| [Southern Copper](https://companiesmarketcap.com/annual-reports/6945.ar.en.2024.pdf) | `SCCO.pdf` | 54 |
| [Marriott International](https://companiesmarketcap.com/annual-reports/287.ar.en.2024.pdf) | `MAR.pdf` | 43 |
| [Woodward](https://companiesmarketcap.com/annual-reports/721.ar.en.2024.pdf) | `WWD.pdf` | 56 |
| [Entergy](https://companiesmarketcap.com/annual-reports/476.ar.en.2024.pdf) | `ETR.pdf` | 179 |
| [NiSource](https://companiesmarketcap.com/annual-reports/507.ar.en.2024.pdf) | `NI.pdf` | 117 |
| [Acadia Realty Trust](https://companiesmarketcap.com/annual-reports/8044.ar.en.2024.pdf) | `AKR.pdf` | 113 |
