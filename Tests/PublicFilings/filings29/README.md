# Independent annual report tables, collection 29

The [test manifest](financial-test.json) fixes 50 excerpts from 32 public annual reports. These issuers are new to the financial benchmark. The selection deliberately includes wrapped labels, section headings, and dates split across lines. There is no development split.

Freeze the reader and [scorer](../independent.py) before evaluating these cases. Compare versions on the same images and group by issuer when estimating uncertainty. If a reader changes in response to these results, use this collection for regression testing only.

| Coverage | Count |
| --- | ---: |
| Tables with two or three heading rows | 38 |
| Tables with a separate heading above each year | 9 |
| Tables with a wrapped label, including section titles | 25 |
| Tables with section headings | 32 |
| Tables with multi-row headings, wraps, and sections together | 16 |
| Tables with three annual periods | 29 |
| Tables with negative amounts | 37 |
| Numeric targets | 976 |
| Negative targets | 245 |
| Explicit percentage targets | 21 |
| Printed dashes, scored as text | 44 |

## Reproduce the sample

Download the linked reports below into `dist/filings29-reports/` using the listed filenames. Run these commands from the project root. Only the rebuild needs PDFs and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings29/test_filings29.py
python3.13 -IBS Tests/PublicFilings/filings29/rebuild.py \
  --sources dist/filings29-reports --work dist/filings29-test
