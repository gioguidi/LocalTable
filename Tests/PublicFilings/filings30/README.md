# Annual headers follow-up, collection 30

The [test manifest](financial-test.json) fixes 30 digital financial tables from 30 new issuers. Every crop has a printed caption or date above two or three annual periods. This is a separate follow-up to [collection 29](../filings29/). It tests whether results hold for annual tables with multi-row headings.

**Report this sample separately.** The focus on annual headings was chosen after the primary test design. Pooling the two samples would change the mix of layouts in the primary test. Freeze the readers and [scorer](../independent.py) before comparing versions on these same images. If results inform a change, reserve these cases for regression tests.

| Coverage | Count |
| --- | ---: |
| Shared heading above several years | 20 |
| Separate heading above each year | 10 |
| Three heading rows, including a unit line below the dates | 6 |
| Three annual periods | 18 |
| Section headings | 25 tables |
| Wrapped labels, including section titles | 11 tables |
| Both sections and wraps | 9 tables |
| Tables with negative amounts | 22 |
| Numeric targets | 593 |
| Negative targets | 141 |
| Explicit percentage targets | 25 |
| Printed dashes, scored as text | 51 |

## Reproduce the sample

Save the reports linked below in `dist/filings30-reports/` under the exact filenames shown. Run these commands from the project root. Only the rebuild needs PDFs and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings30/test_filings30.py
python3.13 -IBS Tests/PublicFilings/filings30/rebuild.py \
  --sources dist/filings30-reports --work dist/filings30-test
