# Federal Reserve Bank scans, collection 45

The [locked sample](banks-test.json) contains **226 amounts in 16 original paper excerpts** from eight reports across six districts. Each report contributes two pages. No district repeats a year from bank collections 34–44. Layouts recur, especially in New York and Atlanta, which together account for 126 amounts. Group results by report and district. These two-column statements contain no negative amounts.

## Sources and checks

The [selection plan](selection.md) took the first eight qualifying [candidates](order.txt). Minneapolis 1945 returned HTTP 404. Page numbers start at one. New York reports thousands of dollars. All others report dollars.

| FRASER report | Assets page | Earnings page | Years, left to right |
|---|---:|---:|---|
| [New York 1962](https://fraser.stlouisfed.org/files/docs/historical/frbny/1962_frb_newyork.pdf) | 52 | 51 | 1962, 1961 |
| [Atlanta 1964](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1964_frbatl_annualreport.pdf) | 2 | 3 | 1964, 1963 |
| [Richmond 1943](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1943_frb_richmond.pdf) | 2 | 3 | 1943, 1942 |
| [Kansas City 1946](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1946_frb_kansascity.pdf) | 2 | 3 | 1946, 1945 |
| [Dallas 1965](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1965_frb_dallas.pdf) | 3 | 4 | 1965, 1964 |
| [San Francisco 1953](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1953_frb_sanfrancisco.pdf) | 3 | 4 | 1953, 1952 |
| [New York 1964](https://fraser.stlouisfed.org/files/docs/historical/frbny/1964_frb_newyork.pdf) | 54 | 53 | 1964, 1963 |
| [Atlanta 1966](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1966_frbatl_annualreport.pdf) | 2 | 3 | 1966, 1965 |

We read the scans before seeing any product output. We joined wrapped labels, removed leaders, and retained [heading context](../banks40/README.md). Both New York earnings titles include periods and units. San Francisco’s two printed `—0—` entries count as zero. A Kansas City dash, a Richmond blank, and two Atlanta dollar signs without figures stay nonnumeric.

The [tests](test_banks45.py) check 62 arithmetic relationships, scan provenance, and overlap. Of the 199 amounts on pages with archive search text, 193 matched digit sequences. Arithmetic and visual checks confirmed the remaining six Atlanta amounts. Kansas City has no search text. A second reader independently transcribed all 52 Kansas City and Richmond amounts, then verified 56 more at sorted positions 1, 6, 11, and 16 after locking. All agreed. No new OCR informed selection or transcription.

## Rebuild on macOS

From the repository root, use Python 3.13, Poppler 26.12.0, and sips 316. The first test runs offline. The optional download fetches about 25 MB. Choose a new output directory that does not exist yet.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks45/test_banks45.py
  python3.13 -IBS Tests/PublicFilings/banks45/test_banks45.py \
    --sources dist/banks45-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks45-test --sources dist/banks45-reports --work dist/banks45-test
  (cd dist/banks45-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier data, add `--prior dist/benchmarks` to check against 5,907 images and 5,396 references. Two builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `2f978e6dff7802e9f28e375a93d652ca1346826a3d0c1b756cf1e1b430555f3d`.