(cd dist/filings29-test && shasum -a 256 -c LOCK.sha256)
```

Choose a fresh output directory. The [shared extractor](../filings23/rebuild.py) checks every local PDF, reference grid, and rendered PNG and verifies both indexes before writing the dataset. Changes to a report, installed fonts, or the renderer may cause a mismatch. The SHA-256 digest of `LOCK.sha256` is `c609f445ade4e4a77955494b2bdc5af3610712fa4b34331228d5e99b606c5e6b`. Keep the downloads and generated files outside Git.

## Selection and limits

We took uppercase alphabetic tickers from the first 15 pages of the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/), excluding prior ticker and report IDs. We sorted candidates by the SHA-256 of `LocalTable filings29/` followed by the ticker. This snapshot records the first 95 candidates because rankings and file availability change.

SN, AVA, WTRG, GM, LSTR, PSA, EXP, PAY, VTRS, VCTR, CELC, BOX, ALAB, GGG, VOYA, POWL, SARO, PENG, RMD, PCAR, MGY, MRSH, TWST, SLDE, OUT, MIAX, BG, WRB, PJT, SLM, MCD, CRDO, GME, OZK, FTAI, KRC, SPG, TRNO, WDFC, HSY, PYPL, RVTY, CBRS, ORLY, ULS, VNT, COKE, VSNT, ABG, ARXS, FCNCA, BE, RGEN, HURN, AIT, WH, CSX, NVR, DOX, ADUS, MRVL, OGN, CME, DAN, GAP, ET, SM, RNG, GIS, ELF, NTCT, NOVT, RCUS, PEP, CNX, OCTV, GFF, DFTX, EME, RVMD, SYF, FHI, FULT, CIEN, LOAR, SWKS, PEG, SKT, TARS, BRX, INTA, PINS, BA, MMED, CUZ

Of those candidates, 44 returned a 2024 PDF within the 21 MB download limit and request timeout. We removed five historical issuer matches identified by name and set aside Coca-Cola Consolidated to avoid potential overlap with earlier Coca-Cola material. Another six reports lacked an eligible table or had ambiguous headings. The final set has one excerpt from every remaining report and a second from the first 18 in the listed order.

- Use one excerpt per page with a single label column, two or three comparable years ending in 2024, and three to ten populated rows. A crop can show part of a longer statement
- For each first excerpt, prefer likely wraps or separate heading cells above each year, then sections, multi-row headings, currency with percentages, and negatives. For a second excerpt, favor a different number of periods and a change in section structure. Break ties in document order
- Compare pairs of nonzero magnitudes for the first two years. Exclude a table when at least two pairs repeat and cover at least 40% of the smaller set. Within one report, also compare values rescaled by 1,000 and rounded to zero through three decimal places
- Reject ambiguous percentage scales, unsupported numeric syntax, extra label columns, incomplete rows, and clipped text. Resolve heading spans and wrapped rows using the source pages alone. Selection and verification used no OCR or reader results

This is a targeted sample of English-language digital tables using US number formats. Some reports include proxy materials or annual highlights. A crop can omit a preceding caption, note, or scale. Complete numeric rows favor regular layouts. The sample cannot estimate typical error rates for whole pages, sparse tables, other locales, photographs, or scanned paper.

## How we verified the references

The manifest records pixel rectangles at 110 dpi, with left offset, top offset, width, and height. The zero-based `start` identifies the year line. The `lineCount` includes the year line and following physical lines. A `before` array assigns word counts by column on the preceding line. In Penguin Solutions, page 70, `[0, 2, 2, 2]` places each August date above the appropriate year. A `unit` line below the years also counts as a heading. Indices in `joins` are relative to the year line. They join a continuation to its preceding label while keeping the amounts on the completed row.

Each heading that spans several value columns starts in the first of those columns. Section labels keep their own rows. Printed footnote markers remain with labels. Empty spacer lines and decorative dot leaders are omitted. Dashes remain distinct from zeros and blanks. An explicit percent sign changes a number's scale.

Poppler word boxes and a second extraction in layout mode agreed on the complete text of each clip. During preparation we independently checked the text at each cell position using MuPDF 1.26.5. After normalizing whitespace, Unicode, and dot leaders, all 1,669 nonempty reference cells agreed, including 1,020 figures and dashes. We inspected every rendered crop for clipping, label placement, column alignment, and heading spans.

An additional PDFKit check matched the normalized character counts of 49 of 50 complete crops. On EMCOR page 89, PDFKit exposed only an object placeholder. Two individual text selections on Applied Industrial Technologies page 42 were incomplete even though the full crop matched. We retained both excerpts after checking the rendering and both other parsers. Shared PDF text-layer errors can still affect these checks. The offline rebuild uses Poppler alone.

## Source reports

The companies published these reports. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to each report remain with its owner. PDF page numbers start at one and include covers.

| Report | Local filename | Pages in sample order |
| --- | --- | --- |
| [SharkNinja](https://companiesmarketcap.com/annual-reports/91687.ar.en.2024.pdf) | `SN.pdf` | 82, 168 |
| [General Motors](https://companiesmarketcap.com/annual-reports/220.ar.en.2024.pdf) | `GM.pdf` | 102, 77 |
| [Public Storage](https://companiesmarketcap.com/annual-reports/337.ar.en.2024.pdf) | `PSA.pdf` | 17, 93 |
| [Eagle Materials](https://companiesmarketcap.com/annual-reports/7633.ar.en.2024.pdf) | `EXP.pdf` | 62, 69 |
| [Victory Capital](https://companiesmarketcap.com/annual-reports/793.ar.en.2024.pdf) | `VCTR.pdf` | 121, 115 |
| [Box, Inc.](https://companiesmarketcap.com/annual-reports/7850.ar.en.2024.pdf) | `BOX.pdf` | 199, 189 |
| [Powell Industries](https://companiesmarketcap.com/annual-reports/1437.ar.en.2024.pdf) | `POWL.pdf` | 49, 57 |
| [StandardAero](https://companiesmarketcap.com/annual-reports/126262.ar.en.2024.pdf) | `SARO.pdf` | 94, 60 |
| [Penguin Solutions](https://companiesmarketcap.com/annual-reports/131541.ar.en.2024.pdf) | `PENG.pdf` | 70, 77 |
| [PACCAR](https://companiesmarketcap.com/annual-reports/323.ar.en.2024.pdf) | `PCAR.pdf` | 41, 70 |
| [Magnolia Oil & Gas](https://companiesmarketcap.com/annual-reports/3256.ar.en.2024.pdf) | `MGY.pdf` | 79, 67 |
| [Bunge Global](https://companiesmarketcap.com/annual-reports/24267.ar.en.2024.pdf) | `BG.pdf` | 112, 118 |
| [PJT Partners](https://companiesmarketcap.com/annual-reports/3360.ar.en.2024.pdf) | `PJT.pdf` | 56, 67 |
| [GameStop](https://companiesmarketcap.com/annual-reports/7527.ar.en.2024.pdf) | `GME.pdf` | 42, 47 |
| [Simon Property Group](https://companiesmarketcap.com/annual-reports/524.ar.en.2024.pdf) | `SPG.pdf` | 91, 141 |
| [Terreno Realty](https://companiesmarketcap.com/annual-reports/3476.ar.en.2024.pdf) | `TRNO.pdf` | 76, 73 |
| [PayPal](https://companiesmarketcap.com/annual-reports/42.ar.en.2024.pdf) | `PYPL.pdf` | 213, 176 |
| [O'Reilly Automotive](https://companiesmarketcap.com/annual-reports/320.ar.en.2024.pdf) | `ORLY.pdf` | 43, 41 |
| [Repligen](https://companiesmarketcap.com/annual-reports/1317.ar.en.2024.pdf) | `RGEN.pdf` | 111 |
| [Huron Consulting Group](https://companiesmarketcap.com/annual-reports/2066.ar.en.2024.pdf) | `HURN.pdf` | 45 |
| [Applied Industrial Technologies](https://companiesmarketcap.com/annual-reports/7968.ar.en.2024.pdf) | `AIT.pdf` | 42 |
| [Amdocs](https://companiesmarketcap.com/annual-reports/2651.ar.en.2024.pdf) | `DOX.pdf` | 115 |
| [Novanta](https://companiesmarketcap.com/annual-reports/1640.ar.en.2024.pdf) | `NOVT.pdf` | 83 |
| [Griffon](https://companiesmarketcap.com/annual-reports/7476.ar.en.2024.pdf) | `GFF.pdf` | 51 |
| [EMCOR Group](https://companiesmarketcap.com/annual-reports/3147.ar.en.2024.pdf) | `EME.pdf` | 89 |
| [Synchrony Financial](https://companiesmarketcap.com/annual-reports/369.ar.en.2024.pdf) | `SYF.pdf` | 7 |
| [Federated Hermes](https://companiesmarketcap.com/annual-reports/7595.ar.en.2024.pdf) | `FHI.pdf` | 74 |
| [Fulton Financial](https://companiesmarketcap.com/annual-reports/2144.ar.en.2024.pdf) | `FULT.pdf` | 149 |
| [Ciena](https://companiesmarketcap.com/annual-reports/7748.ar.en.2024.pdf) | `CIEN.pdf` | 89 |
| [Skyworks Solutions](https://companiesmarketcap.com/annual-reports/360.ar.en.2024.pdf) | `SWKS.pdf` | 113 |
| [Tanger](https://companiesmarketcap.com/annual-reports/6898.ar.en.2024.pdf) | `SKT.pdf` | 116 |
| [Brixmor Property Group](https://companiesmarketcap.com/annual-reports/7829.ar.en.2024.pdf) | `BRX.pdf` | 42 |
