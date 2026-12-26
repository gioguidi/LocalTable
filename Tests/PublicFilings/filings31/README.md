# Public annual reports, collection 31

This [test manifest](financial-test.json) fixes 40 digital tables from 40 new issuers. It contains 703 financial amounts. Each report contributes one excerpt. Selection and annotation used only the source documents, with no OCR or reader results.

Freeze the readers and [scorer](../independent.py) before comparing versions on these images. Group by issuer for uncertainty estimates. Once results inform a change, use this collection for regression testing.

| Coverage | Count |
| --- | ---: |
| Tables with one, two, or three heading rows | 11, 22, 7 |
| Tables with an upper caption shared across periods | 22 |
| Tables with individual dates split across lines | 6 |
| Tables with three annual periods | 26 |
| Tables with section headings | 21 |
| Wrapped labels | 6 across 4 tables |
| Amounts with grouping commas | 491 |
| Negative amounts | 91 |
| Amounts with decimal points | 91 |
| Explicit percentages | 12 |
| Printed dashes, scored as text | 53 |

## Reproduce the sample

Download the linked reports below to `dist/filings31-reports/` using the listed filenames. Run the following from the project root. Only the rebuild needs PDFs and Poppler. We used Python 3.13.18 and Poppler 26.12.0 on macOS.

```sh
python3.13 -IBS Tests/PublicFilings/filings31/test_filings31.py
python3.13 -IBS Tests/PublicFilings/filings31/rebuild.py \
  --sources dist/filings31-reports --work dist/filings31-test
(cd dist/filings31-test && shasum -a 256 -c LOCK.sha256)
```

Choose a fresh output directory. The [shared extractor](../filings23/rebuild.py) checks the source PDFs, reference grids, rendered PNGs, and both indexes before publishing the dataset. Changes in report bytes, fonts, or renderer versions can cause a mismatch. Two builds produced identical files. The SHA-256 digest of `LOCK.sha256` is `984a93f8f9fdffa0945e1fc3867d5820a5abb5ad0a28745bf7cea1ba3014a6c2`. Keep the downloads and generated files outside Git.

## How we selected the tables

We considered uppercase alphabetic tickers from the first 18 pages of the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/). We screened earlier ticker and report IDs and excluded the published candidate lists of collections 28, 29, and 30. We ranked the remaining 1,294 tickers by the SHA-256 of `LocalTable filings31/` followed by the ticker. Rankings and file availability change, so the list below records the order through the final qualifying issuer.

HTO, JPM, CVS, BHF, REAL, ORI, DINO, Q, BSM, PII, NLY, CBU, THRM, KSS, SYK, CVSA, HWKN, KRP, OBDC, AIN, CAR, NDSN, SRRK, HP, MDB, COLD, PBH, SKY, GNTX, ELV, EXPD, RPD, SLVM, LRN, WMG, RGTI, HLF, LMND, ENVA, NTNX, BRC, SFD, WULF, TTMI, QNT, PBI, HCC, ZD, MO, ADPT, PLTR, MS, CXW, PIPR, PAGP, ARR, IPAR, VMRK, NJR, MCHB, BUSE, AVNT, TH, IOVA, NBIX, SMTC, MSCI, SF, DG, FR, SMR, GNL, DFIN, CNOB, LOPE, SAIA, TW, ADRX, NOW, FIBK, RNST, VLY, GPOR, AGM, ALGT, CLMT, MRCY, PGEN, BL, LGND, ROAD, VNO, KIM, SPXC, IEX, OUST, DTE, CNXC, ROP, BLLN, AZO, CALY, FCF, CPB, RHI, EW, NVAX, MOD, LNT, DTM, WHR, VSAT, GLXY, SSMR, AMRX, WES, WWW, WAFD, TNL, EPAM, KWR, PTC, HWC, BILL, DK, LIND, FSS, LII, PFS, SVV, HTGC, BAND, LMAT

Of those 133 candidates, 56 returned 2024 annual report PDFs within the 21 MB transfer limit and 20-second timeout. We removed Dollar General, which appeared in an [earlier archival set](../archival/). Another 15 reports lacked an eligible table or failed the text checks.

