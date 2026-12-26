# Public annual report tables for LocalTable 2.7

These 120 cropped tables come from fiscal 2024 reports by 44 US-listed companies. Each company appears in only one group. They test recognition from digital PDFs. See the [archival scans](../scans27/) for paper documents.

| | [Development](financial-dev.json) | [Blind test](financial-test.json) |
| --- | ---: | ---: |
| Companies | 11 | 33 |
| Tables | 30 | 90 |
| Tables with multiple heading rows | 24 | 68 |
| Tables with repeated dates above individual years | 5 | 10 |
| Tables with three annual periods | 11 | 51 |
| Tables with negative amounts | 27 | 70 |
| Numeric targets | 497 | 1,391 |
| Negative targets | 127 | 324 |
| Printed percentages | 12 | 78 |
| Printed dashes, scored as text | 44 | 53 |

Use development cases for tuning. Freeze the reader and [scorer](../independent.py) before evaluating the blind sample. After results guide a change, reuse those tables for regression checks only. Compare readers on the same images and estimate uncertainty by issuer. Pages from one company can share layouts and figures.

## Rebuild locally

Download the linked reports for one group into `dist/filings27-reports/` under the exact filenames below. Keep the PDFs, images, and generated indexes outside Git. The commands below run from the project root without contacting a server. We used Python 3.13 and Poppler 26.12.0 on macOS. The first command only needs Python.

```sh
python3.13 -IBS Tests/PublicFilings/filings27/test_filings27.py
group=financial-dev
python3.13 -IBS Tests/PublicFilings/filings27/rebuild.py \
  --set "$group" --sources dist/filings27-reports --work "dist/$group"
(cd "dist/$group" && shasum -a 256 -c LOCK.sha256)
```

Choose a fresh output directory for each run. Set `group=financial-test` for the other sample. The [shared extractor](../filings23/rebuild.py) checks each PDF, reference grid, and rendered PNG plus both indexes before publishing `images/`, `images.json`, `references.json`, and `LOCK.sha256`. An updated report, font change, or different Poppler version may fail verification.

## Selection

We ordered candidate issuers from the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/) by the SHA-256 of `LocalTable 2.7/` followed by the uppercase ticker. We assigned the first issuer of each four to development and the next three to the blind group. We excluded issuers used in earlier financial samples. The index and available reports change over time, so the lists below record the order through the final contributing issuer in each group.

- **Development** TYL, LUV, DTM, NNN, FCNCA, CSGP, MCHP, RPM, FROG, JLL, PLTR, VNO, TRU, TPL, FHN, KEY, WFC, SSB, Q, ENSG, MUSA, R, SUNB, CI, WES, MDLN, JAN, IVZ, MS, INVH
- **Blind test** CRCL, TXRH, LPLA, ULTA, RKT, BSY, UAL, AXSM, ROL, VST, CNA, MDB, CCK, AEIS, MPC, CELH, DOC, CORT, BRKR, TMUS, PAG, ORLY, LH, MRSH, ARXS, DOCU, SPCX, SYK, TOST, GLPI, OKTA, OTIS, TXT, SBAC, KNTK, CUBE, COR, SYRE, AYI, S, ROST, CVLT, SLB, MAS, MTB, BBIO, DKNG, MSGK, DLR, BRO, CME, ELAN, XYL, BMNR, WYNN, ZS, ESS, REXR, LEVI, VG, LDOS, OVV, PRI, ADC, PS, APO, MPWR, YOU, FE, CBC, WM, AFRM

Of 102 candidates, 54 had text-bearing copies available within the download limit of 21 MB per report. After checking source overlap and grid suitability, 44 contributed excerpts. The groups stop at 30 and 90 tables, with a maximum of three per company and one per page. We used source text and layout throughout selection. No recognition results informed the choices.

- Keep one label column, two or three consecutive annual periods ending in 2024, and three to ten data rows plus intermediate headings
- Within each issuer, try the first ranked table combining printed currency and percentage signs, then fill by rank. Prefer multi-row headings, negatives, explicit percentages, and earlier pages in that order
- Exclude incomplete rows, wrapped labels, ambiguous extra columns, and percentage-only excerpts with implied units. For example, KeyCorp page 166 includes a separate useful-life column
- Limit duplicate statements by comparing distinct pairs of nonzero magnitudes from the first two years. Skip a table if at least two pairs overlap and cover 40% or more of the smaller set

