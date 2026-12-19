# Public filing tables for LocalTable 2.2

The initial 95 images show one table per page from 19 different fiscal 2024 reports. Each issuer belongs to exactly one set. The development and held-out sets use different companies from the [earlier expansion](../expansion/README.md). Each grid preserves printed signs and positions. The initial sample contains 1,576 amounts, including 235 negatives and 80 printed percentages, plus 48 printed dashes and 232 blank body cells.

| Manifest | Issuers | Tables | Amounts | Negative amounts |
| --- | ---: | ---: | ---: | ---: |
| [us-dev](us-dev.json) | 5 | 28 | 476 | 101 |
| [us-held](us-held.json) | 8 | 42 | 711 | 106 |
| [intl-dev](intl-dev.json) | 2 | 10 | 125 | 16 |
| [intl-held](intl-held.json) | 4 | 15 | 264 | 12 |

Use the first four sets for development and regression testing once their results have informed a change. Keep the replication sample separate.

## US replication sample

Both reserve sets were frozen before the initial comparison. Together they provide **50 additional tables from six other US issuers** with 752 amounts, including 106 negatives and 51 printed percentages. These 50 tables serve as a single replication sample. Keep both sets unseen until the revised candidate and scorer are frozen. The `extra-dev` name preserves the original reserve assignment. No table from that set was used for development.

| Manifest | Issuers | Tables | Amounts | Negative amounts |
| --- | ---: | ---: | ---: | ---: |
| [extra-dev](extra-dev.json) | 2 | 20 | 281 | 41 |
| [extra-held](extra-held.json) | 4 | 30 | 471 | 65 |

