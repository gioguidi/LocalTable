# Canadian paper scans, collection 41

The [eight grids](scans-test.json) cover 109 numbers and nine printed dashes. Group results by **three source reports**. Two 1981 petroleum companies contribute six tables. Only two numbers are negative. The small sample favors readable financial schedules with totals.

| Original McGill scan | PDF pages | Printed periods and units |
|---|---|---|
| [Canada Southern Petroleum](https://archive.org/download/McGillLibrary-630110-29474/630110.pdf) | 16, 17, 18 | June 30, 1981 and 1980. Income and funds also include 1979. Canadian dollars |
| [Canadian Occidental Petroleum](https://archive.org/download/McGillLibrary-636803-31165/636803.pdf) | 26, 27, 28 | December 31, 1981 and 1980. Income also includes 1979. Dollars in thousands |
| [The André Perry Group](https://archive.org/download/McGillLibrary-635331-38518/635331.pdf) | 10, 12 | April 30, 1987 and 1986. Dollars |

Each series runs newest to oldest. The André Perry reports separate major items and details into two label columns. Elsewhere, one label column includes wrapped descriptions. Spanning headings start in their first column. The scale below the Canadian Occidental years spans all numeric columns. Keep numbers at the printed scale. Only the arithmetic checks count dashes as zero.

## Selection and validation

The [original list](selection.md) and [reserve](reserve.md) revisited companies left out of collection 39 because their PDFs exceeded 22 MB. We excluded six possible links to earlier issuers and used the third-page rule on the first two qualifying companies.

- [Fraser](https://archive.org/download/McGillLibrary-635647-37906/635647.pdf) reported Noranda ownership through Northwood Mills. [Indal](https://archive.org/download/McGillLibrary-634849-39800/634849.pdf) and [Rio Algom](https://archive.org/download/McGillLibrary-639200-45845/639200.pdf) had Rio Tinto-Zinc ties
- [Bank of Montreal](https://archive.org/download/McGillLibrary-638923-26429/638923.pdf) reported a BM-RT transaction. [Scotiabank acquired National Trust](https://www.scotiabank.com/images/en/filesaboutscotia/1602.pdf#page=34)
- [Dome Mines merged with Placer Development](https://www.sec.gov/Archives/edgar/data/819996/000094523403000078/o09063e40vf.htm). [Hiram Walker](https://archive.org/download/McGillLibrary-635859-39041/635859.pdf) listed a majority interest in Corby Distilleries

We used existing archive search text to locate schedules. Two independent visual readings agreed on every signed amount and dash before scoring. No new OCR or reader predictions informed the references. All 30 arithmetic checks passed. The [archive checks](../archival/check_scans.py) found no overlap against 5,369 earlier images and 4,858 reference grids. These checks cannot identify every historical affiliation.

## Reproduce

Download the original PDFs above into `dist/scans41-reports` using the six-digit filenames. [McGill also hosts the original files](https://digital.library.mcgill.ca/images/hrcorpreports/pdfs/6/630110.pdf). Use Python 3.13 and Poppler 26.12.0 from the project root and a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans41/test_scans41.py --sources dist/scans41-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans41-test --sources dist/scans41-reports --work dist/scans41-test
  (cd dist/scans41-test && shasum -a 256 -c LOCK.sha256)
)
```

Omit `--sources` from the tests for manifest-only checks. Add `--prior dist/benchmarks` with the full earlier archive. Each page contains one 200 ppi scan without searchable text. Two unenhanced 160 dpi builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `0d8ad92be1f8031bf72eb74308545cf8c89a251443b57d033aea91b5d2e1f378`.
