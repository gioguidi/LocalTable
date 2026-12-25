# Public financial tables for LocalTable 2.6

These 110 excerpts come from fiscal 2024 annual reports of 32 US-listed companies. They measure performance on cropped digital PDFs. Evaluate archival scans and camera photos separately.

| | [Development](financial-dev.json) | [Blind test](financial-test.json) |
| --- | ---: | ---: |
| Companies | 10 | 22 |
| Tables | 35 | 75 |
| Tables with multiple header rows | 22 | 59 |
| Tables with three annual periods | 22 | 54 |
| Tables with negative amounts | 30 | 65 |
| Numeric targets | 617 | 1,372 |
| Negative targets | 168 | 297 |
| Printed percentages | 44 | 71 |
| Printed dashes, excluded from numeric targets | 26 | 113 |

Tune only on development tables. Freeze the reader and [scorer](../independent.py) before opening test results. After results guide a change, treat those cases as regression tests. Compare readers on the same images and keep each company's pages together when estimating uncertainty. A company can reuse both figures and layouts across pages.

## Reproduce the images and reference grids

Save the linked PDFs for one group in `dist/filings26-reports/` using the filenames below. The PDFs and rendered images stay outside Git. The commands run locally from the project root. Python 3.13 and Poppler 26.12.0 on macOS produced the recorded hashes. The first command checks the manifests with Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/filings26/test_filings26.py
group=financial-dev
python3.13 -IBS Tests/PublicFilings/filings26/rebuild.py \
  --set "$group" --sources dist/filings26-reports --work "dist/$group"