The sample favors recoverable English text, US financial conventions, and complex headings. The frequencies of errors, signs, or row types here may differ substantially from everyday clipboard images. Keep these results separate from those on scans, phone photos, and full pages.

## Reference checks

Each `crop` gives the left offset, top offset, width, and height in pixels at 110 dpi. The zero-based `start` identifies the year line. The `lineCount` covers that line and the rows beneath it. The optional `before` assigns word counts by column on the preceding heading. For example, `[0, 2, 2]` places each repeated “December 31,” above its own year. A shared caption starts over the first year. An optional `unit` line below the years is also a heading.

Labels retain printed footnotes. Decorative dotted leaders and empty spacer lines do not form cells. Printed dashes remain distinct from zeros and blanks. Only a percent sign attached to the figure changes its scale. A unit in a row label stays in that label.

During preparation, we verified Poppler's native word positions against the complete clipped text in layout mode. We also compared normalized character counts with Apple PDFKit and checked each nonempty cell against PDFKit text selected at its physical position. All 3,322 nonempty cells matched, including 1,985 amounts and dashes. We inspected every rendered crop for clipping, label placement, separate columns, and repeated headings. These checks reduce annotation risk. Both PDF engines can still share errors in the native text layer. The offline rebuild checks the pinned outputs with Poppler.

## Sources

Each company published its own report. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to the reports stay with their respective holders. PDF page numbers start at one and include covers.

