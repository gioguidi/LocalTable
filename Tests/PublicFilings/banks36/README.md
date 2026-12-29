# Federal Reserve Bank scans, collection 36

This [public test set](banks-test.json) has 14 original scans from seven annual reports on [FRASER](https://fraser.stlouisfed.org/). The 90 rows of figures contain **168 numeric targets**. Three are printed zeros. No amount has an explicit negative sign. Each district contributes one statement of condition and one earnings statement.

The reports are new to the benchmark. The districts also appear in [collection 34](../banks34/README.md). Evaluate paired results by district, keeping each report’s two pages together. The results describe legible historical bank statements with shared accounting conventions. They provide little evidence for unfamiliar institutions, photos, or negative amounts.

## Selection and validation

We fixed the [sampling rules](selection.md) and [candidate order](order.txt) before transcription. The Philadelphia and Cleveland paths on lines 1 and 3 returned HTTP 404. Page 8 of the [1959 Chicago report](https://fraser.stlouisfed.org/files/docs/historical/frbchi/frbchi_annual_1959.pdf#page=8) failed the existing 1% page-size tolerance. We used lines 2 and 5–10, then stopped at seven districts. The manifest uses zero-based indices.

- Each page has a single full-page scan at an effective resolution of 150 to 600 ppi. The two Kansas City pages use monochrome stencils, rendered at the original pixel dimensions. The others use embedded raster images
- Reviewers inspected every crop visually. A second reader independently checked the numbers on all 14 pages. The [source checks](verify_sources.py) verify PDF hashes, full-page raster dimensions, and the complete printed digit sequence, including dates and digits within labels, against the existing search layer. They do not check decimal separators or column placement
- We checked image hashes against 4,850 previous inputs and screened 4,339 previous references with the [overlap checks](../archival/check_scans.py). No prior crop hash or source URL matched. No equal-length sequence matched more than 80% of nonzero amounts in order, and no earlier reference shared two distinct rows with multiple nonzero magnitudes. Other similarities remain possible
- We selected and annotated the pages without running new OCR or consulting product results. Two rebuilds produced identical images and references. Use new reports for independent validation if these pages guide development

## Reading the grids

We retained titles, printed units, and section headings in order. Each spanning heading starts in the first column of its span. Wrapped descriptions occupy one cell. We normalized spacing, rejoined words split at line breaks, and omitted dot leaders.

- Atlanta shows a single year. Its columns separate components, subtotals, and totals. On page 3 the cost of currency and a subtotal appear on the same row. The three amount columns retain 11 blank positions
- Both New York tables report in thousands of dollars. The second title line on page 59 includes the unit. The reference keeps that text together and uses the printed amounts without scaling
- Richmond prints a dash for 1961 foreign currencies. San Francisco leaves the 1934 gold amount blank. Both are separate from the printed zeros in Minneapolis and New York
- Kansas City places the earlier year first. Its 1937 and 1938 figures use the original left-to-right order

## Rebuild

Run from the repository root on macOS with Python 3.13, Poppler 26.12.0, and sips 316. The first test runs offline. The optional `--download` flag fetches about 67 MB of PDFs from FRASER using curl. Omit the flag if those files are already available. Use a new output directory. These commands do not run OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks36/test_banks36.py
  python3.13 -IBS Tests/PublicFilings/banks36/verify_sources.py \
    --sources dist/banks36-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks36-test --sources dist/banks36-reports --work dist/banks36-test
  (cd dist/banks36-test && shasum -a 256 -c LOCK.sha256)
)
```

With the complete earlier input archive, add `--prior dist/benchmarks` to the test command. The expected SHA-256 digest of `LOCK.sha256` is `fb89cc9f04ff1d100d97bcffbe11072713f8cb1e7be6146fa5d21b8dd6fe0c69`.

| Original PDF | Local filename | Condition page | Earnings page |
|---|---|---:|---:|
| [Boston 1957](https://fraser.stlouisfed.org/files/docs/historical/frbbos/1957_frbboston_annualreport.pdf) | `bos1957.pdf` | 24 | 25 |
| [Richmond 1962](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1962_frb_richmond.pdf) | `ric1962.pdf` | 41 | 42 |
| [Atlanta 1943](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1943_frbatl_annualreport.pdf) | `atl1943.pdf` | 2 | 3 |
| [Minneapolis 1949](https://fraser.stlouisfed.org/files/docs/historical/frbminn/1949_frb_minneapolis.pdf) | `min1949.pdf` | 18 | 17 |
| [New York 1958](https://fraser.stlouisfed.org/files/docs/historical/frbny/1958_frb_newyork.pdf) | `ny1958.pdf` | 56 | 59 |
| [San Francisco 1934](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1934_frb_sanfrancisco.pdf) | `sf1934.pdf` | 23 | 20 |
| [Kansas City 1938](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1938_frb_kansascity.pdf) | `kc1938.pdf` | 3 | 5 |
