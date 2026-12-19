# Public financial tables for LocalTable 2.5

The 120 excerpts come from fiscal 2024 annual filings by 31 US-listed companies. These are digital PDF crops. Report scans and camera photos separately.

| | [Development](financial-dev.json) | [Blind test](financial-test.json) |
| --- | ---: | ---: |
| Companies | 11 | 20 |
| Tables | 40 | 80 |
| Tables with multiple header rows | 25 | 57 |
| Tables with negative amounts | 20 | 37 |
| Numeric targets | 590 | 1,286 |
| Negative targets | 106 | 169 |
| Printed percentages | 52 | 50 |
| Printed dashes | 19 | 55 |

Use development examples to guide changes. Freeze the reader and [scorer](../independent.py) before the blind test. Once test results guide changes, those tables become regression tests. Keep each company's pages together when estimating uncertainty because they share layouts and sometimes figures.

## Rebuild locally

The manifests include the public PDF links, report hashes, page coordinates, and checksums for the grids, images, and indexes. Download the reports for one group under the exact filenames below to `dist/filings25-reports/`. The original PDFs and images stay outside Git.

Use Python 3.13 and Poppler 26.12.0 on macOS to reproduce the recorded rendering. The first command checks the manifests offline with Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/filings25/test_filings25.py
group=financial-dev
python3.13 -IBS Tests/PublicFilings/filings25/rebuild.py \
  --set "$group" --sources dist/filings25-reports --work "dist/$group"
