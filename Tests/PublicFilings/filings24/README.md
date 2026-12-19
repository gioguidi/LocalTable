# Public financial tables for LocalTable 2.4

These 100 excerpts come from fiscal 2024 annual reports and Form 10-K filings by 26 US-listed companies. They include financial statements, cash flow reconciliations, and notes. All are **digital PDF crops**. Evaluate paper scans and camera images separately.

| | [Development](financial-dev.json) | [Held out](financial-test.json) | [Reserve](financial-reserve.json) |
| --- | ---: | ---: | ---: |
| Companies | 9 | 13 | 4 |
| Tables | 35 | 50 | 15 |
| Tables with multiple header rows | 26 | 33 | 11 |
| Tables with negative amounts | 22 | 29 | 7 |
| Numeric targets | 636 | 953 | 287 |
| Negative targets | 151 | 215 | 43 |
| Printed percentages | 15 | 54 | 5 |
| Printed dashes | 12 | 32 | 17 |

Use only development tables to guide changes. Freeze the reader and [scorer](../independent.py) before testing. If test results guide a revision, retain those cases for regression checks and report any reserve results separately. Group uncertainty estimates by issuer. Tables from the same company share layouts and sometimes figures. The reserve covers only four companies.

## Rebuild without OCR

The manifests pin each report, crop, reference grid, PNG, and pair of output indexes. The original documents and images stay outside Git. Use Python 3.13 and Poppler 26.12.0 on macOS. Download the linked PDFs for one group to `dist/filings24-reports/` under the exact filenames below. The offline tests work without PDFs or Poppler.

```sh
python3.13 -IBS Tests/PublicFilings/filings24/test_filings24.py
group=financial-dev
python3.13 -IBS Tests/PublicFilings/filings24/rebuild.py \
  --set "$group" --sources dist/filings24-reports --work "dist/$group"
(cd "dist/$group" && shasum -a 256 -c LOCK.sha256)
```

Run from the repository root with a fresh output directory. Change `group` to `financial-test` or `financial-reserve` for the other sets. The [shared extractor](../filings23/rebuild.py) verifies every input and output before publishing `images/`, `images.json`, `references.json`, and `LOCK.sha256`. If a publisher changes a PDF or Poppler renders different bytes, the rebuild stops.

## Selection and validation

We assigned the issuer order and quotas before recognition. The lists below stop at the quota. Fourteen candidates lacked a usable public PDF or an eligible table.

- **Development**  LVS, WMB, WST, AMAT, STT, VLO, TROW, ROKU, CVNA, GLW, CMS, CAG, BKR, CLX, GPN
- **Held out**  ALL, TFC, X, ADI, PTON, NET, NTRS, SRE, JBL, ZTS, LNG, DASH, NRG, CTAS, DGX, TSN, AXON, STZ, SYY, FLEX, PAYX
- **Reserve**  EBAY, PPL, EQT, WDC

We followed the [2.3 method](../filings23/README.md) with a four-page cap per company. No issuer repeats across the three sets or earlier filing samples. The new PNG hashes were distinct from the 960 earlier public images checked during preparation.

- Take the first eligible excerpt per page. Prefer a multi-line heading, a negative amount, and a printed percentage when available, then fill in page order. Require one label column, two or three consecutive annual columns ending in 2024, and three to ten financial rows plus any section labels
- Exclude operating counts, percentage-only excerpts, incomplete rows, and ambiguous wraps. Reject repeated statements when at least two distinct pairs of leading amounts overlap and cover at least 40% of the smaller set, ignoring signs and grouping
- Preserve blanks, labels, dashes, and printed signs. Scale only cells with an explicit percent sign. Use the first covered column for spanning captions. The manifest records the crop in pixels at 110 dpi, zero-based years line (`start`), preceding heading word counts by column (`before`), unit anchor (`unit`), and wrapped label continuations relative to the years line (`joins`)
- Verify native word positions against the clipped Poppler layout. Independently compare character counts with Apple PDFKit after normalizing whitespace and decorative leaders. Inspect a rendering from each issuer. These checks can miss a misplaced cell

This convenience sample favors recoverable English text, US number formatting, and annual periods. Its mix of difficult headers and negatives was intentional. Use it for paired comparisons, without extrapolating its frequencies to user documents.

## Source reports

Pages are one-based PDF positions in selection order.

