# Public annual reports, collection 34

The [test manifest](financial-test.json) fixes 40 digital excerpts from 40 new issuers. They contain 691 numeric values and 25 printed dashes. We selected one excerpt per report and verified it against the source before OCR evaluation.

Freeze both readers and the [scorer](../independent.py) before comparing versions. Estimate uncertainty by issuer. If the results inform a change, use these cases for regression tests and evaluate the change on fresh reports.

| Coverage | Count |
| --- | ---: |
| Tables with one, two, or three heading rows | 12, 25, 3 |
| Shared caption above the annual periods | 23 tables |
| Separate dates above each year | 3 tables |
| Three annual periods | 28 tables |
| Section headings | 16 tables |
| Wrapped labels, including section titles | 8 across 6 tables |
| Values with grouping commas | 351 |
| Negative amounts | 182 across 27 tables |
| Values with decimal points | 125 |
| Explicit percentages in numeric columns | 0 |
| Printed dashes, scored as text | 25 |

## Reproduce the sample

Save the reports linked below to `dist/filings34-reports/` using the listed filenames. Run the following from the project root. Only the rebuild needs PDFs and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings34/test_filings34.py
python3.13 -IBS Tests/PublicFilings/filings34/rebuild.py \
  --sources dist/filings34-reports --work dist/filings34-test
(cd dist/filings34-test && shasum -a 256 -c LOCK.sha256)
```

Choose a fresh output directory. The [shared extractor](../filings23/rebuild.py) checks the source PDFs, reference grids, rendered PNGs, and both indexes before publishing the dataset. Report bytes, fonts, and renderer versions can change. Poppler warned of invalid font weights. Two builds still produced identical files, with a SHA-256 digest of `621371f44d93de1ff32ee2c45008a656c92b78b9afde1ed3d76b4cd34e9f97eb` for `LOCK.sha256`. Keep downloads and generated files outside Git.

## Selection and limits

We followed [collection 33](../filings33/), starting with uppercase alphabetic tickers from the first 18 pages of the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/). We screened earlier tickers and report IDs and excluded the published candidate lists of collections 28, 29, and 30. We also excluded the first 175, 160, and 75 candidates in the respective orders for collections 31, 32, and 33, including those screened beyond the published cutoffs.

We ranked the remaining 884 tickers by the SHA-256 of `LocalTable filings34/` followed by the ticker. Rankings and file availability change, so this list records the order through the final qualifying issuer.

EPAC, CPAY, NWL, RHP, AB, FSK, LASR, AA, PRKS, BDC, GOOG, HUBB, HESM, PHM, PDFS, BTSG, SITE, TPR, AKAM, MCRI, XNCR, CRI, AMAT, ALNT, CLDX, SGRY, UFCS, IEP, AMAL, POST, WMB, CARR, UHS, IRON, NWBI, FSLY, KGS, CVI, MDLZ, CRCL, BOOT, STWD, XZO, OGE, PLUG, PEN, CC, HUN, ROST, UI, WSFS, LIFE, RYAN, ATI, NYT, ABT, ASST, LYCA, AIZ, FLG, GEV, RLJ, CVNA, CELH, GMED, ZTS, MTRN, ANAB, LILA, NWS, TRUP, ARLO, PRLB, MLM, TRGP, IONS, SKWD, STAG, TYRA, RDW, WCN, VVV, OXY, APPF, NRG, UCB, UTI, AVLN, CLF, ANF, SUN, SHOO, WAY, ITRI, CAI, MAT, ALG, KLRA, PHIN, BWA

Of those 100 candidates, 48 returned 2024 annual report PDFs within the 21 MB transfer limit and 20-second timeout. Eight lacked an eligible table or failed the text checks. For future exclusions, the 45 further candidates screened in the same batch were CRWV, UHAL, NLST, FIZZ, PEBO, CWT, COIN, TWLO, HAS, ICUI, UNP, TTAM, NOG, EPR, SHC, DLTR, TNC, CNO, CSW, MEDP, BATRK, QLYS, CDRE, AMP, REZI, UNH, AUB, MFP, ZM, MQ, BETA, KVYO, FG, TJX, COR, SNA, PSN, SAIC, PRCH, SRCE, VOR, CAKE, FIX, TRLV, SNEX.

- Require one label column and two or three consecutive annual periods ending in 2024. Starting at the dates, take up to ten populated financial rows, allowing intervening section headings. Require at least three populated rows, five numeric values, and a dollar sign
- Rank candidate excerpts within a report by the SHA-256 of `LocalTable filings34/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the years, both in decimal. Take the first eligible excerpt that passes the checks
- Skip clipped text, intertwined prose, additional label columns, ambiguous amounts, and unsupported headings. The lease schedules on Chemours page 126 and BorgWarner page 127 both had extra classification columns. The United Fire Group crop ends before a second schedule, and the PulteGroup crop starts two pixels lower to exclude the prior caption
- Compare nonzero magnitudes in pairs across the first two periods. Skip a table when at least two distinct pairs repeat and cover at least 40% of the smaller set. No PNG digest, filename stem, or reference grid digest matched the 4,490 earlier cases

