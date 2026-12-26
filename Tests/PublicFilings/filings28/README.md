# Independent annual report tables, collection 28

The [test manifest](financial-test.json) describes 150 digital PDF excerpts from 54 US-listed companies. None of those issuers appeared in our earlier financial samples. This collection has no development split.

Freeze the reader and [scorer](../independent.py) before evaluating the sample. If results inform a change, reserve these cases for regression tests. Compare readers on the same images and estimate uncertainty by issuer because excerpts from one company can share layouts and figures.

| What the sample contains | Count |
| --- | ---: |
| Companies | 54 |
| Tables | 150 |
| Tables with multiple heading rows | 120 |
| Tables with a heading repeated above each year | 14 |
| Tables with three annual periods | 88 |
| Tables with negative amounts | 115 |
| Numeric targets | 2,403 |
| Negative targets | 583 |
| Printed percentage targets | 95 |
| Printed dashes, scored as text | 124 |

## Reproduce the sample

Save the linked reports in `dist/filings28-reports/` under the exact filenames below. Keep the PDFs, crops, and generated indexes outside Git. Run these commands from the project root. They use local files only. Python 3.13 and Poppler 26.12.0 on macOS produced the recorded hashes. The first command checks the manifest with Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/filings28/test_filings28.py
python3.13 -IBS Tests/PublicFilings/filings28/rebuild.py \
  --sources dist/filings28-reports --work dist/filings28-test
