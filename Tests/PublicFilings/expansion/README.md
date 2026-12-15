# Additional financial tables from fiscal 2024 reports

These 150 excerpts come from 150 different pages in 15 annual reports or 10-K filings. Each image shows one table at one resolution. The sets share no issuer or document. Keep their results separate. The sealed set is reserved for evaluation after freezing the candidate. Once results inform a code change, use fresh issuers for the next independent check.

| | [Main](main.json) | [Sealed](sealed.json) |
| --- | ---: | ---: |
| Issuers | 12 | 3 |
| Images | 120 | 30 |
| Two-year / three-year tables | 45 / 75 | 12 / 18 |
| Numeric targets | 1,839 | 463 |
| Header positions | 435 | 108 |
| Row labels | 823 | 203 |
| Blank body cells | 290 | 58 |
| Printed dashes, including those with a currency sign | 41 | 5 |

## Rebuild locally

Use Python 3.13 and Poppler (`brew install poppler`). The reference images were generated on macOS with Poppler 26.12.0. Changes in Poppler, fonts, or PNG encoding can change hashes. The [rebuild script](rebuild.py) stops on a different report, grid, or rendering. It runs offline and reads only the PDFs you supply. No reports, table images, transcriptions, or recognition output are included here.

Download the linked editions for the desired set and save them under the listed names in `dist/expansion-reports`. Links are also in each manifest beside the pinned SHA-256 hashes. If a host changes a document, use a previously saved copy with the same digest.

