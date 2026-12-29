# Federal Reserve Bank scans, collection 38

The [reference grids](banks-test.json) cover **234 numbers in 103 rows** on 14 original paper scans. The reports are new to this benchmark. Earlier samples cover the same districts and similar accounting layouts. Keep each pair of pages together when comparing results by district. These scans offer limited evidence about unfamiliar issuers or camera photos. None of the amounts are negative.

## Original reports

The [FRASER archive](https://fraser.stlouisfed.org/) hosts the source PDFs. The page numbers below count the first PDF page as page 1. The first excerpt shows assets or resources. The second shows earnings and expenses.

| Report | Local file | Assets | Earnings |
|---|---|---:|---:|
| [Philadelphia 1948](https://fraser.stlouisfed.org/files/docs/historical/frbphi/1948_frb_philadelphia.pdf) | `phi1948.pdf` | 36 | 37 |
| [Atlanta 1960](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1960_frbatl_annualreport.pdf) | `atl1960.pdf` | 2 | 3 |
| [Minneapolis 1933](https://fraser.stlouisfed.org/files/docs/historical/frbminn/1933_frb_minneapolis.pdf) | `min1933.pdf` | 18 | 19 |
| [New York 1953](https://fraser.stlouisfed.org/files/docs/historical/frbny/1953_frb_newyork.pdf) | `ny1953.pdf` | 54 | 57 |
| [Boston 1963](https://fraser.stlouisfed.org/files/docs/historical/frbbos/1963_frbboston_annualreport.pdf) | `bos1963.pdf` | 5 | 6 |
| [Richmond 1958](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1958_frb_richmond.pdf) | `ric1958.pdf` | 30 | 31 |
| [San Francisco 1947](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1947_frb_sanfrancisco.pdf) | `sf1947.pdf` | 2 | 3 |

## Selection and validation

We fixed the [sampling rules](selection.md) and [candidate list](order.txt) before transcription. Cleveland and Kansas City failed the [full-page scan checks](../banks34/verify_sources.py). Dallas and Chicago failed the same checks because the raster and PDF dimensions differed by more than 1%. We selected lines 1, 3, 4, 7, 8, 10, and 11. Manifest indices start at zero.

Two readers independently checked the figures on all 14 crops. They used the original pixels at 150, 300, or 400 ppi. The archival search text helped locate tables but garbled two figures. Atlanta’s 1959 other cash is 28,684,833 and New York’s 1952 earnings are 104,207. Both reconcile to the printed totals. During visual review we extended the lower edge of the slanted Philadelphia asset crop by three pixels to preserve the final digit. We froze all references and crop hashes before evaluation, without running fresh OCR or viewing product output.

The [overlap checks](../archival/check_scans.py) found no matching crop hashes among 5,090 earlier images and no reused source URLs among 4,579 earlier references. No equal-length sequence matched over 80% of nonzero values in order. No earlier grid shared two distinct rows with multiple nonzero magnitudes. Other similarities may remain.

## Reading the grids

Wrapped labels occupy one cell. Spanning headings appear once. We retained section rows, normalized spacing, and removed dot leaders.

- Philadelphia presents 1946 through 1948 from left to right. Minneapolis lists 1933 through 1931 in reverse chronological order
- Philadelphia and New York use thousands of dollars throughout. Minneapolis uses thousands for resources and dollars for earnings. Values retain the printed scale
- Boston places the asset section title in a separate left margin. The reference puts it before the figures as a single spanning heading
- Minneapolis prints two zeros. San Francisco shows four more as `—0—`. All six are numeric zeros

## Rebuild on macOS

Run from the repository root with Python 3.13, Poppler 26.12.0, and sips 316. The first command runs offline. The optional download uses curl to fetch about 56 MB. Omit `--download` for previously saved files. Use a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks38/test_banks38.py
  python3.13 -IBS Tests/PublicFilings/banks38/test_banks38.py \
    --sources dist/banks38-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks38-test --sources dist/banks38-reports --work dist/banks38-test
  (cd dist/banks38-test && shasum -a 256 -c LOCK.sha256)
)
```

With the earlier inputs available, add `--prior dist/benchmarks` to the test command. The expected SHA-256 digest of `LOCK.sha256` is `c2f4edc1a02315072322226f78550580cc46063f56e508ff4af72e8cd8e945b5`.
