# Canadian paper scans, collection 44

The [30 reference grids](scans-test.json) cover **590 printed amounts in 235 numeric rows**, including 55 negatives. Twelve additional positions contain dashes. Group results by the eight original documents. The grids share 27 PDF pages, and figures can recur across statements.

| McGill paper report | PDF pages | Comparison |
|---|---|---|
| [Quebecor](https://archive.org/download/McGillLibrary-634739-45479/634739.pdf) | 24, 25, 27, 28 | December 1995–1993, two years for assets |
| [Western Realty Projects and Great Northern Capital](https://archive.org/download/McGillLibrary-629953-51536/629953.pdf) | 37, 41, 44, 47 | December 1973 and 1972, capitalized amounts back to 1969 |
| [Noverco](https://archive.org/download/McGillLibrary-639513-44342/639513.pdf) | 19–21, 23 | September 1988 and 1987, plus 1986 for revenues and funds |
| [Dominion Textile](https://archive.org/download/McGillLibrary-637763-35003/637763.pdf) | 28–30, 32, 34 | June 1990–1988, space-separated thousands |
| [Hydro-Québec](https://archive.org/download/McGillLibrary-639953-39377/639953.pdf) | 27–31 | December 1978 and 1977, with three 1978 reserve categories and both totals |
| [McGill University](https://archive.org/download/McGillLibrary-640376-42334/640376.pdf) | 30, three separate schedules | 1989–90 and 1988–89, millions and percentages |
| [Château Stores](https://archive.org/download/McGillLibrary-637303-32548/637303.pdf) | 24, 25 twice, 26 | January 1994 and 1993. The report prints January 29, 1994, despite the catalogue date of January 31 |
| [Ontario Energy Board](https://archive.org/download/McGillLibrary-634769-44615/634769.pdf) | 26 | Fiscal 1993 requests and allowances in the 1992 report, millions followed by percentages |

## Selection and limits

The [plan](selection.md) revisits larger files among earlier [candidates](order.txt). The list uses the following one-based lines in order.

| Earlier list | Lines |
|---|---|
| [36](../scans36/order.txt) | 11, 16, 17, 47 |
| [35](../scans35/order.txt) | 39, 43 |
| [34](../scans34/order.txt) | 53 |
| [38](../scans38/order.txt) | 50, 57, 82, 153 |
| [39](../scans39/order.txt) followed by its [reserve](../scans39/reserve.txt) | 192, 212, 242, 244 in the concatenated list |
| [33](../scans33/order.txt) | 43 |
| [31](../scans31/order.txt) | 7, 26, 30, 46, 55, 82, 86 |
| [29](../scans29/order.txt) | 14, 42 |

We used candidates 1, 2, 3, 5, 10, 17, 18, and 24. Candidates 4, 6, 8, 9, 11, 12, 19, and 22 exceeded 35 MB. Candidate 21 was American. We skipped 7, 13–16, 20, and 23 for possible links to earlier issuers, including NOVA, Saskatchewan Crown corporations, Nordair, Jannock, Costain, and Coseka. We stopped before candidate 25.

Historical ties remain. Quebecor consolidated Donohue, Noverco held an interest in Sceptre Resources, and Hydro-Québec took over Gatineau Power. Their earlier benchmark periods precede the comparisons here. The two sets of accounts in the Western Realty volume count as one source. These checks cannot rule out every connection. Selection favors readable English financial schedules and arithmetic subtotals. The sample comes from one archive and does not measure phone photos or general spreadsheet use.

## Reading and verification

One reader transcribed the unenhanced 160 dpi crops and re-entered the numeric columns from separate 200 dpi renders in reverse schedule order. All 602 entries agreed. A second reader independently checked 76 amounts across four evenly spaced grids. Existing archive search text helped locate schedules. No new OCR or LocalTable output informed the references.

Grids keep printed scales, including percentages with a shared unit heading. Only visible headings appear. Wrapped labels occupy one cell, and spanning headings begin in the first column of their span. Hydro-Québec uses separate section and detail columns in four statements. The [tests](test_scans44.py) check 138 arithmetic relationships across 29 grids. Only these checks treat dashes as zero. The regulator's comparison has no additive subtotal.

The [overlap checks](../archival/check_scans.py) found no match against 5,607 prior images and 5,096 structured references. No selected PDF page has searchable text. Four Quebecor pages use rotated 300 ppi scans in two strips. Their scan dimensions describe the full rotated media box. Other pages each contain a single 200 ppi scan.

## Reproduce

Save the eight linked PDFs under their six-digit filenames in `dist/scans44-reports`. From the repository root, use Python 3.13, Poppler 26.12.0, and a fresh output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans44/test_scans44.py --sources dist/scans44-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans44-test --sources dist/scans44-reports --work dist/scans44-test
  (cd dist/scans44-test && shasum -a 256 -c LOCK.sha256)
)
```

Omit `--sources` for manifest-only tests. Add `--prior dist/benchmarks` with the full earlier archive. Two builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `5791669426caa740611b9acb9f4cc5afe354d7a6b466bf3e84d5b05da826d86f`.