The [2.1 selection list](../expansion/README.md#sampling-and-exclusions) included Gilead after the quota was reached. None of the six issuers contributed tables to the 2.1 benchmark or the initial 2.2 sample. Group results by issuer when estimating uncertainty. Several tables from one filing may share a layout.

## Reproduce the inputs

Use Python 3.13 and Poppler 26.12.0 on macOS. Download the PDFs for one set into `dist/filings22-reports` under the filenames below. From the project root, run the offline tests and rebuild in a fresh folder.

```sh
python3.13 -IBS Tests/PublicFilings/filings22/test_filings.py
python3.13 -IBS Tests/PublicFilings/filings22/rebuild.py \
  --set us-dev --sources dist/filings22-reports --work dist/us-dev
(cd dist/us-dev && shasum -a 256 -c LOCK.sha256)
```

To reproduce the replication sample, place the six additional PDFs in the same source folder and rebuild both sets.

```sh
(
  set -e
  for group in extra-dev extra-held; do
    python3.13 -IBS Tests/PublicFilings/filings22/rebuild.py \
      --set "$group" --sources dist/filings22-reports --work "dist/$group"
    (cd "dist/$group" && shasum -a 256 -c LOCK.sha256)
  done
)
```

The [renderer](../expansion/rebuild.py) verifies each PDF, reference grid, and PNG against its manifest. A different PDF, font, or rendering tool may change the result. Only the code and manifests are distributed. With a staged runtime, add `--run --root dist/pane/stage` to the rebuild command and use another fresh output folder for a [scored run](../independent.py).

| Set | Report | Filename | Tables |
| --- | --- | --- | ---: |
| us-dev | [Walt Disney](https://thewaltdisneycompany.com/app/uploads/2025/01/2024-Annual-Report.pdf) | `DIS.pdf` | 7 |
| us-dev | [Johnson & Johnson](https://s203.q4cdn.com/636242992/files/doc_financials/2024/q4/Form-10-K-2024-as-filed-13Feb2025.pdf) | `JNJ.pdf` | 7 |
| us-dev | [Netflix](https://s22.q4cdn.com/959853165/files/doc_financials/2024/ar/Netflix-10-K-01272025.pdf) | `NFLX.pdf` | 3 |
| us-dev | [Lockheed Martin](https://www.lockheedmartin.com/content/dam/lockheed-martin/eo/documents/annual-reports/lockheed-martin-annual-report-2024.pdf) | `LMT.pdf` | 7 |
| us-dev | [ConocoPhillips](https://static.conocophillips.com/files/resources/2024-annual-report.pdf) | `COP.pdf` | 4 |
| us-held | [Procter & Gamble](https://www.annualreports.com/HostedData/AnnualReportArchive/p/NYSE_PG_2024.pdf) | `PG.pdf` | 7 |
| us-held | [Yum! Brands](https://s2.q4cdn.com/890585342/files/doc_financials/2024/ar/annual-report-2024/downloads/pdf/2024-annual-report.pdf) | `YUM.pdf` | 7 |
| us-held | [Visa](https://s1.q4cdn.com/050606653/files/doc_financials/2024/ar/Visa-Fiscal-2024-Annual-Report.pdf) | `V.pdf` | 2 |
| us-held | [Mastercard](https://s25.q4cdn.com/479285134/files/doc_financials/2024/q4/MA-12-31-2024-10-K-as-filed-with-exhibits.pdf) | `MA.pdf` | 1 |
| us-held | [Bank of America](https://investor.bankofamerica.com/regulatory-and-other-filings/annual-reports/content/0000070858-25-000139/0000070858-25-000139.pdf) | `BAC.pdf` | 7 |
| us-held | [S&P Global](https://s29.q4cdn.com/690959130/files/doc_financials/2024/ar/S-P-Global-2024-Annual-Report.pdf) | `SPGI.pdf` | 7 |
| us-held | [AT&T](https://investors.att.com/~/media/Files/A/ATT-IR-V2/financial-reports/t-2024-12-31-10k-final.pdf) | `T.pdf` | 7 |
| us-held | [Duke Energy](https://s201.q4cdn.com/583395453/files/doc_events/2025/03/2024-Annual-Report.pdf) | `DUK.pdf` | 4 |
| intl-dev | [Royal Bank of Canada](https://www.rbc.com/investor-relations/_assets-custom/pdf/ar_2024_e.pdf) | `RY.pdf` | 5 |
| intl-dev | [Brookfield Asset Management](https://bam.brookfield.com/sites/brookfield-bam/files/BAM-IR-Master/Annual-Reports/2024/2024%20Q4%20BAM%20Ltd%2010-K%20-%20English.pdf) | `BAM.pdf` | 5 |
| intl-held | [SAP](https://www.sap.com/docs/download/investors/2024/sap-2024-annual-report-form-20f.pdf) | `SAP.pdf` | 5 |
| intl-held | [Shell](https://www.shell.com/investors/results-and-reporting/annual-report-archive/_jcr_content/root/main/section_812377294/tabs/tab_copy/text.multi.stream/1752580693041/6c20b8111738b9a590ba145f0d1c4fa0e530dae0/shell-annual-report-2024.pdf) | `SHEL.pdf` | 5 |
| intl-held | [HSBC](https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2024/annual/pdfs/hsbc-holdings-plc/250220-hsbc-holdings-plc-form-20-f.pdf) | `HSBC.pdf` | 2 |
| intl-held | [Toronto-Dominion Bank](https://www.td.com/content/dam/tdcom/canada/about-td/pdf/quarterly-results/2024/q4/2024-annual-report-en.pdf) | `TD.pdf` | 3 |
| extra-dev | [Gilead Sciences](https://s29.q4cdn.com/585078350/files/doc_events/2024-Annual-Report-on-Form-10-K.pdf) | `GILD.pdf` | 10 |
| extra-dev | [FedEx](https://s21.q4cdn.com/665674268/files/doc_financials/2024/q4/8b5589de-a765-4fc7-b41b-162ef233ee5e.pdf) | `FDX.pdf` | 10 |
| extra-held | [Ecolab](https://s204.q4cdn.com/218790897/files/doc_financials/2024/ar/2024-Annual-Report.pdf) | `ECL.pdf` | 10 |
| extra-held | [Bristol Myers Squibb](https://www.bms.com/assets/bms-ar/documents/2024/bms-2024-10-K.pdf) | `BMY.pdf` | 10 |
| extra-held | [HCA Healthcare](https://s23.q4cdn.com/949900249/files/doc_financials/2024/ar/hca-healthcare-2024-annual-report-to-shareholders-final.pdf) | `HCA.pdf` | 7 |
| extra-held | [Becton Dickinson](https://investors.bd.com/sec-filings/all-sec-filings/content/0000010795-24-000084/0000010795-24-000084.pdf) | `BDX.pdf` | 3 |

## Selection and limitations

We fixed the source order and split before preparing the images. The rows above show the reports retained, in selection order. Missing or unusable PDFs and reports without qualifying tables were skipped. We limited each group to its predeclared number of eligible pages. This is a convenience sample. The international sets contain English-language reports from non-US issuers using decimal points. They do not test decimal commas. All the images are digital renderings. Report original paper scans and photographs separately.

- Walk pages in PDF order and select the first eligible excerpt, up to seven per initial US issuer, five per international issuer, and ten per reserve issuer. Use the descending two- or three-year heading beginning with 2024, one label column, and three to eight financial rows. Keep intervening sections. Stop at a layout break, unrelated content, or another header
- Exclude unclear label columns, incomplete values, unresolvable reading order, non-financial operating counts and volumes, personal information, and tables whose clipped text differs from the reference. Exclude repeated statements when two or more shared pairs of leading amounts account for at least 40% of the smaller distinct row set, ignoring signs and grouping
- Each manifest records a one-based page number, zero-based starting line, reviewed wrapped-label joins, and the crop in pixels from the top left at 110 dpi. Preserve dashes and blanks. Only individual cells bearing a percent sign score as an Excel percentage. Values under a percentage heading without a printed sign remain in printed percentage points
- Exclusion examples include production volumes at ConocoPhillips, headcounts at HSBC, notes columns in several SAP and Shell statements, and multiple wrapped labels after the corresponding numbers on Netflix page 41
- Rebuild grids from native PDF word positions. Check each against Poppler's clipped layout text and compare character counts with PDFKit, allowing spacing and dotted leaders. Inspect a rendered example from each issuer and rebuild all images and references byte for byte. No OCR output informed selection or reference creation

When combining historical and modern reports, group different annual reports from one company together (e.g., AT&T). The PDF checks can share errors, and matching character counts cannot prove cell order. The sample favors annual tables with recoverable native text. Multiple pages from one company may share layouts. These test cases have no independent human sign-off.
