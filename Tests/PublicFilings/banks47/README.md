# Federal Reserve Bank scans, collection 47

The [eight excerpts](banks-test.json) cover **130 amounts from four new reports**, including 11 printed zeros and one negative number. No district repeats a year from bank collections 34–46. All tables have two numeric columns and begin at the top of a schedule. Group results by report and treat negative amounts and unfamiliar layouts as open questions.

## Sources and interpretation

Each report contributes an assets table and an earnings table. Pages start at one in each PDF. Both schedules show the later year on the left. New York uses thousands of dollars. All others use dollars.

| FRASER report | Assets page | Earnings page | Years | Amounts |
|---|---:|---:|---|---:|
| [New York](https://fraser.stlouisfed.org/files/docs/historical/frbny/1966_frb_newyork.pdf) | 54 | 56 | 1966, 1965 | 38 |
| [Atlanta](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1968_frbatl_annualreport.pdf) | 2 | 3 | 1968, 1967 | 34 |
| [San Francisco](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1957_frb_sanfrancisco.pdf) | 2 | 3 | 1957, 1956 | 34 |
| [Dallas](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1955_frb_dallas.pdf) | 18 | 19 | 1955, 1954 | 24 |

We took the first four qualifying reports in [candidate order](order.txt) under the [selection rules](selection.md). The Richmond 1952 transfer ended with a partial PDF. Kansas City 1955 uses multiple image layers on the earnings page.

We checked the [heading and row positions](../banks40/README.md) visually. The New York earnings title carries the period and units. Dallas prints titles in side panels outside both crops. The references join wrapped labels, remove dot leaders, keep explicit signs, and count the six Atlanta and San Francisco entries printed as `—0—` as zeros.

Two independent readings agreed on all 130 amounts. The [checks](test_banks47.py) verify 36 arithmetic relationships. Two values absent as digit sequences in the archive text, New York’s 16,507 and Atlanta’s $552,397,188, reconcile with their printed subtotals. No new OCR or product output informed selection or transcription.

## Rebuild on macOS

Use Python 3.13, Poppler 26.12.0, and sips 316 from the repository root. The first test runs offline. The optional download fetches about 8 MB. Choose a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks47/test_banks47.py
  python3.13 -IBS Tests/PublicFilings/banks47/test_banks47.py \
    --sources dist/banks47-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks47-test --sources dist/banks47-reports --work dist/banks47-test
  (cd dist/banks47-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier data, add `--prior dist/benchmarks` to check against 6,051 images and 5,540 references. Two builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `90a7fef6265db7928bcfdca461969d8437b71055d7bd36a84f375d79f7d84592`.
