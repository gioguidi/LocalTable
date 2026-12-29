# Historical Canadian paper scans, collection 38

The [reference grids](scans-test.json) cover **532 amounts in 263 rows** from 32 original paper scans. The 16 companies are new to this benchmark. The reports date from 1973 to 1994 and come from [McGill University’s Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports).

Each company contributes an income or operations statement and one other schedule. Compare by company as well as by figure because layouts can repeat within a report. The sample favors legible opening sections. Thirty of the 32 crops have two amount columns. Only three crops contain negative amounts. Five companies report for 1985.

## Selection

We fixed the [sampling plan](selection.md) and [candidate list](order.txt) before transcription. The first 53 entries continue [collection 37](../scans37/order.txt#L38). Screening reached the sixteenth eligible company at line 154. The table uses one-based line numbers. Manifest indices start at zero.

| Lines in order.txt | Reason for exclusion |
| --- | --- |
| 4, 5, 6, 18, 31, 35, 36, 40, 41, 50, 57, 66, 79, 82, 85, 90, 96, 100, 101, 111, 115, 117, 118, 123, 126, 128, 132, 137, 138, 141, 142, 146, 153 | Original PDF exceeded 22 MB |
| 2, 8, 20, 28, 30, 34, 73, 131 | Agency, association, foundation, or fund series outside the company sample |
| 25, 42, 54, 94, 152 | Could not find two English-language schedules in the French report |
| 65, 74, 113, 125, 133 | Could not find two suitable comparative schedules on different pages |
| 143 | Two financial rows matched an earlier company’s report |
| 1, 3, 7, 10, 11, 12, 13, 15, 16, 19, 23, 26, 29, 32, 33, 37, 39, 43, 45, 46, 47, 48, 49, 51, 52, 53, 56, 58, 59, 60, 61, 62, 63, 64, 67, 68, 69, 71, 72, 75, 76, 77, 78, 80, 81, 83, 84, 86, 87, 88, 89, 91, 92, 93, 95, 97, 98, 102, 103, 104, 105, 106, 107, 108, 109, 110, 112, 114, 116, 119, 120, 121, 122, 124, 127, 129, 130, 134, 135, 136, 140, 144, 147, 148, 149, 151 | Prior issuer, predecessor, successor, or potential affiliate |

We checked archive descriptions, printed names, and apparent historical affiliations. For example, [Frobisher](https://archive.org/download/McGillLibrary-633886-37972/633886.pdf#page=31) named Giant Yellowknife among its associates. [Premier Cablevision](https://archive.org/details/McGillLibrary-639622-45236) joined Canadian Cablesystems. [Unilever](https://www.unilever.com/files/origin/1b4b1cb6390ff1ad229a16c061b2e4308e0cdcee.pdf/1984%20Annual%20Reports%20and%20Accounts.pdf#page=5) acquired Brooke Bond. [Canadian Natural](https://www.sec.gov/Archives/edgar/data/1017413/000095014204001395/ex1-form40f_2003.txt) acquired both Ranger Oil and Rio Alto. [IFL](https://archive.org/download/McGillLibrary-639862-39452/639862.pdf#page=1) included its predecessor Investment Foundation’s comparative schedules. [Oshawa](https://www.empireco.ca/about/empire-history) became part of Sobeys. The screen cannot rule out every historical link.

The [overlap checks](../archival/check_scans.py) caught an additional case during preparation. [Seaway Multi-Corp](https://archive.org/download/McGillLibrary-634228-47545/634228.pdf#page=5) and [Levy Industries](https://archive.org/download/McGillLibrary-632873-41623/632873.pdf#page=5) had identical sales and cost of products sold in both years. We discarded both Seaway excerpts before locking and continued down the list to VS Services. The final set passed checks against 5,090 earlier images and 4,579 structured references. No image hash or source URL matched, no equal-length sequence matched over 80% of nonzero values in order, and no grid shared two distinct rows with multiple nonzero magnitudes.

## Reading the grids

- The crops keep the printed scales. Chrysler reports in millions and shows three years of earnings. Four Seasons includes an unaudited pro forma column for 1985 beside the actual figures for 1985 and 1984
- The statement dates take precedence over catalogue labels. Van Houtte prints March 28, 1992. Wajax reports 1990 although its archive title says 1986. Consolidated Diversified Standard **Securities** is the issuer printed in the report, despite the catalogue creator ending in “Industries”
- Wrapped labels occupy one cell. Spanning captions start in the first column of their span. We omit decorative leaders. Redpath and VS Services have a separate note column. Jannock and VS Services separate section and detail labels
- Six dashes remain text placeholders. Blank cells and dashes count as zero only in arithmetic checks. Intermetco explicitly prints zero cash in 1991
- Intermetco prints losses with square brackets. The [fixed scorer](../independent.py) recognizes accounting parentheses, so the four numeric targets preserve the signs as `(554)`, `(3,936)`, `(1,573)`, and `$(2,363)`. Brackets in captions and notes remain literal

## Verification

Two agents independently transcribed and compared all 532 amounts and their placement against the printed scans. No new OCR or LocalTable predictions informed preparation. The [tests](test_scans38.py) cover all 32 tables with 150 arithmetic checks. We preserved two discrepancies confirmed visually in the sources.

| Source | Printed | Recalculated |
| --- | ---: | ---: |
| [Van Houtte, 1992 expense subtotal](https://archive.org/download/McGillLibrary-639250-50783/639250.pdf#page=14) | 24,606 | 23,088 + 96 + 1,442 = 24,626 |
| [Consolidated Diversified Standard Securities, 1978 ending balance](https://archive.org/download/McGillLibrary-630349-32971/630349.pdf#page=5) | 593,178 | 870,706 − 287,528 = 583,178 |

Each source PDF matched the archive file metadata. Each selected page contains one 200 ppi scan and no extractable text. Poppler rendered unenhanced crops at 160 dpi, respecting Chrysler’s built-in PDF rotation. Two builds produced identical files.

## Reproduce

From the repository root, use Python 3.13 and Poppler 26.12.0. Download the [16 PDFs](#source-pdfs) under their six-digit filenames into `dist/scans38-reports/` (199 MB). The same PDF files are available directly from McGill, e.g., [638012.pdf](https://digital.library.mcgill.ca/images/hrcorpreports/pdfs/6/638012.pdf).

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans38/test_scans38.py --sources dist/scans38-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans38-test --sources dist/scans38-reports --work dist/scans38-test
  (cd dist/scans38-test && shasum -a 256 -c LOCK.sha256)
)
```

Omit `--sources` from the test command to run without PDFs. Add `--prior dist/benchmarks` with the earlier input archive. The expected SHA-256 digest of `LOCK.sha256` is `20ad190b1f0a82934d1480302518c45ce38ccfe2b9f9e9cba1e3a25ecf63b477`.

## Source PDFs

Page numbers start at the first page of each PDF and follow manifest order.

| Report | Archive year | Pages |
| --- | ---: | --- |
| [Consolidated Rambler Mines Limited](https://archive.org/download/McGillLibrary-638012-33034/638012.pdf) | 1973 | 10, 8 |
| [A. L. Van Houtte Ltée](https://archive.org/download/McGillLibrary-639250-50783/639250.pdf) | 1992 | 14, 15 |
| [Redpath Industries Limited](https://archive.org/download/McGillLibrary-630401-45611/630401.pdf) | 1976 | 14, 12 |
| [Westcoast Transmission Company Limited](https://archive.org/download/McGillLibrary-631381-51449/631381.pdf) | 1975 | 10, 12 |
| [Chrysler Canada Ltd.](https://archive.org/download/McGillLibrary-630624-32569/630624.pdf) | 1990 | 7, 8 |
| [Tembec Inc.](https://archive.org/download/McGillLibrary-639271-49529/639271.pdf) | 1994 | 30, 29 |
| [Commerce Capital Corporation Limited](https://archive.org/download/McGillLibrary-637230-32728/637230.pdf) | 1974 | 13, 14 |
| [Intermetco Limited](https://archive.org/download/McGillLibrary-635725-40105/635725.pdf) | 1991 | 14, 15 |
| [Wajax Limited](https://archive.org/download/McGillLibrary-633212-51170/633212.pdf) | 1990 | 25, 26 |
| [Ontario Hydro](https://archive.org/download/McGillLibrary-634758-44630/634758.pdf) | 1978 | 15, 16 |
| [Consolidated Diversified Standard Securities Limited](https://archive.org/download/McGillLibrary-630349-32971/630349.pdf) | 1978 | 6, 5 |
| [Four Seasons Hotels Inc.](https://archive.org/download/McGillLibrary-633754-37768/633754.pdf) | 1985 | 21, 22 |
| [Bank of British Columbia](https://archive.org/download/McGillLibrary-638705-26276/638705.pdf) | 1985 | 10, 8 |
| [GBC Capital Ltd.](https://archive.org/download/McGillLibrary-633450-38068/633450.pdf) | 1985 | 13, 12 |
| [Jannock Limited](https://archive.org/download/McGillLibrary-638221-40843/638221.pdf) | 1985 | 23, 24 |
| [VS Services Ltd.](https://archive.org/download/McGillLibrary-640250-50969/640250.pdf) | 1985 | 16, 17 |
