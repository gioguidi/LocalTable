# Federal Reserve Bank scans, collection 41

The [eight paper excerpts](banks-test.json) cover **88 amounts from four new reports**. Earlier tests used the same Federal Reserve districts. Keep both pages of each report together when comparing results. This sample includes neither negative amounts nor percentages.

| Source PDF on FRASER | Assets page | Earnings page | Periods from left to right |
|---|---:|---:|---|
| [Richmond 1941](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1941_frb_richmond.pdf) | 2 | 3 | 1941, 1940 |
| [New York 1933](https://fraser.stlouisfed.org/files/docs/historical/frbny/1933_frb_newyork.pdf) | 36 | 38 | 1933, 1932 |
| [Boston 1944](https://fraser.stlouisfed.org/files/docs/historical/frbbos/1944_frbboston_annualreport.pdf) | 4 | 5 | Both columns cover 1944 |
| [San Francisco 1930](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1930_frb_sanfrancisco.pdf) | 11 | 15 | 1930, 1929 |

PDF pages start at one. Both Boston pages use an outer amount column for some totals, with the remaining figures in the inner column. These scans print no currency symbol. The other three reports show dollar signs. No table specifies a scaling factor. The references preserve printed positions and decimals, combine wrapped labels, and remove dot leaders. Three Richmond entries contain only dot leaders and stay empty. The [heading annotations](../banks40/README.md) follow collection 40.

## Checks and rebuild

Under the [sampling rules](selection.md), the first five [candidates](order.txt) supplied four eligible reports. The Philadelphia link returned HTTP 404. Two independent visual readings agreed on all 88 amounts, including Richmond’s faint fee figures. Five numbers and a year on the San Francisco assets page differ from the archive search layer. We kept the printed values. All 18 arithmetic checks reconcile.

We locked the references and crops before recognition. No product predictions or new OCR informed selection. The [tests](test_banks41.py) found no matching crop hashes among 5,369 earlier images or repeated source URLs among 4,858 earlier references. The numeric overlap checks also passed. Two builds matched byte for byte.

From the project root on macOS, use Python 3.13, Poppler 26.12.0, and sips 316. The first command works offline. The optional download fetches about 26 MB. Omit `--download` for saved reports and use a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks41/test_banks41.py
  python3.13 -IBS Tests/PublicFilings/banks41/test_banks41.py \
    --sources dist/banks41-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks41-test --sources dist/banks41-reports --work dist/banks41-test
  (cd dist/banks41-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier inputs, add `--prior dist/benchmarks` to the test command. The SHA-256 digest of `LOCK.sha256` is `eff4f4eacb540a48609d2d95584062a96180e7d4a4f12593100bf996cd8446a9`.
