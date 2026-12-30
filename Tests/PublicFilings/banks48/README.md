# Federal Reserve Bank scans, collection 48

[Eight excerpts](banks-test.json) cover **143 amounts from four new reports**. No district repeats a year from bank collections 34–47. All excerpts start at the top of familiar schedules, have two amount columns, and lack negative values. Group results by report. This sample offers little evidence about unfamiliar layouts or negative amounts.

## Sources and interpretation

Pages start at one in each PDF. The later year appears on the left. New York uses thousands of dollars. All others use dollars.

| FRASER report | Assets page | Earnings page | Years | Amounts |
|---|---:|---:|---|---:|
| [Richmond](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1956_frb_richmond.pdf) | 26 | 27 | 1956, 1955 | 42 |
| [San Francisco](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1959_frb_sanfrancisco.pdf) | 2 | 3 | 1959, 1958 | 30 |
| [Atlanta](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1970_frbatl_annualreport.pdf) | 2 | 3 | 1970, 1969 | 34 |
| [New York](https://fraser.stlouisfed.org/files/docs/historical/frbny/1968_frb_newyork.pdf) | 54 | 53 | 1968, 1967 | 37 |

We took the first four qualifying reports in [candidate order](order.txt) under the [selection rules](selection.md). The Minneapolis 1960 URL returned HTTP 404. We joined wrapped labels, removed leaders, and counted five printed zeros, including four shown as `—0—`. New York’s 1968 redemption entry is a dash. Only the arithmetic check treats it as zero.

Two visual readings confirmed all amounts. The [tests](test_banks48.py) verify 42 arithmetic relationships. Four digit sequences missing from the archive text reconcile with printed subtotals (Richmond’s 25.89, Atlanta’s 493,554,055 and 3,226,981,000, and New York’s 512,396). We used no new OCR or product output.

## Rebuild on macOS

Use Python 3.13, Poppler 26.12.0, and sips 316 from the repository root. The first test runs offline. The optional download fetches about 19.5 MB. Choose a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks48/test_banks48.py
  python3.13 -IBS Tests/PublicFilings/banks48/test_banks48.py \
    --sources dist/banks48-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks48-test --sources dist/banks48-reports --work dist/banks48-test
  (cd dist/banks48-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier data, add `--prior dist/benchmarks` to check against 6,099 images and 5,588 references. Two builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `ed5a75848109032492ae675bfaba3cf668c15fba2c2182b2dd3d5c715176211b`.
