# Public financial statements for LocalTable 2.3

The original 90 excerpts come from fiscal 2024 annual reports and 10-K filings by 19 US-listed companies. A [separate replication sample](#replication-sample) adds 50 tables from ten other companies. They cover income statements, balance sheets, cash flows, and notes. The images are digital PDF renderings. Analyze paper scans and photographs separately.

| | [Development](financial-dev.json) | [Held out](financial-test.json) |
| --- | ---: | ---: |
| Companies | 8 | 11 |
| Tables | 35 | 55 |
| Tables with two or three header rows | 15 | 27 |
| Tables with negative values | 25 | 27 |
| Numeric targets | 603 | 969 |
| Negative targets | 113 | 150 |
| Printed percentages | 34 | 78 |
| Printed dashes | 26 | 21 |

No issuer appears in both sets or in the earlier [2.1](../expansion/README.md) and [2.2](../filings22/README.md) filing samples. Use only `financial-dev` to guide changes. Freeze the candidate and scorer before running `financial-test`. Once results have informed a change, treat those cases as regression tests. Several pages from one company share a layout, so estimate uncertainty by company.

## Rebuild without OCR

The manifests include source links, crop instructions, and checksums. The original documents and rendered images stay outside Git. Save the linked PDFs for one group under the exact filenames below in `dist/filings23-reports`. Use Python 3.13 and Poppler 26.12.0 on macOS. From the project root, choose a new output directory for each rebuild.

```sh
python3.13 -IBS Tests/PublicFilings/filings23/test_filings23.py
python3.13 -IBS Tests/PublicFilings/filings23/rebuild.py \
  --set financial-dev --sources dist/filings23-reports --work dist/financial-dev
(cd dist/financial-dev && shasum -a 256 -c LOCK.sha256)
```

For the second group, replace `financial-dev` with `financial-test` in both commands. The script checks each PDF, grid, and PNG before publishing `images/`, `images.json`, and `references.json` for the [fixed-position scorer](../independent.py). Poppler may report an invalid font weight. The sample rebuilt byte for byte with the stated version. A changed report, parser, or font can cause a checksum failure.

## Source reports

PDF pages start at one. Page order below follows selection order.

| Group | Report | Filename | Pages |
| --- | --- | --- | --- |
| dev | [Advanced Micro Devices](https://d1io3yog0oux5.cloudfront.net/amd/sec/0000002488-25-000012/0000002488-25-000012.pdf) | `AMD.pdf` | 50, 51, 52, 57, 60 |
| dev | [Lowe’s](https://corporate.lowes.com/sites/lowes-corp/files/2025-04/Lowes_2024_Annual_Report_Website.pdf) | `LOW.pdf` | 40, 42, 44 |
| dev | [Best Buy](https://d18rn0p25nwr6d.cloudfront.net/CIK-0000764478/f2ef9ce4-39c4-41b1-a1cf-1330a30b7484.pdf) | `BBY.pdf` | 35, 36, 37, 45, 46 |
| dev | [American Express](https://s26.q4cdn.com/747928648/files/doc_financials/2024/ar/v2/American-Express-2024-Annual-Report.pdf) | `AXP.pdf` | 65, 81, 86, 111, 112 |
| dev | [CBRE Group](https://ir.cbre.com/financial-reports/sec-filings/content/0001138118-25-000005/0001138118-25-000005.pdf) | `CBRE.pdf` | 44, 39, 50, 51, 59 |
| dev | [Kinder Morgan](https://d5bp8bijhhba2.cloudfront.net/pdf/b2cfe33071a82c587df359913cf701f5f710644f9eecb19b6475771da0c4e399.pdf) | `KMI.pdf` | 45, 51, 52, 57, 67 |
| dev | [Bank of New York Mellon](https://www.bny.com/assets/corporate/documents/pdf/investor-relations/form-10-k-2024.pdf) | `BK.pdf` | 102, 216, 107, 120, 133 |
| dev | [Cadence Design Systems](https://s206.q4cdn.com/597110084/files/doc_financials/2024/ar/Cadence-Annual-Report-2024.pdf) | `CDNS.pdf` | 42, 36 |
| test | [Medtronic](https://filecache.investorroom.com/mr5ir_medtronic/769/MDT%20%28Medtronic%20plc.%29%20%20%2810-K%29%202024-06-20.pdf_.pdf) | `MDT.pdf` | 34, 44, 42, 45, 56 |
| test | [Dow](https://corporate.dow.com/content/dam/corp/documents/finance/161-00893-01-0225-dow-2024-annual-report.pdf) | `DOW.pdf` | 54, 131, 49, 50, 76 |
| test | [Intuit](https://investors.intuit.com/sec-filings/all-sec-filings/content/0000896878-24-000039/0000896878-24-000039.pdf) | `INTU.pdf` | 48, 7, 50, 60, 61 |
| test | [PNC Financial Services Group](https://investor.pnc.com/sec-filings/all-sec-filings/content/0000713676-25-000027/0000713676-25-000027.pdf) | `PNC.pdf` | 44, 49, 127, 77, 97 |
| test | [Automatic Data Processing](https://s205.q4cdn.com/887941133/files/doc_financials/2024/ar/adp-fy24-10-k.pdf) | `ADP.pdf` | 65, 51, 31, 40, 49 |
| test | [EOG Resources](https://filecache.investorroom.com/mr5ir_eogresources2/391/2024-Annual-Report-Web-Ready.pdf) | `EOG.pdf` | 76, 88, 78, 87, 93 |
| test | [3M](https://investors.3m.com/financials/sec-filings/content/0000066740-25-000006/0000066740-25-000006.pdf) | `MMM.pdf` | 20, 45, 46, 48, 49 |
| test | [Pfizer](https://d18rn0p25nwr6d.cloudfront.net/CIK-0000078003/57d093cc-e0cb-4361-8a1d-713890354618.pdf) | `PFE.pdf` | 41, 39, 61, 62, 65 |
| test | [D.R. Horton](https://investor.drhorton.com/~/media/Files/D/D-R-Horton-IR/documents/2024-dhi-annual-report.pdf) | `DHI.pdf` | 49, 51, 74, 75, 77 |
| test | [Lam Research](https://filecache.investorroom.com/mr5ir_lamresearch2/1414/download/LAM%20RESEARCH%20CORP_BOOKMARKS_2024_V1.pdf) | `LRCX.pdf` | 134, 145, 135, 142, 146 |
| test | [United Rentals](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001067701/0ec70ee1-8f0d-4042-8c2e-e8207d620f61.pdf) | `URI.pdf` | 35, 47, 7, 52, 53 |

## Sampling and checks

The issuer order, group assignment, quotas, and eligibility rules were set before recognition. The report archive was unavailable, so the retained filings use public company and investor-relations links. We skipped unavailable or mismatched files, and excluded ambiguous layouts (e.g., adjacent statements on the same lines in Goldman Sachs and an extra country column in Dow). The retained companies are a convenience sample.

| Group | Candidate tickers in order |
| --- | --- |
| dev | AMD, CVX, LOW, TJX, ABNB, GS, SO, BBY, AXP, MDLZ, DVN, ROK, MCD, CBRE, BAX, KMI, FIS, MAR, RSG, CMG, CL, BK, CDNS, MELI |
| test | GOOGL, WFC, MDT, DOW, ROST, RTX, INTU, PNC, BKNG, MPC, ADP, OXY, CMI, CI, CVS, APD, EOG, MMM, TMO, BIIB, MU, PGR, PFE, NEE, HAL, EMR, DHI, PYPL, LRCX, URI, SCHW, PLD, NEM, ABT |

The initial list included alternates. We stopped when the quotas were met with Cadence and United Rentals. Eligibility and source availability determined which candidates supplied tables.

- Search in page order for one eligible excerpt per page, up to five pages per issuer. Prefer a multi-line heading, a negative amount, and a printed percentage if available, then fill from the remaining pages in order. Use two or three consecutive annual columns ending in 2024, one label column, and three to ten financial rows plus intervening sections
- Exclude personal records, operating counts, incomplete rows, unclear wraps, and repeated statements. Treat tables as overlapping when they share two or more distinct pairs of leading amounts covering at least 40% of the shorter set, ignoring signs and grouping
- Use the [annual grid extractor](../expansion/rebuild.py) with native Poppler word positions. Each `crop` gives the top-left x and y, width, and height in pixels at 110 dpi. The zero-based `start` points to the years. The optional `before` gives word counts per cell on the preceding period line. The optional `unit` gives the zero-based anchor column of a following unit legend. Store spanning captions at the first covered column. The `joins` indices identify reviewed wrapped labels relative to the years line
- Keep blanks, printed dashes, and percentages distinct. Only a printed percent sign in an amount cell changes its scale. Compare the flattened grid with clipped Poppler layout text and independently compare character counts with PDFKit after whitespace and decorative leader normalization. Check a rendered example from every issuer. Neither check can guarantee every cell position

The selection favors recoverable English text, US-style numeric notation, and annual columns. Multi-line headings and negatives were deliberately sought, so their frequency cannot estimate how common they are in user documents. No OCR result informed selection, transcription, or exclusions.

## Replication sample

After the original holdout informed a revision, we selected and froze [50 additional tables](financial-reserve.json) for a separate check. Keep the results separate from the first 90 and group by issuer. These tables include 1,020 numeric targets, 188 negatives, 33 printed percentages, and 34 dashes. Twenty-six have multi-line headers and 27 contain negative values. Rebuild using the commands above with `financial-reserve` in place of `financial-dev`.

We used the same fiscal year, source checks, and layout rules with five pages per new issuer. We skipped tables containing only percentages and excluded ambiguous text, including interleaved columns and records that PDFKit could not verify. The candidate order through the quota was EL, ITW, LUV, NUE, WHR, MOS, HPE, USB, DD, TGTX, CSX, FOXA, LULU, XEL, HON, AIG, FSLR, LLY, KMB, TMUS, O, CME, BWA, LYB, MPWR, THO, TRV.

| Report | Filename | Pages |
| --- | --- | --- |
| [The Estée Lauder Companies](https://media.elcompanies.com/files/e/estee-lauder-companies/global/investors/investor-resources/toolkit/form-10k-08192024.pdf) | `EL.pdf` | 46, 50, 70, 71, 72 |
| [Nucor](https://s202.q4cdn.com/531038915/files/doc_financials/2025/ar/2024-Nucor-Annual-Report.pdf) | `NUE.pdf` | 70, 105, 72, 73, 90 |
| [The Mosaic Company](https://s1.q4cdn.com/823038994/files/doc_financials/2024/ar/FINAL-2024_Annual_Report.pdf) | `MOS.pdf` | 36, 60, 37, 38, 39 |
| [Hewlett Packard Enterprise](https://investors.hpe.com/~/media/Files/H/HP-Enterprise-IR/documents/10-K-123124.pdf) | `HPE.pdf` | 61, 69, 64, 65, 80 |
| [U.S. Bancorp](https://s203.q4cdn.com/711684571/files/doc_financials/2024/ar/2024-US-Bancorp-Annual-Report.pdf) | `USB.pdf` | 46, 61, 25, 42, 55 |
| [Xcel Energy](https://d18rn0p25nwr6d.cloudfront.net/CIK-0000072903/e2853810-9fe1-4df5-89d1-e14f11e5c841.pdf) | `XEL.pdf` | 49, 48, 50, 51, 89 |
| [American International Group](https://www.aig.com/content/dam/aig/america-canada/us/documents/investor-relations/annual-report/aig-2024-annual-report.pdf) | `AIG.pdf` | 66, 151, 65, 67, 79 |
| [Kimberly-Clark](https://www.kimberly-clark.com/-/media/kimberly/pdf/annual-report/kmb-kimberlyclark-corporation--10k-20250213pdf.pdf) | `KMB.pdf` | 34, 35, 67, 38, 39 |
| [THOR Industries](https://s23.q4cdn.com/270606922/files/doc_financials/2024/ar/THOR-2024-Annual-Report.pdf) | `THO.pdf` | 94, 76, 73, 74, 80 |
| [The Travelers Companies](https://s26.q4cdn.com/410417801/files/doc_financials/2024/q4/Form-10-K.pdf) | `TRV.pdf` | 63, 156, 65, 68, 70 |
