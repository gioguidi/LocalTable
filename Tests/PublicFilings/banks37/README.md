# Federal Reserve Bank scans, collection 37

The [reference grids](banks-test.json) cover **190 numbers in 99 rows** from 14 public paper scans. The seven reports are new to this benchmark. Earlier collections include the same districts and similar accounting layouts. Keep each pair of pages together when comparing results by district. These examples offer little evidence about unfamiliar issuers, camera photos, or negative amounts.

## Original reports

Page numbers refer to the PDF, counting the cover as page 1. The files come from the Federal Reserve Bank of St. Louis archive, FRASER.

| Report | Local file | First table | Second table |
|---|---|---|---|
| [St. Louis 1961](https://fraser.stlouisfed.org/files/docs/historical/frbsl_history/annualreports/1961_frbstl_annualreport_review.pdf) | `stl1961.pdf` | Assets, p. 5 | Operations, p. 3 |
| [Atlanta 1935](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1935_frbatl_annualreport.pdf) | `atl1935.pdf` | Distribution of net income, p. 4 | Business volume, p. 5 |
| [New York 1942](https://fraser.stlouisfed.org/files/docs/historical/frbny/1942_frb_newyork.pdf) | `ny1942.pdf` | Assets, p. 43 | Profit and loss, p. 45 |
| [San Francisco 1951](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1951_frb_sanfrancisco.pdf) | `sf1951.pdf` | Assets, p. 2 | Earnings, p. 3 |
| [Richmond 1946](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1946_frb_richmond.pdf) | `ric1946.pdf` | Assets, p. 2 | Profit and loss, p. 3 |
| [Boston 1948](https://fraser.stlouisfed.org/files/docs/historical/frbbos/1949_frbboston_annualreport.pdf) | `bos1949.pdf` | Assets, p. 2 | Earnings, p. 3 |
| [Chicago 1949](https://fraser.stlouisfed.org/files/docs/historical/frbchi/frbchi_annual_1949.pdf) | `chi1949.pdf` | Assets, p. 38 | Earnings, p. 39 |

## Selection and validation

We followed the [selection rules](selection.md) and [candidate list](order.txt) before any product evaluation. The Minneapolis URL on line 4 returned HTTP 404. The Dallas and Kansas City candidates on lines 1 and 7 failed the [page-size check](../banks34/verify_sources.py), which allows 1% deviation between raster and PDF dimensions. Atlanta page 3 failed the same check. We used lines 2, 3, 5, 6, and 8–10. Manifest indices start at zero.

Each crop retains the original pixels from a full-page scan at 150, 300, or 600 ppi. Two readers independently checked the figures on every page. We used the archive search layer for navigation and secondary checks. For example, [St. Louis page 5](https://fraser.stlouisfed.org/files/docs/historical/frbsl_history/annualreports/1961_frbstl_annualreport_review.pdf#page=5) prints 306,100 for 1961 uncollected items. The search layer misreads the leading digit. The printed figure reconciles to 2,209,400 in total assets.

The [overlap checks](../archival/check_scans.py) found no matching crop hashes among 4,970 earlier images and no reused source URLs among 4,459 earlier references. No equal-length sequence matched over 80% of nonzero values in order. No earlier grid shared two distinct rows with multiple nonzero magnitudes. Other similarities may remain. We froze the grids and image hashes without consulting product output or running fresh OCR. Two rebuilds produced identical files.

## Reading the grids

Wrapped labels occupy one cell. Spanning headings appear once. We retained section rows, normalized spacing, and removed dot leaders.

- St. Louis reports assets in thousands of dollars and operations in thousands of pieces. Both New York tables use thousands of dollars. Figures keep the printed scale
- Atlanta pairs transaction counts with dollar amounts in its volume table. The distribution table has a single numeric column and ends with an unlabeled total
- Boston's archive filename contains 1949. Both tables show 1948 and 1947 in that order
- San Francisco uses `—0—` for seven explicit zeros. Boston prints three more zeros. Richmond leaves the 1946 industrial loan amount blank. None of the 190 numeric targets are negative

## Rebuild on macOS

Run from the repository root with Python 3.13, Poppler 26.12.0, and sips 316. The first command runs offline. The optional download uses curl to fetch about 24 MB. Omit `--download` for previously saved files. Use a fresh output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks37/test_banks37.py
  python3.13 -IBS Tests/PublicFilings/banks37/test_banks37.py \
    --sources dist/banks37-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks37-test --sources dist/banks37-reports --work dist/banks37-test
  (cd dist/banks37-test && shasum -a 256 -c LOCK.sha256)
)
```

With the earlier inputs available, add `--prior dist/benchmarks` to the test command. The expected SHA-256 digest of `LOCK.sha256` is `bafb9ab57972e821eb05babac045de816ae3b614e9fdd057227176295cf5bc30`.