(cd "dist/$group" && shasum -a 256 -c LOCK.sha256)
```

Set `group=financial-test` for the other group. Choose a fresh output directory each time. The [shared extractor](../filings23/rebuild.py) checks the source PDFs, each table grid and PNG, and both indexes before writing `images/`, `images.json`, `references.json`, and `LOCK.sha256`. Different fonts, a changed source, or another Poppler version may fail verification.

## How we chose and checked the tables

We assigned candidate issuers to one group each before reading any OCR results. We excluded companies used in earlier financial sets, skipped unavailable reports and unsuitable layouts, and stopped at 35 development and 75 test tables. These are the candidate lists through the last issuer used in each group.

- **Development** TROW, CL, GWW, PAYC, GD, NEM, PPG, APH, NEE, LIN, EMN, PLD, STE, APTV, APD
- **Blind test** DOV, FAST, OMC, JBHT, AME, ABT, A, AOS, EFX, LULU, AVY, D, O, TEL, KKR, NTAP, UDR, GPC, INGR, RHI, ON, FIS, GIS, KEYS, XPO, ATO, C, AIZ, KR, MAR, HES, AMCR, IBM, CTVA, IP, MCO, NOC, DXCM, IT, XYZ, MO, HII, KDP, AJG, HSY, SIRI, BA, MELI, BXP, HPQ, EA, DRI, IEX, HIG, WEC, LHX, DTE, ITW

Each issuer contributed at most four excerpts, one per PDF page. We preferred multiple header rows, negatives, and explicit percentages, then earlier pages. We kept one label column, two or three annual periods ending in 2024, and three to ten data rows plus any intervening section headings. We excluded incomplete rows, wrapped labels, tables containing only percentages, and ambiguous layouts such as nested columns on page 68 of Moody's report. To limit repeats within each group, we compared distinct pairs of nonzero magnitudes in the first two periods. We skipped a table when two or more pairs overlapped and covered at least 40% of the smaller set.

Each `crop` records the left offset, top offset, width, and height in pixels at 110 dpi. The zero-based `start` identifies the year line. The `lineCount` includes that line and the rows below it. An optional `before` assigns word counts by column for the previous heading, and `unit` locates a separate unit line below the years. Dotted leaders are decorative. Keep dashes distinct from blanks and zeros. Only an explicit percent sign changes a number's scale.

We compared Poppler's native word positions with the entire clipped text in layout mode. We also checked normalized character counts against Apple PDFKit and compared native PDFKit selections at the positions of all 2,128 amounts and dashes and 891 nonempty first-column labels, including headings. We visually inspected all 110 crops for clipping and layout. The rebuild checks the pinned outputs with Poppler. The PDFKit and visual checks were performed during preparation.

This sample favors recoverable English text, US number formatting, annual columns, and negative amounts. It cannot establish how common any of these layouts are in everyday use or measure accuracy on whole reports.

## Sources

Each company published its own report. [AnnualReports](https://www.annualreports.com/) hosts the T. Rowe Price copy and [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the others. Page numbers count from the first PDF page, including covers. The source documents remain with their respective rights holders.

| Group | Fiscal 2024 report | Local filename | PDF pages in sample order |
| --- | --- | --- | --- |
| dev | [T. Rowe Price Group](https://www.annualreports.com/HostedData/AnnualReportArchive/t/NASDAQ_TROW_2024.pdf) | `TROW.pdf` | 61, 58, 89, 95 |
| dev | [Colgate-Palmolive](https://companiesmarketcap.com/annual-reports/150.ar.en.2024.pdf) | `CL.pdf` | 94 |
| dev | [W.W. Grainger](https://companiesmarketcap.com/annual-reports/226.ar.en.2024.pdf) | `GWW.pdf` | 69, 42, 48, 63 |
| dev | [Paycom Software](https://companiesmarketcap.com/annual-reports/327.ar.en.2024.pdf) | `PAYC.pdf` | 76, 77, 92, 106 |
| dev | [General Dynamics](https://companiesmarketcap.com/annual-reports/217.ar.en.2024.pdf) | `GD.pdf` | 69, 62, 81, 61 |
| dev | [Newmont](https://companiesmarketcap.com/annual-reports/306.ar.en.2024.pdf) | `NEM.pdf` | 172, 176, 178, 180 |
| dev | [PPG Industries](https://companiesmarketcap.com/annual-reports/332.ar.en.2024.pdf) | `PPG.pdf` | 62, 41, 73, 32 |
| dev | [Amphenol](https://companiesmarketcap.com/annual-reports/454.ar.en.2024.pdf) | `APH.pdf` | 42, 50, 64, 65 |
| dev | [Eastman Chemical](https://companiesmarketcap.com/annual-reports/181.ar.en.2024.pdf) | `EMN.pdf` | 58, 32, 43, 57 |
| dev | [Air Products and Chemicals](https://companiesmarketcap.com/annual-reports/75.ar.en.2024.pdf) | `APD.pdf` | 56, 128 |
| test | [Fastenal](https://companiesmarketcap.com/annual-reports/200.ar.en.2024.pdf) | `FAST.pdf` | 56, 71, 83, 47 |
| test | [J.B. Hunt Transport Services](https://companiesmarketcap.com/annual-reports/259.ar.en.2024.pdf) | `JBHT.pdf` | 143, 146, 147, 149 |
| test | [AMETEK](https://companiesmarketcap.com/annual-reports/94.ar.en.2024.pdf) | `AME.pdf` | 49, 51, 70, 75 |
| test | [Equifax](https://companiesmarketcap.com/annual-reports/189.ar.en.2024.pdf) | `EFX.pdf` | 102 |
| test | [Avery Dennison](https://companiesmarketcap.com/annual-reports/110.ar.en.2024.pdf) | `AVY.pdf` | 30, 33, 34, 35 |
| test | [Dominion Energy](https://companiesmarketcap.com/annual-reports/176.ar.en.2024.pdf) | `D.pdf` | 113 |
| test | [Genuine Parts Company](https://companiesmarketcap.com/annual-reports/221.ar.en.2024.pdf) | `GPC.pdf` | 34, 47, 35, 59 |
| test | [Ingredion](https://companiesmarketcap.com/annual-reports/7396.ar.en.2024.pdf) | `INGR.pdf` | 38 |
| test | [onsemi](https://companiesmarketcap.com/annual-reports/1594.ar.en.2024.pdf) | `ON.pdf` | 86, 97, 62, 78 |
| test | [Keysight Technologies](https://companiesmarketcap.com/annual-reports/264.ar.en.2024.pdf) | `KEYS.pdf` | 61, 63 |
| test | [XPO](https://companiesmarketcap.com/annual-reports/618.ar.en.2024.pdf) | `XPO.pdf` | 72, 73, 114, 126 |
| test | [International Paper](https://companiesmarketcap.com/annual-reports/250.ar.en.2024.pdf) | `IP.pdf` | 64, 65 |
| test | [Moody's](https://companiesmarketcap.com/annual-reports/503.ar.en.2024.pdf) | `MCO.pdf` | 69, 99, 101, 113 |
| test | [Northrop Grumman](https://companiesmarketcap.com/annual-reports/314.ar.en.2024.pdf) | `NOC.pdf` | 39, 41, 42, 47 |
| test | [DexCom](https://companiesmarketcap.com/annual-reports/2360.ar.en.2024.pdf) | `DXCM.pdf` | 109, 110, 130, 132 |
| test | [Gartner](https://companiesmarketcap.com/annual-reports/484.ar.en.2024.pdf) | `IT.pdf` | 115, 116, 141, 114 |
| test | [Huntington Ingalls Industries](https://companiesmarketcap.com/annual-reports/243.ar.en.2024.pdf) | `HII.pdf` | 63, 69, 101, 104 |
| test | [Arthur J. Gallagher](https://companiesmarketcap.com/annual-reports/104.ar.en.2024.pdf) | `AJG.pdf` | 75, 106, 101, 74 |
| test | [BXP](https://companiesmarketcap.com/annual-reports/120.ar.en.2024.pdf) | `BXP.pdf` | 137, 138, 139, 172 |
| test | [Hartford Financial Services Group](https://companiesmarketcap.com/annual-reports/231.ar.en.2024.pdf) | `HIG.pdf` | 284, 289, 148, 245 |
| test | [WEC Energy Group](https://companiesmarketcap.com/annual-reports/401.ar.en.2024.pdf) | `WEC.pdf` | 73, 110, 72, 91 |
| test | [Illinois Tool Works](https://companiesmarketcap.com/annual-reports/247.ar.en.2024.pdf) | `ITW.pdf` | 57, 58, 61, 70 |