- Look for one label column and two or three consecutive annual periods ending in 2024. Starting at the dates, take up to ten consecutive populated financial rows, allowing intervening section headings. Require at least three populated rows, five numeric amounts, and a dollar sign
- Rank candidate excerpts within a report by the SHA-256 of `LocalTable filings31/TICKER/PAGE/START`, using the one-based PDF page and the zero-based line index of the years, both in decimal. Take the first eligible excerpt that passes the checks
- Skip clipped text, intertwined prose, additional label columns, ambiguous amounts, and unsupported headings. On AutoZone pages 146 and 159, the first two candidates had separate week counts by year or an extra classification column
- Compare nonzero magnitudes in pairs across the first two periods. Skip a table when at least two distinct pairs repeat and cover at least 40% of the smaller set. No PNG digest matched the 4,050 previous benchmark images

This sample covers English-language digital reports with US number formats. Some crops show only the start of a longer statement and can omit a preceding caption, scale, or note. Requiring complete numeric rows, visible currency, and readable native text favors regular financial layouts. Only two tables contain explicit percentages. Results do not establish performance on whole pages, sparse tables, other locales, photographs, or scanned paper.

## How we checked the references

Each `crop` records the left offset, top offset, width, and height in pixels at 110 dpi. The `lineCount` includes the year line and subsequent physical lines. A `before` array assigns words by column on the immediately preceding line. Shared captions start in the first covered column. On WaFd page 122, `[2, 2, 2]` places a unit label on the left and a month and day above each year. A `unit` line below the dates also counts as a heading.

The `joins` indices count from the year line. Each continuation joins the preceding label while keeping its printed amounts in place. Standalone section titles retain a row. Printed footnote markers remain with labels. Empty spacer lines and decorative dot leaders are omitted. Only explicit percent signs change the scale.

Poppler word boxes and a second extraction in layout mode agreed on the complete text of each clip. During preparation we independently checked MuPDF character positions for every nonempty cell, including the six separate lines later joined to their labels. All 1,259 physical entries matched after normalizing Unicode, whitespace, and dot leaders. The resulting grids have 1,253 nonempty cells, including 756 figures and dashes. We inspected every rendered crop for clipping, column alignment, heading spans, and wrapped labels.

Apple PDFKit also matched the normalized character counts of 39 complete crops. On Altria page 85 it returned an object placeholder. On Nordson page 60 two individual selections were incomplete, though the row matched. We checked these values visually and verified that each closing balance reconciled to the printed movements. Native parsers can share errors in the PDF text layer. Only Poppler is needed to reproduce the references.

## Source reports

The issuers published these reports. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to each report remain with its owner. Page numbers start at one and include covers.

