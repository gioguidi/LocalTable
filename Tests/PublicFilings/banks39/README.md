# Federal Reserve Bank scans, collection 39

The [reference grids](banks-test.json) cover **211 numbers in 99 rows** on 14 original paper scans. The reports are new to this benchmark. Earlier samples cover the same districts and similar accounting layouts. Keep each pair of pages together when comparing results by district. These scans offer limited evidence about unfamiliar issuers or camera photos. None of the amounts are negative.

## Original reports

The [FRASER archive](https://fraser.stlouisfed.org/) hosts the source PDFs. The page numbers below count the first PDF page as page 1. The first excerpt shows assets or resources. The second shows earnings and expenses.

| Report | Local file | Assets | Earnings |
|---|---|---:|---:|
| [Kansas City 1933](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1933_frb_kansascity.pdf) | `kc1933.pdf` | 12 | 14 |
| [Atlanta 1947](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1947_frbatl_annualreport.pdf) | `atl1947.pdf` | 45 | 44 |
| [Richmond 1950](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1950_frb_richmond.pdf) | `ric1950.pdf` | 2 | 3 |
| [New York 1946](https://fraser.stlouisfed.org/files/docs/historical/frbny/1946_frb_newyork.pdf) | `ny1946.pdf` | 56 | 59 |
| [Boston 1960](https://fraser.stlouisfed.org/files/docs/historical/frbbos/1960_frbboston_annualreport.pdf) | `bos1960.pdf` | 71 | 72 |
| [San Francisco 1940](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1940_frb_sanfrancisco.pdf) | `sf1940.pdf` | 2 | 3 |
| [Philadelphia 1952](https://fraser.stlouisfed.org/files/docs/historical/frbphi/1952_frb_philadelphia.pdf) | `phi1952.pdf` | 38 | 39 |

## Selection and validation

We fixed the [sampling rules](selection.md) and [candidate list](order.txt) before transcription. The St. Louis, Dallas, and Minneapolis links returned HTTP 404. Chicago exceeded the [32 MiB limit](../banks34/verify_sources.py). We selected lines 3, 5, 6, 7, 8, 10, and 11. Manifest indices start at zero.

Two readers independently read the figures from all 14 scans. The original pages range from 300 to 600 ppi. Even where ink is faint on the Richmond earnings page, the two readings agree and both columns reconcile to the printed totals. The [checks](test_banks39.py) verify subtotals on every page. With the PDFs available, the tests also check that the digits of each amount occur in the page’s existing search text. That check cannot verify position or punctuation.

We froze all references and crop hashes before evaluation, without running fresh OCR or viewing product output.

The [overlap checks](../archival/check_scans.py) found no matching crop hashes among 5,210 earlier images and no reused source URLs among 4,699 earlier references. No equal-length sequence matched over 80% of nonzero values in order. No earlier grid shared two distinct rows with multiple nonzero magnitudes. Other similarities may remain.

## Reading the grids

Wrapped labels occupy one cell. Spanning headings appear once. We retained section rows, normalized spacing, and removed dot leaders.

- Kansas City and Atlanta present the earlier year first. The other five reports show the latest year first, with Philadelphia spanning three years
- New York and Philadelphia use thousands of dollars throughout. Values retain the printed scale
- Boston prints one zero. San Francisco shows two more as `—0—`. All three are numeric zeros
- Atlanta prints two dashes for 1946 industrial loan earnings and commitments. New York shows `$—` for a 1945 salary adjustment. The references preserve these marks and exclude them from the numeric count

## Rebuild on macOS

Run from the repository root with Python 3.13, Poppler 26.12.0, and sips 316. The first command runs offline. The optional download uses curl to fetch about 51 MB. Omit `--download` for previously saved files. Use a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks39/test_banks39.py
  python3.13 -IBS Tests/PublicFilings/banks39/test_banks39.py \
    --sources dist/banks39-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks39-test --sources dist/banks39-reports --work dist/banks39-test
  (cd dist/banks39-test && shasum -a 256 -c LOCK.sha256)
)
```

With the earlier inputs available, add `--prior dist/benchmarks` to the test command. The expected SHA-256 digest of `LOCK.sha256` is `17806be0c79cef7cf3809998a953cfb7833202e2798b960e4251c6da6af86c12`.