| Set | Source PDF | Local filename | Images |
| --- | --- | --- | ---: |
| main | [NVIDIA](https://www.annualreports.com/HostedData/AnnualReportArchive/n/NASDAQ_NVDA_2024.pdf) | `NVDA.pdf` | 3 |
| main | [Intel](https://www.annualreports.com/HostedData/AnnualReportArchive/i/NASDAQ_INTC_2024.pdf) | `INTC.pdf` | 12 |
| main | [Adobe](https://www.annualreports.com/HostedData/AnnualReportArchive/a/NASDAQ_ADBE_2024.pdf) | `ADBE.pdf` | 12 |
| main | [Oracle](https://www.annualreports.com/HostedData/AnnualReportArchive/o/NYSE_ORCL_2024.pdf) | `ORCL.pdf` | 12 |
| main | [Salesforce](https://s205.q4cdn.com/626266368/files/doc_financials/2024/ar/salesforce-fy24-annual-report.pdf) | `CRM.pdf` | 12 |
| main | [Caterpillar](https://s25.q4cdn.com/358376879/files/doc_financials/2024/q4/d10913c3-95ae-450c-9432-f55a05fa18c0.pdf) | `CAT.pdf` | 12 |
| main | [Deere](https://www.annualreports.com/HostedData/AnnualReportArchive/d/NYSE_DE_2024.pdf) | `DE.pdf` | 4 |
| main | [UPS](https://investors.ups.com/sec-filings/annual-filings/content/0001090727-25-000019/0001090727-25-000019.pdf) | `UPS.pdf` | 12 |
| main | [Qualcomm](https://s204.q4cdn.com/645488518/files/doc_downloads/2025/07/Annual-Report-on-Form-10-K-of-Qualcomm-Incorporated-for-the-fiscal-year-ended-29-September-2024.pdf) | `QCOM.pdf` | 12 |
| main | [Merck](https://www.merck.com/wp-content/uploads/sites/124/2025/02/0001628280-25-007732.pdf) | `MRK.pdf` | 12 |
| main | [ExxonMobil](https://investor.exxonmobil.com/sec-filings/annual-reports/content/0001193125-25-073990/0001193125-25-073990.pdf) | `XOM.pdf` | 12 |
| main | [Amgen](https://www.amgen.com/stories/2025/04/-/media/Themes/CorporateAffairs/amgen-com/amgen-com/downloads/investors/2024-annual-report-letter-and-10k.pdf) | `AMGN.pdf` | 5 |
| sealed | [Costco](https://s201.q4cdn.com/287523651/files/doc_financials/2024/ar/COST-2024-Annual-Report.pdf) | `COST.pdf` | 12 |
| sealed | [Nike](https://s1.q4cdn.com/806093406/files/doc_financials/2024/ar/427857-1-_7_Nike-2024-Combo_Form-10-K_WR.pdf) | `NKE.pdf` | 12 |
| sealed | [Starbucks](https://s203.q4cdn.com/326826266/files/doc_financials/2024/ar/Starbucks-Fiscal-2024-Annual-Report.pdf) | `SBUX.pdf` | 6 |

From the repository root, run the offline tests and rebuild the main set. The tests require no PDFs or OCR. The second command writes `images/`, `images.json`, `references.json`, and `LOCK.sha256` under a new output directory. It checks every reference and rendered PNG before making the directory available.

```sh
python3.13 -I -B -S Tests/PublicFilings/expansion/test_expansion.py
python3.13 -I -B -S Tests/PublicFilings/expansion/rebuild.py \
  --set main --sources dist/expansion-reports --work dist/expansion-main
(cd dist/expansion-main && shasum -a 256 -c LOCK.sha256)
```

For a scored run, use a fresh output directory with the staged Mac runtime. This invokes local recognition and simulates insertion without opening Excel. For the separate evaluation, change `--set main` to `--set sealed` and give it a different output directory.

```sh
python3.13 -I -B -S Tests/PublicFilings/expansion/rebuild.py \
  --set main --sources dist/expansion-reports --work dist/expansion-score \
  --run --root dist/pane/stage
```

See the [fixed-grid scorer](../independent.py) and [metric definitions](../independent/README.md). The numeric score counts typed Excel values, signs, and percent flags at their original positions. Missing reads remain in the denominator. A shifted row can cost several correct numbers. Also inspect complete tables, header and label errors, currency omissions, and simulated automatic insertions with errors.

## Sampling and exclusions

The issuer order, quotas, one-page limit, crop scale, and excerpt rules were specified before testing. The fixed manifests record the final page choices, native line ranges, wrapped lines, and crop geometry. Selection and references used no OCR results.

| Set | Issuers in selection order |
| --- | --- |
| Main | NVDA, INTC, ADBE, ORCL, CRM, CSCO, CAT, DE, HON, MMM, UPS, PFE, AVGO, QCOM, TXN, AMAT, ABT, MRK, IBM, RTX, UNP, CVX, XOM, AMGN, AMD, LMT, GOOGL, MAR, PG, JNJ, NEE, GILD, COP |
| Sealed | COST, NKE, SBUX, MDLZ, CL, LOW, BBY, DIS, NFLX, TJX, ROST, EL, CLX, YUM, WSM |

- Skip inaccessible or mismatched reports. After archive failures, the sourcing rule was amended before table extraction to allow issuer and investor-relations copies of the same fiscal year. CSCO, HON, PFE, AVGO, TXN, AMAT, ABT, RTX, and CVX failed retrieval. No suitable pinned IBM or UNP document was obtained. The proposed MMM file was for a different issuer. Stop at the quota, reached with AMGN and SBUX
- Walk physical PDF pages in order, with at most one qualifying excerpt per page and 12 per issuer. Start on the descending two- or three-year heading ending in 2023 or 2022. Include three to eight aligned rows of financial values, intervening section labels, and wrapped lines. Stop at another header, a layout break, or an ambiguous row. Exclude personal data, narrative, charts, and tables without clear labels or usable figures in every year
- Reject overlapping tables when two or more distinct rows have the same first two years of unsigned digits and decimal points and that overlap covers at least 40% of the smaller set of distinct rows. This removed INTC page 61, ADBE 54, ORCL 98, and QCOM 75. Segment disclosures with similar layouts and different underlying figures remain separate
- Skip candidates with operating counts or volumes (CAT 11, COST 12–13, XOM 22–23, 58, 62, 64, 67, 102), unusual negative percentage notation outside the scorer's convention (INTC 22, 23, 29, 81), ambiguous label geometry (ORCL 85), a possible glyph extraction error (XOM 73), or two label columns (INTC 78, UPS 81, NKE 83, and some tables on SBUX 73–74). An eligible later table on the same page could be used. No image or reference was replaced based on performance

## Reference construction and checks

Each page number is one-based. The crop is `[x, y, width, height]` from the upper left in pixels at 110 dpi. The renderer uses the original color and resolution of the chosen PDF view without enhancement. Each manifest includes the SHA-256 of every PDF, PNG, compact UTF-8 grid, and both complete JSON outputs.

The script groups native PDF words by vertical center within 3.6 points of the top word center in each line, then orders them left to right. The zero-based `start` and `lineCount` select the exact heading and body. One heading row and one label column are scored. Words in a date are grouped by year. Figures are read from right to left with detached currency and percentage signs attached to the corresponding value. Dotted leaders are decoration. Each zero-based `joins` index marks a reviewed continuation of the preceding label, counting the header as line zero. All other section labels keep their blank cells. Printed dashes stay distinct from zero.

For every excerpt the flattened grid was compared with both the whole page and the clipped text using Poppler's layout mode, ignoring spacing and decorative leaders. One or more images per issuer were checked visually. A second reconstruction matched all original PNGs and references byte for byte. Both text modes use Poppler, so shared extraction errors are possible. This is a purposive sample of digitally typeset US financial tables with consistent year columns. The results cannot establish performance on arbitrary screenshots, camera images, paper scans, complex merged headings, or other languages and number formats.