| Report | Local filename | PDF page |
| --- | --- | ---: |
| [JPMorgan Chase](https://companiesmarketcap.com/annual-reports/433.ar.en.2024.pdf) | `JPM.pdf` | 209 |
| [The RealReal](https://companiesmarketcap.com/annual-reports/959.ar.en.2024.pdf) | `REAL.pdf` | 98 |
| [HF Sinclair](https://companiesmarketcap.com/annual-reports/72312.ar.en.2024.pdf) | `DINO.pdf` | 124 |
| [Annaly Capital Management](https://companiesmarketcap.com/annual-reports/7978.ar.en.2024.pdf) | `NLY.pdf` | 84 |
| [Gentherm](https://companiesmarketcap.com/annual-reports/2111.ar.en.2024.pdf) | `THRM.pdf` | 80 |
| [Albany International](https://companiesmarketcap.com/annual-reports/8015.ar.en.2024.pdf) | `AIN.pdf` | 46 |
| [Nordson](https://companiesmarketcap.com/annual-reports/1652.ar.en.2024.pdf) | `NDSN.pdf` | 60 |
| [Scholar Rock Holding](https://companiesmarketcap.com/annual-reports/1243.ar.en.2024.pdf) | `SRRK.pdf` | 152 |
| [Helmerich & Payne](https://companiesmarketcap.com/annual-reports/234.ar.en.2024.pdf) | `HP.pdf` | 105 |
| [Champion Homes](https://companiesmarketcap.com/annual-reports/6960.ar.en.2024.pdf) | `SKY.pdf` | 51 |
| [Expeditors International](https://companiesmarketcap.com/annual-reports/197.ar.en.2024.pdf) | `EXPD.pdf` | 75 |
| [Enova International](https://companiesmarketcap.com/annual-reports/7611.ar.en.2024.pdf) | `ENVA.pdf` | 109 |
| [Warrior Met Coal](https://companiesmarketcap.com/annual-reports/6750.ar.en.2024.pdf) | `HCC.pdf` | 123 |
| [Altria Group](https://companiesmarketcap.com/annual-reports/86.ar.en.2024.pdf) | `MO.pdf` | 85 |
| [Piper Sandler](https://companiesmarketcap.com/annual-reports/3357.ar.en.2024.pdf) | `PIPR.pdf` | 75 |
| [New Jersey Resources](https://companiesmarketcap.com/annual-reports/3298.ar.en.2024.pdf) | `NJR.pdf` | 82 |
| [Target Hospitality](https://companiesmarketcap.com/annual-reports/1021.ar.en.2024.pdf) | `TH.pdf` | 89 |
| [Semtech](https://companiesmarketcap.com/annual-reports/1215.ar.en.2024.pdf) | `SMTC.pdf` | 104 |
| [MSCI](https://companiesmarketcap.com/annual-reports/301.ar.en.2024.pdf) | `MSCI.pdf` | 83 |
| [Grand Canyon Education](https://companiesmarketcap.com/annual-reports/6292.ar.en.2024.pdf) | `LOPE.pdf` | 62 |
| [Tradeweb](https://companiesmarketcap.com/annual-reports/925.ar.en.2024.pdf) | `TW.pdf` | 141 |
| [ServiceNow](https://companiesmarketcap.com/annual-reports/358.ar.en.2024.pdf) | `NOW.pdf` | 63 |
| [First Interstate BancSystem](https://companiesmarketcap.com/annual-reports/2207.ar.en.2024.pdf) | `FIBK.pdf` | 72 |
| [Renasant Corp](https://companiesmarketcap.com/annual-reports/1321.ar.en.2024.pdf) | `RNST.pdf` | 55 |
| [Federal Agricultural Mortgage Corporation](https://companiesmarketcap.com/annual-reports/7597.ar.en.2024.pdf) | `AGM.pdf` | 83 |
| [Allegiant Travel Company](https://companiesmarketcap.com/annual-reports/2679.ar.en.2024.pdf) | `ALGT.pdf` | 80 |
| [Mercury Systems](https://companiesmarketcap.com/annual-reports/1761.ar.en.2024.pdf) | `MRCY.pdf` | 57 |
| [SPX Technologies](https://companiesmarketcap.com/annual-reports/3454.ar.en.2024.pdf) | `SPXC.pdf` | 100 |
| [Roper Technologies](https://companiesmarketcap.com/annual-reports/352.ar.en.2024.pdf) | `ROP.pdf` | 62 |
| [AutoZone](https://companiesmarketcap.com/annual-reports/109.ar.en.2024.pdf) | `AZO.pdf` | 167 |
| [First Commonwealth Financial Corp](https://companiesmarketcap.com/annual-reports/7586.ar.en.2024.pdf) | `FCF.pdf` | 89 |
| [Robert Half](https://companiesmarketcap.com/annual-reports/520.ar.en.2024.pdf) | `RHI.pdf` | 63 |
| [Edwards Lifesciences](https://companiesmarketcap.com/annual-reports/185.ar.en.2024.pdf) | `EW.pdf` | 83 |
| [Novavax](https://companiesmarketcap.com/annual-reports/1639.ar.en.2024.pdf) | `NVAX.pdf` | 123 |
| [Alliant Energy](https://companiesmarketcap.com/annual-reports/83.ar.en.2024.pdf) | `LNT.pdf` | 31 |
| [ViaSat](https://companiesmarketcap.com/annual-reports/796.ar.en.2024.pdf) | `VSAT.pdf` | 111 |
| [WaFd Bank](https://companiesmarketcap.com/annual-reports/759.ar.en.2024.pdf) | `WAFD.pdf` | 122 |
| [Lindblad Expeditions](https://companiesmarketcap.com/annual-reports/1861.ar.en.2024.pdf) | `LIND.pdf` | 94 |
| [Bandwidth](https://companiesmarketcap.com/annual-reports/6581.ar.en.2024.pdf) | `BAND.pdf` | 102 |
| [LeMaitre Vascular](https://companiesmarketcap.com/annual-reports/1901.ar.en.2024.pdf) | `LMAT.pdf` | 87 |