(cd dist/filings30-test && shasum -a 256 -c LOCK.sha256)
```

Choose a fresh output directory. The [shared extractor](../filings23/rebuild.py) checks all local PDFs, reference grids, rendered PNGs, and both indexes before publishing the dataset. Reports, fonts, or renderer versions can change. Poppler reported an invalid font weight while rebuilding these sources. Both builds produced byte-identical images and references. The SHA-256 digest of `LOCK.sha256` is `4844c4fb75404587c23d28330d8de44bb34e6e3e9ecf21e2647c36548ff6d331`. Keep the downloaded reports and generated files outside Git.

## How we chose the tables

We considered uppercase alphabetic tickers from the first 15 pages of the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/). We screened earlier ticker and report IDs and excluded the complete candidate lists of collections 28 and 29. We ranked the remaining tickers by the SHA-256 of `LocalTable filings30/` followed by the ticker. These are the candidates in order through the final qualifying issuer.

SEI, VIAV, NATL, COGT, NPO, EXR, GEN, ERIE, BOKF, NHC, DELL, DKS, BBIO, LFST, VECO, CNS, IDXX, MCK, IESC, CNA, CARG, GKOS, NXT, PS, PPC, ST, FTDR, KDP, KNF, KEX, RLI, DOCS, HCI, MBX, MDLN, MDGL, PECO, KMX, ASO, GBDC, SSB, PAA, DORM, MBGL, GS, KRG, GDDY, SAIL, SON, JXN, SCI, DAVE, GPGI, WAL, TREX, ARES, CORT, RGLD, COAG, HASI, FINN, AAP, AUGO, AVAV, BLTE, RBRK, BIO, INCY, MAIN, DXPE, PSUS, HR, GUNN, ELVN, ALLY, DDS, PVLA, FLY, MHO, DRI, COCO, CUBI, FBNC, CVBF, AROC, VAC, SONO, PR, HEI, VSXY, ARDT, MAA

Of those 92 candidates, 46 returned 2024 PDFs within the 21 MB transfer limit and 20-second timeout. We used the first 30 issuers with an eligible, verified excerpt. The remaining 16 reports lacked an eligible table or failed the native-text cross-check. The index and report availability can change. The manifest fixes the reports, page numbers, and rectangles used.

- Require a higher-level heading above the dates, one label column, two or three annual periods ending in 2024, and three to ten populated rows. A crop can show part of a longer statement
- Within each report, prefer separate upper headings for each period, then a third unit line, likely wraps, sections, percentages alongside currency, and negative amounts. Break ties in document order
- Exclude clipped or ambiguous text, additional label columns, unsupported numeric syntax, and repeated units that cannot be represented by the shared extractor. Keep dashes distinct from missing amounts and zeros
- Compare nonzero magnitudes in pairs across the first two years. Skip a table if at least two pairs repeat and cover at least 40% of the smaller set. Each company contributes one page
- Resolve wrapped lines, dates, and heading spans using the printed source before locking the sample. No OCR results or product outputs informed selection or annotation

These are English-language digital reports with US number formats. Some include proxy materials or annual highlights. We selected regular financial rows with two levels of period headings. Other layouts, whole pages, sparse tables, scans, and photos require separate evidence. Thirty issuers provide limited precision for estimates of uncommon errors.

## References and checks

Each `crop` records left offset, top offset, width, and height in pixels at 110 dpi. The zero-based `start` identifies the year line. The `lineCount` includes the year line and subsequent physical lines. A `before` array assigns word counts by column on the preceding line. In NCR Atleos on page 124, `[0, 4, 4, 4]` assigns the repeated four-word caption to each date. In Dell on page 56, `[0, 3, 0, 0]` anchors one caption over three dates. A `unit` line below the years also counts as a heading.

Indices in `joins` are relative to the year line. A continuation joins its preceding label without moving the amounts. Standalone section titles retain a row even when wrapped. We keep printed footnote markers and remove decorative dot leaders and empty spacer lines. Only an explicit percent sign changes a number's scale.

Poppler word boxes and a second extraction in layout mode agreed on the complete text of each clip. During preparation we checked every cell against native MuPDF 1.26.5 character positions and visually inspected every rendered crop for clipping, column alignment, and heading spans. All 1,069 nonempty cells matched after normalizing Unicode, whitespace, and dot leaders. This includes 644 figures and dashes.

Apple PDFKit also matched the normalized character counts of all 30 clips. Three individual selections were incomplete on M/I Homes page 53 and Marriott Vacations Worldwide page 61. The full rows matched on those pages. Two row selections on IDEXX page 120 included adjacent text, while the individual cells matched. These checks can share errors in the native PDF text layer. The offline rebuild uses Poppler alone.

## Source reports

Each company published its own report. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to each report remain with its owner. PDF page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [NCR Atleos](https://companiesmarketcap.com/annual-reports/91852.ar.en.2024.pdf) | `NATL.pdf` | 124 |
| [Enpro](https://companiesmarketcap.com/annual-reports/7610.ar.en.2024.pdf) | `NPO.pdf` | 92 |
| [BOK Financial](https://companiesmarketcap.com/annual-reports/2538.ar.en.2024.pdf) | `BOKF.pdf` | 157 |
| [Dell Technologies](https://companiesmarketcap.com/annual-reports/3094.ar.en.2024.pdf) | `DELL.pdf` | 56 |
| [Dick’s Sporting Goods](https://companiesmarketcap.com/annual-reports/3106.ar.en.2024.pdf) | `DKS.pdf` | 14 |
| [Cohen & Steers](https://companiesmarketcap.com/annual-reports/7714.ar.en.2024.pdf) | `CNS.pdf` | 76 |
| [IDEXX Laboratories](https://companiesmarketcap.com/annual-reports/245.ar.en.2024.pdf) | `IDXX.pdf` | 120 |
| [McKesson](https://companiesmarketcap.com/annual-reports/499.ar.en.2024.pdf) | `MCK.pdf` | 96 |
| [Glaukos](https://companiesmarketcap.com/annual-reports/3190.ar.en.2024.pdf) | `GKOS.pdf` | 79 |
| [Nextracker](https://companiesmarketcap.com/annual-reports/80048.ar.en.2024.pdf) | `NXT.pdf` | 103 |
| [Pilgrim’s Pride](https://companiesmarketcap.com/annual-reports/1463.ar.en.2024.pdf) | `PPC.pdf` | 134 |
| [Sensata Technologies](https://companiesmarketcap.com/annual-reports/6987.ar.en.2024.pdf) | `ST.pdf` | 54 |
| [Frontdoor](https://companiesmarketcap.com/annual-reports/2153.ar.en.2024.pdf) | `FTDR.pdf` | 48 |
| [Kirby Corporation](https://companiesmarketcap.com/annual-reports/7328.ar.en.2024.pdf) | `KEX.pdf` | 65 |
| [RLI Corp.](https://companiesmarketcap.com/annual-reports/3413.ar.en.2024.pdf) | `RLI.pdf` | 70 |
| [HCI Group](https://companiesmarketcap.com/annual-reports/3203.ar.en.2024.pdf) | `HCI.pdf` | 60 |
| [Madrigal Pharmaceuticals](https://companiesmarketcap.com/annual-reports/1820.ar.en.2024.pdf) | `MDGL.pdf` | 94 |
| [Phillips Edison & Company](https://companiesmarketcap.com/annual-reports/72048.ar.en.2024.pdf) | `PECO.pdf` | 44 |
| [Dorman Products](https://companiesmarketcap.com/annual-reports/2333.ar.en.2024.pdf) | `DORM.pdf` | 56 |
| [Goldman Sachs](https://companiesmarketcap.com/annual-reports/225.ar.en.2024.pdf) | `GS.pdf` | 129 |
| [Jackson Financial](https://companiesmarketcap.com/annual-reports/72158.ar.en.2024.pdf) | `JXN.pdf` | 70 |
| [Western Alliance Bancorporation](https://companiesmarketcap.com/annual-reports/2916.ar.en.2024.pdf) | `WAL.pdf` | 156 |
| [HA Sustainable Infrastructure Capital](https://companiesmarketcap.com/annual-reports/3196.ar.en.2024.pdf) | `HASI.pdf` | 158 |
| [Advance Auto Parts](https://companiesmarketcap.com/annual-reports/71.ar.en.2024.pdf) | `AAP.pdf` | 49 |
| [AeroVironment](https://companiesmarketcap.com/annual-reports/2726.ar.en.2024.pdf) | `AVAV.pdf` | 120 |
| [Healthcare Realty Trust](https://companiesmarketcap.com/annual-reports/3205.ar.en.2024.pdf) | `HR.pdf` | 78 |
| [M/I Homes](https://companiesmarketcap.com/annual-reports/3243.ar.en.2024.pdf) | `MHO.pdf` | 53 |
| [Archrock](https://companiesmarketcap.com/annual-reports/7962.ar.en.2024.pdf) | `AROC.pdf` | 104 |
| [Marriott Vacations Worldwide](https://companiesmarketcap.com/annual-reports/3270.ar.en.2024.pdf) | `VAC.pdf` | 61 |
| [Mid-America Apartment Communities](https://companiesmarketcap.com/annual-reports/298.ar.en.2024.pdf) | `MAA.pdf` | 67 |
