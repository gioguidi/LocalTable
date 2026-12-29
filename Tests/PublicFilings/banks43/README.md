# Federal Reserve Bank scans, collection 43

The [20 excerpts](banks-test.json) cover **221 numeric targets in 111 rows** from ten new reports across seven districts. They test two-period tables with faint type, wrapped labels, separators, and headings. Nine excerpts retain a title. New York’s 1939 assets page prints only the unit line above the columns.

Keep each report’s two pages together and check sensitivity by district. Earlier collections cover the same districts. These pages have no negative amounts or percentages, and their opening rows may be simpler than a full statement.

## Sources and checks

The table follows acceptance order. Page numbers start at one in each FRASER PDF. New York reports show thousands of dollars. All others show dollars.

| FRASER report | Assets page | Earnings page | Periods from left to right |
|---|---:|---:|---|
| [New York 1951](https://fraser.stlouisfed.org/files/docs/historical/frbny/1951_frb_newyork.pdf) | 53 | 56 | 1951, 1950 |
| [Boston 1955](https://fraser.stlouisfed.org/files/docs/historical/frbbos/1955_frbboston_annualreport.pdf) | 20 | 21 | 1955, 1954 |
| [Atlanta 1949](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1949_frbatl_annualreport.pdf) | 56 | 57 | 1949, 1948 |
| [Kansas City 1931](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1931_frb_kansascity.pdf) | 9 | 11 | 1930, 1931 |
| [Dallas 1959](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1959_frb_dallas.pdf) | 2 | 3 | 1959, 1958 |
| [Minneapolis 1951](https://fraser.stlouisfed.org/files/docs/historical/frbminn/1951_frb_minneapolis.pdf) | 25 | 24 | 1951, 1950 |
| [San Francisco 1932](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1932_frb_sanfrancisco.pdf) | 11 | 15 | 1932, 1931 |
| [Kansas City 1941](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1941_frb_kansascity.pdf) | 2 | 3 | 1941, 1940 |
| [New York 1939](https://fraser.stlouisfed.org/files/docs/historical/frbny/1939_frb_newyork.pdf) | 41 | 43 | 1939, 1938 |
| [Atlanta 1957](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1957_frbatl_annualreport.pdf) | 2 | 3 | 1957, 1956 |

The [sampling plan](selection.md) prioritizes new districts. Seven qualified, followed by three repeats in [candidate order](order.txt). Minneapolis 1960 and San Francisco 1937 returned 404. The six candidates from Richmond, Philadelphia, and Chicago timed out. Both Cleveland reports had layered scans. Dallas 1955 prints titles and section labels alongside the body, which prevents an opening crop with the required headings. St. Louis 1958 prints both schedules on the same page. No reserve reports were needed.

One visual transcription preserved printed values and joined wrapped labels, removing dot leaders. Atlanta 1949 prints `None` for one industrial loan entry, which remains text. Minneapolis 1951 prints two zeros. Each amount was checked against the archive’s search text. The three discrepancies in Kansas City 1931, Minneapolis 1951, and Atlanta 1957 were resolved using the visible figures and printed totals. All 46 arithmetic checks reconcile. No fresh OCR or product output informed the references.

The [tests](test_banks43.py) verify the [heading annotations](../banks40/README.md), source and crop hashes, and numeric overlap. No crop hashes matched the 5,447 earlier images and no source URLs matched the 4,936 earlier references.

## Rebuild on macOS

Use Python 3.13, Poppler 26.12.0, and sips 316 from the project root. The first command works offline. The optional download fetches about 39 MB. Omit `--download` for saved reports and use a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks43/test_banks43.py
  python3.13 -IBS Tests/PublicFilings/banks43/test_banks43.py \
    --sources dist/banks43-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks43-test --sources dist/banks43-reports --work dist/banks43-test
  (cd dist/banks43-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier inputs, add `--prior dist/benchmarks` to the test command. Two builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `168d91883765dbea52d48bef94c2224d46336725484a02328eaca048fdbb35fc`.