| Group | Report | Filename | Pages |
| --- | --- | --- | --- |
| dev | [Las Vegas Sands](https://s28.q4cdn.com/640198178/files/doc_financials/2024/q4/LVS-2024-10-K.pdf) | `LVS.pdf` | 45, 102, 48, 62 |
| dev | [State Street Corp](https://s203.q4cdn.com/888565246/files/doc_financials/2024/ar/SSC_AR_2024_RGB_Web_Final_Secured-1.pdf) | `STT.pdf` | 173, 175, 177, 211 |
| dev | [Valero Energy](https://s23.q4cdn.com/587626645/files/doc_financials/2024/q4/VLO-10K-Q4-2024.pdf) | `VLO.pdf` | 50, 51, 55, 58 |
| dev | [Roku Inc](https://image.roku.com/c3VwcG9ydC1B/RokuFY2024Form10-K.pdf) | `ROKU.pdf` | 54, 49, 62, 63 |
| dev | [Corning Incorporated](https://d18rn0p25nwr6d.cloudfront.net/CIK-0000024741/b6547fe8-88a8-4f26-a78c-a6136b8435e1.pdf) | `GLW.pdf` | 36, 41, 60, 64 |
| dev | [CMS Energy](https://s26.q4cdn.com/888045447/files/doc_financials/2024/ar/AnnualReport2024_Full_WEB-ready.pdf) | `CMS.pdf` | 100, 96, 97, 101 |
| dev | [Conagra Brands](https://d18rn0p25nwr6d.cloudfront.net/CIK-0000023217/c54e13b8-22a0-4bae-acbd-c5008504f387.pdf) | `CAG.pdf` | 39, 40, 44, 49 |
| dev | [Baker Hughes](https://www.bakerhughes.com/sites/bakerhughes/files/2025-03/baker_hughes_form_10-k_2024.pdf) | `BKR.pdf` | 48, 57, 58, 59 |
| dev | [Global Payments](https://investors.globalpayments.com/financial-information/all-sec-filings/content/0001123360-25-000011/0001123360-25-000011.pdf) | `GPN.pdf` | 62, 110, 63 |
| test | [Allstate Corporation](https://d5bp8bijhhba2.cloudfront.net/pdf/a3d1642325223bd2287a1d393342ae881b3227d2f167c2b1f76b40fd4cb59bc0.pdf) | `ALL.pdf` | 41, 79, 43, 45 |
| test | [Truist Financial](https://filecache.investorroom.com/mr5ir_truist/997/download/TFC%20Form%2010-K%20-%202024%20-%20Final.pdf) | `TFC.pdf` | 70, 73, 59, 62 |
| test | [Cloudflare](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001477333/2c5ce18c-bb02-4031-89cb-59ff64f22eaf.pdf) | `NET.pdf` | 96, 97, 126, 98 |
| test | [Sempra](https://www.sempra.com/sites/default/files/2025-03/SRE_10-K_2024_Final.pdf) | `SRE.pdf` | 68, 201, 70, 71 |
| test | [Jabil](https://d5bp8bijhhba2.cloudfront.net/pdf/48e88580e4198891f71132d681b2b583cffc5b78818913d9d5f15279b90bf854.pdf) | `JBL.pdf` | 35, 42, 43, 47 |
| test | [Cheniere Energy](https://lngir.cheniere.com/sec-filings/all-sec-filings/content/0000003570-25-000033/0000003570-25-000033.pdf) | `LNG.pdf` | 49, 50, 58, 59 |
| test | [Cintas](https://www.cintas.com/docs/default-source/investor-relations/annual-reports/2024-form-10-k.pdf) | `CTAS.pdf` | 24, 64, 3, 27 |
| test | [Quest Diagnostics](https://s2.q4cdn.com/390454341/files/doc_financials/2024/ar/2024-DGX-Annual-Report-on-Form-10-K-265580-1.pdf) | `DGX.pdf` | 85, 121, 97, 98 |
| test | [Tyson Foods](https://s203.q4cdn.com/483587180/files/doc_financials/2024/ar/TSN-FY2024-10K.pdf) | `TSN.pdf` | 45, 72, 32, 33 |
| test | [Axon Enterprise](https://filecache.investorroom.com/mr5ir_axon/548/AXON_2024_AnnualReport.pdf) | `AXON.pdf` | 132, 143, 144, 146 |
| test | [Constellation Brands](https://ir.cbrands.com/sec-filings/all-sec-filings/content/0000016918-24-000054/0000016918-24-000054.pdf) | `STZ.pdf` | 12, 47, 71, 72 |
| test | [Sysco Corp](https://investors.sysco.com/~/media/Files/S/Sysco-IR/documents/annual-reports/Sysco_2024-Annual-Report_Web.pdf) | `SYY.pdf` | 52, 40, 54, 58 |
| test | [Paychex](https://investor.paychex.com/sec-filings/annual-reports/content/0000950170-24-082958/0000950170-24-082958.pdf) | `PAYX.pdf` | 28, 45 |
| reserve | [eBay](https://ebay.q4cdn.com/610426115/files/doc_financials/2024/q4/eBay-10-K-2024.pdf) | `EBAY.pdf` | 49, 65, 66, 67 |
| reserve | [PPL Corporation](https://filecache.investorroom.com/mr5ir_pplweb2/1207/PPL_2024_Annual_Report.pdf) | `PPL.pdf` | 79, 59, 5, 49 |
| reserve | [EQT Corp](https://s205.q4cdn.com/630272887/files/doc_financials/2024/ar/10K-2024.pdf) | `EQT.pdf` | 13, 76, 16 |
| reserve | [Western Digital](https://d5bp8bijhhba2.cloudfront.net/pdf/1281a898487f85b1b1fc9a9a3fae5e911e0949135b2259a915553933d5695f78.pdf) | `WDC.pdf` | 38, 95, 42, 54 |
