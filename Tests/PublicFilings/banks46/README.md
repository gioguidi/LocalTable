# Federal Reserve Bank scans, collection 46

The [eight excerpts](banks-test.json) contain **120 amounts from four new reports**. No district repeats a year from bank collections 34–45. These scans test row alignment across varied headings, section labels, and scan quality. All use two dollar columns and none includes negative amounts. Group results by report because the two pages share a layout and source.

## Sources and interpretation

The first four [candidates](order.txt) met the [selection rules](selection.md). Pages count from the start of each PDF. Both schedules show the later year on the left.

| FRASER report | Assets page | Earnings page | Years | Amounts |
|---|---:|---:|---|---:|
| [Richmond](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1938_frb_richmond.pdf) | 4 | 5 | 1938, 1937 | 28 |
| [Kansas City](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1951_frb_kansascity.pdf) | 39 | 40 | 1951, 1950 | 28 |
| [Dallas](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1953_frb_dallas.pdf) | 13 | 14 | 1953, 1952 | 30 |
| [San Francisco](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1955_frb_sanfrancisco.pdf) | 2 | 3 | 1955, 1954 | 34 |

We checked the [heading and row positions](../banks40/README.md) visually. The grid retains Kansas City’s three lines above the year row and its unlabeled earnings total. Dallas’s reimbursement label spans two printed lines and occupies one cell. The five San Francisco zeros printed as `—0—` count as numeric zeros. We removed dot leaders.

Two independent readings agreed on all 120 amounts. The [tests](test_banks46.py) verify 26 arithmetic relationships. Four Richmond earnings amounts have broken print and do not match digit sequences in the archive text. We inspected the original pixels and checked both printed totals. No new OCR or product output informed selection or transcription.

## Rebuild on macOS

Use Python 3.13, Poppler 26.12.0, and sips 316 from the repository root. The first test runs offline. The optional download fetches about 7 MB. Choose a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks46/test_banks46.py
  python3.13 -IBS Tests/PublicFilings/banks46/test_banks46.py \
    --sources dist/banks46-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks46-test --sources dist/banks46-reports --work dist/banks46-test
  (cd dist/banks46-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier data, add `--prior dist/benchmarks` to check against 6,003 images and 5,492 references. Two builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `b1cd4627bcb7202c81228bea2052b0ebdc3c0f385a5b98bf71cc492635ae5784`.