(cd "dist/$group" && shasum -a 256 -c LOCK.sha256)
```

Run from the project root with a fresh output directory. For the second group, use `group=financial-test`. The [shared extractor](../filings23/rebuild.py) checks every PDF, grid, and PNG before publishing `images/`, `images.json`, `references.json`, and `LOCK.sha256`. A changed report, font, or Poppler version can cause a checksum failure.

## Selection and validation

The issuer order and quotas were set before recognition. We used new companies in each group. The lists below stop when the quota was reached. Of 62 candidates, 31 contributed tables. The rest lacked a suitable public report or eligible layout. For example, we excluded a filing where rendered amounts lost digits at the right edge even though two native text readers agreed.

- **Development**  ABBV, AVGO, BAX, CMG, CHTR, FICO, ETN, BSX, AFL, LEN, ZM, BKNG, VRSK, DHR, MAR, OXY, APD, LYV, ROK, BWA, TWLO, HAL, CCL, AMT
- **Blind test**  SNPS, CB, PANW, EMR, AON, ZBRA, AWK, MKC, CSCO, VMC, HUM, AZO, CRWD, WY, HLT, IRM, IBKR, AEP, DVA, CHD, RJF, ETSY, ISRG, DBX, TRIP, DPZ, DUOL, FSLR, FANG, IDXX, CMI, CNC, BALL, WDAY, STX, ITW, FIS, FITB

We followed the [2.4 selection rules](../filings24/README.md). Each company contributes up to four excerpts, one per page. Prefer multi-line headings, negatives, and explicit percentages when available, then fill in page order. Keep one label column, two or three annual periods ending in 2024, and three to ten financial rows plus intermediate headings. Exclude operating counts, percentage-only tables, incomplete rows, and ambiguous wraps. Avoid repeated statements sharing at least two distinct pairs of leading amounts that cover 40% or more of the shorter set, ignoring signs and grouping.

Each `crop` gives the top-left x and y, width, and height in pixels at 110 dpi. The zero-based `start` points to the years. The optional `before` and `years` give word counts per column on the preceding line and the years line, respectively. This keeps superscript footnotes beside the correct years. The `unit` field anchors a following unit caption. The `joins` indices identify wrapped labels relative to the years line. Keep blanks and printed dashes separate. Only a printed percent sign changes a cell's scale.

During preparation, we checked the clipped Poppler text against the native grid and compared normalized character counts with Apple PDFKit. We also checked PDFKit selections for all 1,950 printed amounts and dashes. Two neighboring cells required checking the full row and the rendering because PDFKit joined a closing parenthesis to a dash. We visually inspected all 120 crops for clipping and layout. Before scoring, we corrected one heading that shifted footnotes from the ends of two years to the start of the following years. Images and numeric targets were unchanged. These checks reduce transcription risk but cannot guarantee every label.

The sample favors recoverable English text, US number formatting, and annual columns. We deliberately sought complex headers and negative amounts. Use paired comparisons within this sample and avoid extrapolating those frequencies to all user documents.

## Source reports

Pages are one-based PDF positions in selection order.

| Group | Report | Filename | Pages |
| --- | --- | --- | --- |
| dev | [Baxter International](https://d18rn0p25nwr6d.cloudfront.net/CIK-0000010456/a3e6d6f7-5f40-4863-8003-a46651def55b.pdf) | `BAX.pdf` | 54, 55, 70, 73 |
| dev | [Charter Communications](https://d5bp8bijhhba2.cloudfront.net/pdf/017e6635da8327047f044f3bb47d0b278a848a3e3ad674a76ef009e42ad1ee35.pdf) | `CHTR.pdf` | 47, 50, 80, 88 |
| dev | [Boston Scientific](https://d5bp8bijhhba2.cloudfront.net/pdf/238c021563406891430f35447f60de226cb308ddd0bd13efb9ef9c5fb8df28f5.pdf) | `BSX.pdf` | 47, 109, 49, 66 |
| dev | [Aflac](https://s24.q4cdn.com/367535798/files/doc_financials/2024/q4/d70b20ea-3736-4c56-8496-c04514873ac5.pdf) | `AFL.pdf` | 87, 54, 41, 44 |
| dev | [Lennar Corporation](https://investors.lennar.com/~/media/Files/L/Lennar-IR-V3/documents/annual-reports/annual-report-2024.pdf) | `LEN.pdf` | 46, 48, 49, 50 |
| dev | [Booking Holdings](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001075531/e0e850e1-13b4-4573-9f95-32ab043c6488.pdf) | `BKNG.pdf` | 40, 44, 61, 62 |
| dev | [Danaher](https://filecache.investorroom.com/mr5ir_danaher/911/download/Danaher%202024%20Annual%20Report.pdf) | `DHR.pdf` | 57, 59, 56, 58 |
| dev | [Live Nation Entertainment](https://investors.livenationentertainment.com/sec-filings/all-sec-filings/content/0001335258-25-000028/0001335258-25-000028.pdf) | `LYV.pdf` | 89, 91 |
| dev | [Rockwell Automation](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001024478/ea22f616-21a6-4cac-89f3-bbc2695b0918.pdf) | `ROK.pdf` | 26, 30, 71, 25 |
| dev | [Carnival Corporation & plc](https://www.carnivalcorp.com/wp-content/uploads/2024/08/2024-Form-10-K_MA_Final.pdf) | `CCL.pdf` | 52, 49, 53, 54 |
| dev | [American Tower](https://d5bp8bijhhba2.cloudfront.net/pdf/046cc2d3d3dfed3842a87fe97e604c0322274005a58692b93d11024e8b44a463.pdf) | `AMT.pdf` | 54, 107 |
| test | [Synopsys](https://d18rn0p25nwr6d.cloudfront.net/CIK-0000883241/f9315b67-db01-4c63-a749-f637e5ee0a50.pdf) | `SNPS.pdf` | 38, 62, 58, 59 |
| test | [Chubb Limited](https://s201.q4cdn.com/471466897/files/doc_financials/2024/q4/Chubb-Limited-2024-10-K-Final.pdf) | `CB.pdf` | 131, 72, 86, 91 |
| test | [Palo Alto Networks](https://d5bp8bijhhba2.cloudfront.net/pdf/df1fa9ade88e6b4edbf1ecae96ba19ff85e0ca60df3a70b91b0d22d9906faddf.pdf) | `PANW.pdf` | 46, 47, 48, 53 |
| test | [Aon plc](https://filecache.investorroom.com/mr5ir_aon/600/Aon%20plc%202024%2010-K%20%2810%29.pdf) | `AON.pdf` | 35, 43, 45, 48 |
| test | [Zebra Technologies](https://s23.q4cdn.com/838148541/files/doc_financials/2024/q4/06132868-3b98-44a9-b244-f292f998adc0.pdf) | `ZBRA.pdf` | 36, 45, 46, 48 |
| test | [American Water Works](https://s26.q4cdn.com/750150140/files/doc_financials/2024/q4/63409120-157d-41c9-b0e6-c968fa9e58f2.pdf) | `AWK.pdf` | 60, 109, 61, 62 |
| test | [Cisco Systems](https://www.cisco.com/c/dam/en_us/about/annual-report/2024-cisco-full-annual-report.pdf) | `CSCO.pdf` | 111, 65, 116, 53 |
| test | [Weyerhaeuser](https://filecache.investorroom.com/mr5ir_weyerhaeuser/1077/download/WY_10K_2024_Q4.pdf) | `WY.pdf` | 65, 58, 55, 59 |
| test | [Iron Mountain](https://s204.q4cdn.com/148941814/files/doc_financials/2024/q4/IRM-2024-10K-As-Filed.pdf) | `IRM.pdf` | 35, 53, 73, 78 |
| test | [American Electric Power](https://docs.aep.com/docs/investors/filings/docs/AEP_10K_2024.pdf) | `AEP.pdf` | 72, 311, 82, 88 |
| test | [DaVita Inc.](https://investors.davita.com/wp-content/uploads/sites/3/2025/11/2025-Annual-Report-vF-website-1.pdf) | `DVA.pdf` | 78, 80, 119, 93 |
| test | [Etsy](https://investors.etsy.com/_assets/_dce7b358ce055d486ce5e99bfbed7eca/etsy/db/1016/9712/pdf/2024-Etsy-AR.pdf) | `ETSY.pdf` | 94, 95, 98, 99 |
| test | [Domino’s Pizza](https://d5bp8bijhhba2.cloudfront.net/pdf/04e3e68b8e46d2986de2ff753556a8b84fdbb770c1208392a3e4bc0c5bc225c9.pdf) | `DPZ.pdf` | 49, 39, 41, 45 |
| test | [First Solar](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001274494/e79628c5-f033-4b44-aae3-57b8fdd52106.pdf) | `FSLR.pdf` | 78, 64, 79, 82 |
| test | [Cummins](https://investor.cummins.com/sec-filings/all-sec-filings/content/0000026172-25-000007/0000026172-25-000007.pdf) | `CMI.pdf` | 33, 37, 46, 38 |
| test | [Centene](https://filecache.investorroom.com/mr5ir_centene/721/CNC%20%28Centene%20Corporation%29%20%20%2810-K%29%202025-02-18.pdf_.pdf) | `CNC.pdf` | 7, 8, 61, 63 |
| test | [Ball Corporation](https://investors.ball.com/sec-filings/all-sec-filings/content/0001558370-25-001190/0001558370-25-001190.pdf) | `BALL.pdf` | 24, 28, 26, 31 |
| test | [Workday](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001327811/1a91a5a3-b5bf-4035-a85c-6824cf9f04cf.pdf) | `WDAY.pdf` | 23, 141, 139, 137 |
| test | [Seagate Technology](https://d18rn0p25nwr6d.cloudfront.net/CIK-0001137789/f1cf6e66-78f7-4f6d-9090-b521bc50340a.pdf) | `STX.pdf` | 39, 43, 50, 52 |
| test | [Fifth Third Bancorp](https://s23.q4cdn.com/252949160/files/doc_financials/2024/ar/FITB-12-31-2024-Annual-Report-Final.pdf) | `FITB.pdf` | 141, 54, 64, 51 |
