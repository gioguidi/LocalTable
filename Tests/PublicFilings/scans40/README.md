# Canadian paper pilot, collection 40

Eight [reference grids](scans-test.json) cover 161 printed numbers, including 11 negatives, from three Canadian annual reports archived by McGill. Use **three report clusters** for comparison. The six-year Dominion Glass summary contributes 43 numbers by itself. This small, deliberately selected sample cannot establish typical performance on Canadian reports.

## Sources and interpretation

The [sampling plan](selection.md) revisited larger PDFs excluded from collection 39. We skipped [Versatile](https://archive.org/download/McGillLibrary-634245-50864/634245.pdf) because its 1981 financial review includes Bralorne Resources from [collection 37](../scans37/scans-test.json). The next three qualified. They have new issuer names, documents, and images. We cannot rule out every indirect historical affiliation.

| Source PDF | PDF pages, starting at 1 | Periods from left to right |
|---|---|---|
| [Canadian Overseas Telecommunication](https://archive.org/download/McGillLibrary-636541-31273/636541.pdf) | 22, 25, 26 | March 31, 1975 and 1974 |
| [Royal Bank of Canada](https://archive.org/download/McGillLibrary-640037-46474/640037.pdf) | 43, 44, 45 | October 31, 1981 and 1980 |
| [Dominion Glass](https://archive.org/download/McGillLibrary-633543-34541/633543.pdf) | 1, 3 | 1972 through 1967 for highlights, then December 31, 1972 and 1971 for funds |

- All columns use dollars at the printed scale. The two per-share lines in the highlights use dollars per common share. The asterisk denotes an unaudited 1967 calendar year following a fiscal year change
- Canadian Overseas has a section column and a separate description column. Each section starts at its first amount and covers the following indented lines up to the next section. The remaining reports have one label column. Wrapped labels and dates occupy a single cell, and leaders are omitted
- Preserve the dollar amounts embedded in Royal Bank’s expense label as text. Count only the two year columns as numeric targets. Blank labels and printed dashes remain distinct. The arithmetic checks alone treat dashes as zero

Two independent readings agreed on the signed figures and their positions. Existing archive search text helped locate schedules. We used no new recognition or LocalTable predictions to choose or transcribe them. All 42 arithmetic comparisons matched the printed subtotals and differences. The [archive checks](../archival/check_scans.py) found no overlap against 5,330 earlier image digests and 4,819 structured references under the existing source and numeric similarity rules.

## Reproduce

Download the three original PDFs above to `dist/scans40-reports` using their six-digit filenames. The same files are available from McGill (e.g., [636541.pdf](https://digital.library.mcgill.ca/images/hrcorpreports/pdfs/6/636541.pdf)). With Python 3.13 and Poppler 26.12.0, run from the project root using a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans40/test_scans40.py --sources dist/scans40-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans40-test --sources dist/scans40-reports --work dist/scans40-test
  (cd dist/scans40-test && shasum -a 256 -c LOCK.sha256)
)
```

Omit `--sources` from the tests for manifest-only checks. Add `--prior dist/benchmarks` with the complete earlier archive. Each selected page has no searchable text. The first six use one 200 ppi scan each. Dominion Glass uses two stacked 300 ppi raster strips per newspaper page. The manifest records their combined height. Two unenhanced 160 dpi builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `78dd81b1034a935ce5e007d9238d89b63905bd99edd4b056458fe0952a85fc4a`.