Issuer separation uses the reporting companies at the time of the statement. Corporate histories can overlap. For example, [PHINIA separated from BorgWarner in 2023](https://companiesmarketcap.com/annual-reports/80282.ar.en.2024.pdf#page=7). Both appear here, with different tables.

This sample covers digital annual reports in English with US number formats. Some crops show only the start of a longer statement and can omit a preceding caption, scale, or note. Requiring complete numeric rows, visible currency, and readable native text favors regular financial layouts. These results cannot establish performance on whole pages, sparse tables, other locales, photographs, or scanned paper.

## Reference checks

Each `crop` records the left offset, top offset, width, and height in pixels at 110 dpi. The `lineCount` includes the year line and subsequent physical lines. A `before` array assigns words by column on the immediately preceding line. Shared captions start in the first covered column. On Boot Barn page 81, `[0, 2, 2, 2]` places each month and day above its own year. A `unit` line below the dates also counts as a heading.

The `joins` indices count from the year line. Each continuation joins the preceding label while keeping its printed amounts in place. NRG Energy page 126 has a wrapped section heading and two wrapped row labels. Standalone section titles retain a row. Printed footnote markers remain with labels. Empty spacer lines and decorative dot leaders are omitted.

Poppler word boxes and a second extraction in layout mode agreed on the complete text of each clip. During preparation we independently checked MuPDF 1.26.5 character positions for every nonempty cell. All 1,176 physical entries matched after normalizing Unicode, whitespace, and dot leaders. The resulting grids have 1,168 nonempty cells after joining continuations.

Apple PDFKit matched 1,159 of the 1,176 entries. It omitted a letter in the AllianceBernstein label “USD Millions” and returned no text for the 16 entries on Assurant page 146. We checked these against the renderings and the other parsers. Only Poppler is needed to reproduce the references.

We inspected every crop for clipping, column alignment, heading spans, and wrapped labels. A separate transcription of the rendered numbers and dashes matched all 716 positions, including signs. For example, PulteGroup prints its Northeast expenses in parentheses. United Fire Group prints gross realized losses without negative signs. The references preserve both conventions and keep dashes distinct from zeros and blanks.

## Source reports

The issuers published these reports. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to each report remain with its owner. Page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [Newell Brands](https://companiesmarketcap.com/annual-reports/506.ar.en.2024.pdf) | `NWL.pdf` | 65 |
| [Ryman Hospitality Properties](https://companiesmarketcap.com/annual-reports/3430.ar.en.2024.pdf) | `RHP.pdf` | 72 |
| [AllianceBernstein](https://companiesmarketcap.com/annual-reports/8004.ar.en.2024.pdf) | `AB.pdf` | 2 |
| [United Parks & Resorts](https://companiesmarketcap.com/annual-reports/94837.ar.en.2024.pdf) | `PRKS.pdf` | 89 |
| [Belden](https://companiesmarketcap.com/annual-reports/7902.ar.en.2024.pdf) | `BDC.pdf` | 80 |
| [Hubbell](https://companiesmarketcap.com/annual-reports/7421.ar.en.2024.pdf) | `HUBB.pdf` | 190 |
| [PulteGroup](https://companiesmarketcap.com/annual-reports/517.ar.en.2024.pdf) | `PHM.pdf` | 62 |
| [PDF Solutions](https://companiesmarketcap.com/annual-reports/1501.ar.en.2024.pdf) | `PDFS.pdf` | 78 |
| [Akamai Technologies](https://companiesmarketcap.com/annual-reports/76.ar.en.2024.pdf) | `AKAM.pdf` | 88 |
| [Applied Materials](https://companiesmarketcap.com/annual-reports/100.ar.en.2024.pdf) | `AMAT.pdf` | 85 |
| [Allient](https://companiesmarketcap.com/annual-reports/91891.ar.en.2024.pdf) | `ALNT.pdf` | 50 |
| [Surgery Partners](https://companiesmarketcap.com/annual-reports/1049.ar.en.2024.pdf) | `SGRY.pdf` | 65 |
| [United Fire Group](https://companiesmarketcap.com/annual-reports/856.ar.en.2024.pdf) | `UFCS.pdf` | 81 |
| [Post Holdings](https://companiesmarketcap.com/annual-reports/3373.ar.en.2024.pdf) | `POST.pdf` | 92 |
| [Carrier Global](https://companiesmarketcap.com/annual-reports/7797.ar.en.2024.pdf) | `CARR.pdf` | 67 |
| [Universal Health Services](https://companiesmarketcap.com/annual-reports/390.ar.en.2024.pdf) | `UHS.pdf` | 139 |
| [Northwest Bancshares](https://companiesmarketcap.com/annual-reports/1646.ar.en.2024.pdf) | `NWBI.pdf` | 7 |
| [Kodiak Gas Services](https://companiesmarketcap.com/annual-reports/80260.ar.en.2024.pdf) | `KGS.pdf` | 90 |
| [Mondelēz International](https://companiesmarketcap.com/annual-reports/501.ar.en.2024.pdf) | `MDLZ.pdf` | 52 |
| [Boot Barn Holdings](https://companiesmarketcap.com/annual-reports/7854.ar.en.2024.pdf) | `BOOT.pdf` | 81 |
| [OGE Energy](https://companiesmarketcap.com/annual-reports/3331.ar.en.2024.pdf) | `OGE.pdf` | 60 |
| [Chemours](https://companiesmarketcap.com/annual-reports/3045.ar.en.2024.pdf) | `CC.pdf` | 130 |
| [Ryan Specialty](https://companiesmarketcap.com/annual-reports/72047.ar.en.2024.pdf) | `RYAN.pdf` | 102 |
| [ATI Inc.](https://companiesmarketcap.com/annual-reports/8008.ar.en.2024.pdf) | `ATI.pdf` | 63 |
| [The New York Times Company](https://companiesmarketcap.com/annual-reports/3297.ar.en.2024.pdf) | `NYT.pdf` | 116 |
| [Assurant](https://companiesmarketcap.com/annual-reports/105.ar.en.2024.pdf) | `AIZ.pdf` | 146 |
| [Flagstar Financial](https://companiesmarketcap.com/annual-reports/131467.ar.en.2024.pdf) | `FLG.pdf` | 117 |
| [GE Vernova](https://companiesmarketcap.com/annual-reports/95198.ar.en.2024.pdf) | `GEV.pdf` | 63 |
| [RLJ Lodging Trust](https://companiesmarketcap.com/annual-reports/3414.ar.en.2024.pdf) | `RLJ.pdf` | 46 |
| [Materion](https://companiesmarketcap.com/annual-reports/3274.ar.en.2024.pdf) | `MTRN.pdf` | 56 |
| [Trupanion](https://companiesmarketcap.com/annual-reports/896.ar.en.2024.pdf) | `TRUP.pdf` | 109 |
| [Ionis Pharmaceuticals](https://companiesmarketcap.com/annual-reports/2003.ar.en.2024.pdf) | `IONS.pdf` | 67 |
| [STAG Industrial](https://companiesmarketcap.com/annual-reports/3458.ar.en.2024.pdf) | `STAG.pdf` | 97 |
| [Waste Connections](https://companiesmarketcap.com/annual-reports/6747.ar.en.2024.pdf) | `WCN.pdf` | 132 |
| [NRG Energy](https://companiesmarketcap.com/annual-reports/317.ar.en.2024.pdf) | `NRG.pdf` | 126 |
| [Cleveland-Cliffs](https://companiesmarketcap.com/annual-reports/7729.ar.en.2024.pdf) | `CLF.pdf` | 84 |
| [Abercrombie & Fitch](https://companiesmarketcap.com/annual-reports/8051.ar.en.2024.pdf) | `ANF.pdf` | 37 |
| [Waystar](https://companiesmarketcap.com/annual-reports/94932.ar.en.2024.pdf) | `WAY.pdf` | 105 |
| [PHINIA](https://companiesmarketcap.com/annual-reports/80282.ar.en.2024.pdf) | `PHIN.pdf` | 9 |
| [BorgWarner](https://companiesmarketcap.com/annual-reports/119.ar.en.2024.pdf) | `BWA.pdf` | 11 |
