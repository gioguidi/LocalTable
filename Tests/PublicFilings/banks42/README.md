# Federal Reserve Bank scans, collection 42

The [eight paper excerpts](banks-test.json) cover **114 amounts in 57 rows** from four new reports. Each table has two period columns. Five include a title and three start at the column headings. Keep both pages of each report together in comparisons. The same districts appear in earlier collections. These tables contain two printed zeros and no negatives or percentages.

| Source PDF on FRASER | Assets page | Earnings page | Periods from left to right |
|---|---:|---:|---|
| [Minneapolis 1958](https://fraser.stlouisfed.org/files/docs/historical/frbminn/1958_frb_minneapolis.pdf) | 25 | 27 | 1957, 1958 |
| [Richmond 1964](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1964_frb_richmond.pdf) | 45 | 46 | 1964, 1963 |
| [New York 1956](https://fraser.stlouisfed.org/files/docs/historical/frbny/1956_frb_newyork.pdf) | 56 | 58 | 1956, 1955 |
| [Boston 1951](https://fraser.stlouisfed.org/files/docs/historical/frbbos/1951_frbboston_annualreport.pdf) | 2 | 3 | 1950, 1949 |

Page numbers start at one. The first four [candidates](order.txt) met the [sampling rules](selection.md). We retained the New York earnings title because its final line states the units. Both New York tables show thousands of dollars. All other tables show dollars. The Boston report appeared in January 1951 and covers the previous two years.

The references preserve printed positions and decimals, combine wrapped titles and labels, and remove dot leaders. Minneapolis leaves both Bills Discounted cells empty. The manifest adds `titleIncluded` to the [heading annotations](../banks40/README.md). The reader receives only the image.

Two independent visual readings agreed on all figures. Six amounts on the faded Richmond pages differ from the archive search text. We kept the printed values. All 28 arithmetic checks reconcile. No product predictions or new OCR informed selection. The [checks](test_banks42.py) found no matching crop hashes among 5,408 earlier images or repeated source URLs among 4,897 earlier references. The numeric overlap checks also passed.

## Rebuild on macOS

Use Python 3.13, Poppler 26.12.0, and sips 316 from the project root. The first command works offline. The optional download fetches about 7 MB. Omit `--download` for saved reports and use a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks42/test_banks42.py
  python3.13 -IBS Tests/PublicFilings/banks42/test_banks42.py \
    --sources dist/banks42-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks42-test --sources dist/banks42-reports --work dist/banks42-test
  (cd dist/banks42-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier inputs, add `--prior dist/benchmarks` to the test command. Two builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `6d76ae0bb6e3908e5db7a5c2f2037f9a4bb8aab7e439ec865762072113296536`.