(cd dist/filings28-test && shasum -a 256 -c LOCK.sha256)
```

Choose a fresh output directory for each run. The [shared extractor](../filings23/rebuild.py) checks each PDF, reference grid, and rendered PNG plus both indexes before publishing `images/`, `images.json`, `references.json`, and `LOCK.sha256`. A changed report, font, or Poppler version may fail verification. The SHA-256 of `LOCK.sha256` is `c5f3a8e641837b4749ef74769882f4fb66c464a930b37dc9f87804515adff157`.

## Selection

We used the first 12 pages of the [CompaniesMarketCap US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/) and screened for new issuers. We ordered candidates by the SHA-256 of `LocalTable filings28/` followed by the uppercase ticker. The index and available PDFs can change. This fixed list records the order through the final contributing company.

EIX, ZWS, PNW, CGON, INGM, KLAC, ECHO, FIVE, IQV, USFD, RCL, ES, LUMN, CRS, SKYD, SFM, MUR, BAH, ICE, IOT, KBR, SNX, REGN, LTH, RTX, MIRM, BPOP, MSI, AHR, COHR, APLE, CNK, HOMB, SXT, NCLH, FNMA, GEO, AWI, CRDO, Z, ABCB, WAT, ZETA, ESTC, SNAP, OUT, SWX, ENTG, COLB, OPLN, PH, TKR, CHEF, U, UNM, ZBH, ATMU, CPT, PRMB, VSH, ARW, EVR, MHK, HHH, SANM, GVA, TVTX, UGI, CRBG, CRL, TRMB, NVST, CGNX, REG, EME, BKH, UBER, ERAS, MDU, CDE, RGA, PSX, ANET, ONB, FTV, OHI, LPX, SUPN, TFSL, BCPC, MRNA, PAY, SO, PACS, CACC, EGP, CVX, AIR, SEZL, KFY, P, HST, STRL, SOLV, SYM, MU, CINF, FRVO, PM, GXO, PKG, PTEN, MNST, THG, IBP

Of these 115 candidates, 68 yielded public PDF copies within our 21 MB download limit. After checking issuer overlap and table suitability, 54 companies contributed excerpts. Selection used the source documents alone, without OCR or reader results.

- Stop at 150 tables. Use at most three excerpts per company and one per page
- Keep one label column, two or three annual periods ending in 2024, and three to ten financial data rows plus intermediate headings
- Within each issuer, try the first ranked excerpt with both printed currency and percentage signs. Fill by rank, preferring multi-row headings, negatives, explicit percentages, and earlier pages in that order
- Exclude incomplete rows, wrapped labels, ambiguous percentage scales, and excerpts dominated by operating counts. For example, page 50 of Coeur Mining's report mostly describes production volumes
- Compare distinct pairs of nonzero magnitudes from the first two years. Skip a table when at least two pairs overlap and cover at least 40% of the smaller set. Within an issuer, check for amounts rounded from thousands to millions as well. This excluded a second version of Parker-Hannifin's income figures on page 44

This collection favors complete English text, US financial conventions, and complex annual headings. It measures cropped digital tables. Evaluate paper scans, photos, and whole pages separately. The sample does not estimate how often particular layouts or errors occur in everyday use.

## Reference checks

Each `crop` records the left offset, top offset, width, and height in pixels at 110 dpi. The zero-based `start` identifies the year line. The `lineCount` covers that line and the rows beneath it. The optional `before` assigns word counts by column on the preceding heading. For example, `[0, 2, 2, 2]` places each repeated “Fiscal Year” over its own year. A shared caption starts over the first year. An optional `unit` line below the years also counts as a heading.

Labels retain printed footnotes. Decorative dotted leaders and empty spacer lines do not form cells. Dashes remain distinct from zeros and blanks. Only a percent sign attached to the figure changes its scale.

During preparation, we verified Poppler's native word positions against the complete clipped text in layout mode. We also compared normalized character counts with Apple PDFKit and checked each nonempty cell against PDFKit text selected at its physical position. All 4,191 nonempty cells matched, including 2,527 amounts and dashes. We inspected every rendered crop for clipping, label placement, separate columns, and repeated headings. Both engines can share errors in the native PDF text layer. The offline rebuild verifies the pinned outputs with Poppler.

## Source reports

Each company published its own report. [CompaniesMarketCap](https://companiesmarketcap.com/) hosts the linked copies. The rights to the reports stay with their respective holders. Filenames use the index keys at collection time. Page numbers start at one and include covers.

| Fiscal 2024 report | Local filename | PDF pages in sample order |
| --- | --- | --- |
| [Edison International](https://companiesmarketcap.com/annual-reports/184.ar.en.2024.pdf) | `EIX.pdf` | 35, 36, 37 |
| [Zurn Elkay Water Solutions](https://companiesmarketcap.com/annual-reports/72163.ar.en.2024.pdf) | `ZWS.pdf` | 47, 48, 53 |
| [Pinnacle West Capital](https://companiesmarketcap.com/annual-reports/513.ar.en.2024.pdf) | `PNW.pdf` | 111, 113, 123 |
| [Ingram Micro Holding Corporation](https://companiesmarketcap.com/annual-reports/131460.ar.en.2024.pdf) | `INGM.pdf` | 70, 82, 102 |
| [KLA](https://companiesmarketcap.com/annual-reports/268.ar.en.2024.pdf) | `KLAC.pdf` | 61, 70, 79 |
| [EchoStar](https://companiesmarketcap.com/annual-reports/6342.ar.en.2024.pdf) | `ECHO.pdf` | 134, 136 |
| [Carpenter Technology](https://companiesmarketcap.com/annual-reports/7799.ar.en.2024.pdf) | `CRS.pdf` | 28, 25, 81 |
| [Sprouts Farmers Market](https://companiesmarketcap.com/annual-reports/1102.ar.en.2024.pdf) | `SFM.pdf` | 50, 74, 61 |
| [Murphy Oil](https://companiesmarketcap.com/annual-reports/7228.ar.en.2024.pdf) | `MUR.pdf` | 85, 111, 87 |
| [Intercontinental Exchange](https://companiesmarketcap.com/annual-reports/249.ar.en.2024.pdf) | `ICE.pdf` | 127, 74, 81 |
| [TD Synnex](https://companiesmarketcap.com/annual-reports/6906.ar.en.2024.pdf) | `SNX.pdf` | 56, 34, 55 |
| [Regeneron Pharmaceuticals](https://companiesmarketcap.com/annual-reports/346.ar.en.2024.pdf) | `REGN.pdf` | 80, 83, 104 |
| [Motorola Solutions](https://companiesmarketcap.com/annual-reports/505.ar.en.2024.pdf) | `MSI.pdf` | 85, 43, 44 |
| [Coherent Corp.](https://companiesmarketcap.com/annual-reports/2449.ar.en.2024.pdf) | `COHR.pdf` | 89, 91, 62 |
| [Norwegian Cruise Line](https://companiesmarketcap.com/annual-reports/316.ar.en.2024.pdf) | `NCLH.pdf` | 58, 88, 118 |
| [Geo Group](https://companiesmarketcap.com/annual-reports/7510.ar.en.2024.pdf) | `GEO.pdf` | 36, 34, 88 |
| [Ameris Bancorp](https://companiesmarketcap.com/annual-reports/2632.ar.en.2024.pdf) | `ABCB.pdf` | 129, 57, 63 |
| [Waters Corporation](https://companiesmarketcap.com/annual-reports/400.ar.en.2024.pdf) | `WAT.pdf` | 60, 92, 97 |
| [Zeta Global](https://companiesmarketcap.com/annual-reports/71904.ar.en.2024.pdf) | `ZETA.pdf` | 53, 83, 91 |
| [Snap](https://companiesmarketcap.com/annual-reports/6955.ar.en.2024.pdf) | `SNAP.pdf` | 86 |
| [Southwest Gas](https://companiesmarketcap.com/annual-reports/6944.ar.en.2024.pdf) | `SWX.pdf` | 83, 49, 50 |
| [Entegris](https://companiesmarketcap.com/annual-reports/2306.ar.en.2024.pdf) | `ENTG.pdf` | 52, 88, 90 |
| [Columbia Banking System](https://companiesmarketcap.com/annual-reports/2440.ar.en.2024.pdf) | `COLB.pdf` | 48, 97, 63 |
| [Parker-Hannifin](https://companiesmarketcap.com/annual-reports/325.ar.en.2024.pdf) | `PH.pdf` | 30, 45, 95 |
| [Timken Company](https://companiesmarketcap.com/annual-reports/6858.ar.en.2024.pdf) | `TKR.pdf` | 44, 62, 75 |
| [Unum](https://companiesmarketcap.com/annual-reports/391.ar.en.2024.pdf) | `UNM.pdf` | 108 |
| [Zimmer Biomet](https://companiesmarketcap.com/annual-reports/414.ar.en.2024.pdf) | `ZBH.pdf` | 43, 46, 42 |
| [Primo Brands](https://companiesmarketcap.com/annual-reports/131443.ar.en.2024.pdf) | `PRMB.pdf` | 62, 95, 111 |
| [Vishay Intertechnology](https://companiesmarketcap.com/annual-reports/2921.ar.en.2024.pdf) | `VSH.pdf` | 37, 78, 95 |
| [Evercore](https://companiesmarketcap.com/annual-reports/3163.ar.en.2024.pdf) | `EVR.pdf` | 68, 81, 90 |
| [Mohawk Industries](https://companiesmarketcap.com/annual-reports/299.ar.en.2024.pdf) | `MHK.pdf` | 54, 78, 55 |
| [Granite Construction](https://companiesmarketcap.com/annual-reports/7487.ar.en.2024.pdf) | `GVA.pdf` | 46, 49, 51 |
| [UGI Corporation](https://companiesmarketcap.com/annual-reports/6804.ar.en.2024.pdf) | `UGI.pdf` | 55, 56, 104 |
| [Charles River Laboratories](https://companiesmarketcap.com/annual-reports/7767.ar.en.2024.pdf) | `CRL.pdf` | 78, 109, 77 |
| [Trimble](https://companiesmarketcap.com/annual-reports/906.ar.en.2024.pdf) | `TRMB.pdf` | 66, 39, 62 |
| [Envista](https://companiesmarketcap.com/annual-reports/7605.ar.en.2024.pdf) | `NVST.pdf` | 62, 66, 80 |
| [Regency Centers](https://companiesmarketcap.com/annual-reports/345.ar.en.2024.pdf) | `REG.pdf` | 117, 119, 123 |
| [Coeur Mining](https://companiesmarketcap.com/annual-reports/7716.ar.en.2024.pdf) | `CDE.pdf` | 45, 55, 60 |
| [Arista Networks](https://companiesmarketcap.com/annual-reports/103.ar.en.2024.pdf) | `ANET.pdf` | 182, 164, 181 |
| [Old National Bank](https://companiesmarketcap.com/annual-reports/1602.ar.en.2024.pdf) | `ONB.pdf` | 140, 139, 174 |
| [Omega Healthcare Investors](https://companiesmarketcap.com/annual-reports/7117.ar.en.2024.pdf) | `OHI.pdf` | 127, 135, 137 |
| [TFS Financial](https://companiesmarketcap.com/annual-reports/988.ar.en.2024.pdf) | `TFSL.pdf` | 69, 90, 100 |
| [Balchem](https://companiesmarketcap.com/annual-reports/6585.ar.en.2024.pdf) | `BCPC.pdf` | 53, 58, 30 |
| [Moderna](https://companiesmarketcap.com/annual-reports/1712.ar.en.2024.pdf) | `MRNA.pdf` | 29, 118, 125 |
| [Southern Company](https://companiesmarketcap.com/annual-reports/363.ar.en.2024.pdf) | `SO.pdf` | 160 |
| [Credit Acceptance](https://companiesmarketcap.com/annual-reports/6382.ar.en.2024.pdf) | `CACC.pdf` | 80, 99, 101 |
| [Chevron](https://companiesmarketcap.com/annual-reports/439.ar.en.2024.pdf) | `CVX.pdf` | 22 |
| [Sezzle](https://companiesmarketcap.com/annual-reports/91693.ar.en.2024.pdf) | `SEZL.pdf` | 93 |
| [Cincinnati Financial](https://companiesmarketcap.com/annual-reports/142.ar.en.2024.pdf) | `CINF.pdf` | 51, 95, 158 |
| [Philip Morris International](https://companiesmarketcap.com/annual-reports/45.ar.en.2024.pdf) | `PM.pdf` | 78, 107, 119 |
| [Packaging Corporation of America](https://companiesmarketcap.com/annual-reports/324.ar.en.2024.pdf) | `PKG.pdf` | 26, 27, 35 |
| [Monster Beverage](https://companiesmarketcap.com/annual-reports/502.ar.en.2024.pdf) | `MNST.pdf` | 110, 120, 128 |
| [Hanover Insurance Group](https://companiesmarketcap.com/annual-reports/6866.ar.en.2024.pdf) | `THG.pdf` | 63, 99, 114 |
| [Installed Building Products](https://companiesmarketcap.com/annual-reports/7390.ar.en.2024.pdf) | `IBP.pdf` | 85, 55 |