| Group | Fiscal 2024 report | Local filename | PDF pages in sample order |
| --- | --- | --- | --- |
| dev | [Tyler Technologies](https://companiesmarketcap.com/annual-reports/6811.ar.en.2024.pdf) | `TYL.pdf` | 8, 66, 83 |
| dev | [Southwest Airlines](https://companiesmarketcap.com/annual-reports/364.ar.en.2024.pdf) | `LUV.pdf` | 96, 100, 121 |
| dev | [NNN REIT](https://companiesmarketcap.com/annual-reports/7214.ar.en.2024.pdf) | `NNN.pdf` | 83, 77, 65 |
| dev | [RPM International](https://companiesmarketcap.com/annual-reports/3424.ar.en.2024.pdf) | `RPM.pdf` | 16 |
| dev | [Jones Lang LaSalle](https://companiesmarketcap.com/annual-reports/7344.ar.en.2024.pdf) | `JLL.pdf` | 59, 62, 76 |
| dev | [Texas Pacific Land Corporation](https://companiesmarketcap.com/annual-reports/3479.ar.en.2024.pdf) | `TPL.pdf` | 34, 93, 94 |
| dev | [KeyCorp (KeyBank)](https://companiesmarketcap.com/annual-reports/263.ar.en.2024.pdf) | `KEY.pdf` | 145, 87, 100 |
| dev | [The Ensign Group](https://companiesmarketcap.com/annual-reports/977.ar.en.2024.pdf) | `ENSG.pdf` | 103, 112, 124 |
| dev | [Ryder](https://companiesmarketcap.com/annual-reports/3428.ar.en.2024.pdf) | `R.pdf` | 63, 108, 75 |
| dev | [The Cigna Group](https://companiesmarketcap.com/annual-reports/140.ar.en.2024.pdf) | `CI.pdf` | 76, 100, 111 |
| dev | [Invitation Homes](https://companiesmarketcap.com/annual-reports/7376.ar.en.2024.pdf) | `INVH.pdf` | 84, 108 |
| test | [Texas Roadhouse](https://companiesmarketcap.com/annual-reports/990.ar.en.2024.pdf) | `TXRH.pdf` | 148, 152, 178 |
| test | [Rocket Companies](https://companiesmarketcap.com/annual-reports/52080.ar.en.2024.pdf) | `RKT.pdf` | 68, 77, 78 |
| test | [Bentley Systems](https://companiesmarketcap.com/annual-reports/52150.ar.en.2024.pdf) | `BSY.pdf` | 49, 52, 56 |
| test | [United Airlines Holdings](https://companiesmarketcap.com/annual-reports/533.ar.en.2024.pdf) | `UAL.pdf` | 58, 80, 81 |
| test | [Axsome Therapeutics](https://companiesmarketcap.com/annual-reports/6595.ar.en.2024.pdf) | `AXSM.pdf` | 124, 154, 160 |
| test | [Rollins](https://companiesmarketcap.com/annual-reports/351.ar.en.2024.pdf) | `ROL.pdf` | 36, 45, 47 |
| test | [Crown Holdings](https://companiesmarketcap.com/annual-reports/7683.ar.en.2024.pdf) | `CCK.pdf` | 62, 76, 86 |
| test | [Advanced Energy](https://companiesmarketcap.com/annual-reports/2734.ar.en.2024.pdf) | `AEIS.pdf` | 54, 50, 51 |
| test | [Marathon Petroleum](https://companiesmarketcap.com/annual-reports/285.ar.en.2024.pdf) | `MPC.pdf` | 120, 129, 121 |
| test | [Healthpeak Properties](https://companiesmarketcap.com/annual-reports/7051.ar.en.2024.pdf) | `DOC.pdf` | 77, 84, 86 |
| test | [Bruker](https://companiesmarketcap.com/annual-reports/2509.ar.en.2024.pdf) | `BRKR.pdf` | 58, 63, 74 |
| test | [T-Mobile US](https://companiesmarketcap.com/annual-reports/372.ar.en.2024.pdf) | `TMUS.pdf` | 48, 49, 109 |
| test | [Toast](https://companiesmarketcap.com/annual-reports/69291.ar.en.2024.pdf) | `TOST.pdf` | 112, 77, 78 |
| test | [Gaming and Leisure Properties](https://companiesmarketcap.com/annual-reports/2130.ar.en.2024.pdf) | `GLPI.pdf` | 98 |
| test | [Okta](https://companiesmarketcap.com/annual-reports/1603.ar.en.2024.pdf) | `OKTA.pdf` | 157 |
| test | [Otis Worldwide](https://companiesmarketcap.com/annual-reports/7099.ar.en.2024.pdf) | `OTIS.pdf` | 51, 52, 89 |
| test | [Textron](https://companiesmarketcap.com/annual-reports/377.ar.en.2024.pdf) | `TXT.pdf` | 9 |
| test | [SBA Communications](https://companiesmarketcap.com/annual-reports/355.ar.en.2024.pdf) | `SBAC.pdf` | 49, 73, 75 |
| test | [CubeSmart](https://companiesmarketcap.com/annual-reports/7680.ar.en.2024.pdf) | `CUBE.pdf` | 81 |
| test | [SentinelOne](https://companiesmarketcap.com/annual-reports/69185.ar.en.2024.pdf) | `S.pdf` | 93, 94, 97 |
| test | [SLB (Schlumberger)](https://companiesmarketcap.com/annual-reports/356.ar.en.2024.pdf) | `SLB.pdf` | 60, 30, 41 |
| test | [Masco](https://companiesmarketcap.com/annual-reports/290.ar.en.2024.pdf) | `MAS.pdf` | 67, 74, 80 |
| test | [Brown & Brown](https://companiesmarketcap.com/annual-reports/3028.ar.en.2024.pdf) | `BRO.pdf` | 53, 54, 55 |
| test | [Elanco](https://companiesmarketcap.com/annual-reports/3139.ar.en.2024.pdf) | `ELAN.pdf` | 53, 54, 62 |
| test | [Wynn Resorts](https://companiesmarketcap.com/annual-reports/409.ar.en.2024.pdf) | `WYNN.pdf` | 53, 63, 75 |
| test | [Essex Property Trust](https://companiesmarketcap.com/annual-reports/192.ar.en.2024.pdf) | `ESS.pdf` | 49, 55, 56 |
| test | [Levi Strauss & Co.](https://companiesmarketcap.com/annual-reports/7290.ar.en.2024.pdf) | `LEVI.pdf` | 126, 127 |
| test | [Ovintiv](https://companiesmarketcap.com/annual-reports/7096.ar.en.2024.pdf) | `OVV.pdf` | 104, 70, 71 |
| test | [Agree Realty](https://companiesmarketcap.com/annual-reports/8019.ar.en.2024.pdf) | `ADC.pdf` | 71, 73, 79 |
| test | [FirstEnergy](https://companiesmarketcap.com/annual-reports/204.ar.en.2024.pdf) | `FE.pdf` | 75, 102, 119 |
| test | [Central Bancompany](https://companiesmarketcap.com/annual-reports/140533.ar.en.2024.pdf) | `CBC.pdf` | 54, 52, 56 |
| test | [Waste Management](https://companiesmarketcap.com/annual-reports/539.ar.en.2024.pdf) | `WM.pdf` | 156, 155, 130 |
| test | [Affirm](https://companiesmarketcap.com/annual-reports/66151.ar.en.2024.pdf) | `AFRM.pdf` | 112, 108, 148 |
