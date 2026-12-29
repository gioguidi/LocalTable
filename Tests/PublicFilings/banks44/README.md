# Federal Reserve Bank scans, collection 44

The [30 excerpts](banks-test.json) cover **497 numeric targets in 252 rows** from 15 new reports across seven districts. Fourteen crops include a title. Two numbers are negative, 16 are printed zeros, and none are percentages.

Compare results by report and by district. The archive uses familiar accounting layouts and the excerpts start at the top of each table. This sample offers little evidence about unfamiliar issuers, mid-table crops, phone photos, or negative amounts.

**Five reports repeat one comparative year.** Minneapolis 1953 and 1957, Atlanta 1959, New York 1955, and Kansas City 1939 share figures with neighboring editions in earlier samples. Also check the remaining 20 images and 325 targets. The [tests](test_banks44.py) flag three or more shared nonzero values between any two excerpts from the same district. This helps detect repeated columns even when the column order or row labels change. It cannot rule out every similarity.

## Sources

Each FRASER PDF contributes one statement of condition and one earnings schedule. Page numbers start at one. New York reports use thousands of dollars. All others use dollars.

| FRASER report | Assets page | Earnings page | Periods from left to right |
|---|---:|---:|---|
| [New York 1944](https://fraser.stlouisfed.org/files/docs/historical/frbny/1944_frb_newyork.pdf) | 58 | 61 | 1944, 1943 |
| [Minneapolis 1953](https://fraser.stlouisfed.org/files/docs/historical/frbminn/1953_frb_minneapolis.pdf) | 30 | 29 | 1953, 1952 |
| [San Francisco 1945](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1945_frb_sanfrancisco.pdf) | 2 | 3 | 1945, 1944 |
| [Dallas 1957](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1957_frb_dallas.pdf) | 13 | 14 | 1957, 1956 |
| [Atlanta 1959](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1959_frbatl_annualreport.pdf) | 2 | 3 | 1959, 1958 |
| [Minneapolis 1957](https://fraser.stlouisfed.org/files/docs/historical/frbminn/1957_frb_minneapolis.pdf) | 27 | 28 | 1957, 1956 |
| [Kansas City 1943](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1943_frb_kansascity.pdf) | 2 | 3 | 1943, 1942 |
| [Dallas 1963](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1963_frb_dallas.pdf) | 2 | 3 | 1963, 1962 |
| [Richmond 1948](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1948_frb_richmond.pdf) | 2 | 3 | 1948, 1947 |
| [New York 1955](https://fraser.stlouisfed.org/files/docs/historical/frbny/1955_frb_newyork.pdf) | 56 | 59 | 1955, 1954 |
| [Minneapolis 1947](https://fraser.stlouisfed.org/files/docs/historical/frbminn/1947_frb_minneapolis.pdf) | 18 | 17 | 1947, 1946 |
| [San Francisco 1949](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1949_frb_sanfrancisco.pdf) | 2 | 3 | 1949, 1948 |
| [New York 1960](https://fraser.stlouisfed.org/files/docs/historical/frbny/1960_frb_newyork.pdf) | 52 | 54 | 1960, 1959 |
| [Atlanta 1962](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1962_frbatl_annualreport.pdf) | 3 | 4 | 1962, 1961 |
| [Kansas City 1939](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1939_frb_kansascity.pdf) | 3 | 5 | 1938, 1939 |

## Selection and validation

The [sampling plan](selection.md) and [candidate list](order.txt) cover 35 initial reports plus five reserves. The first reserve completed the sample. Ten initial downloads timed out and three returned 404. Of the remaining exclusions, Atlanta 1932, 1938, and 1945 each show one period. Philadelphia 1946 shows three. Kansas City 1925 lacks the required schedules and its 1935 report has separate subtotal columns and no search layer. Cleveland 1961 uses layers. St. Louis 1963 prints both schedules on the same page.

The references join wrapped labels, remove dot leaders, and put spanning headings in the first covered cell. The [heading annotations](../banks40/README.md) record printed periods, units, and sections. New York 1944 separates the assets title from the table with prose. Dallas 1957 prints its earnings title off to the side. Both are excluded from the respective crops. The New York 1960 earnings title stays because its last line includes the period and units.

We checked the visual transcription against the archive’s search text and 132 arithmetic relationships. A second reader reviewed four evenly spaced excerpts in sorted order (1, 11, 20, and 30). All 68 numbers, both dashes, and the period headings agreed. The [search text check](test_banks44.py) compares digit sequences only, so it cannot confirm signs, punctuation, or placement. The 24 amounts absent as digit sequences in the search layer were checked against the printed scans and subtotals. The [overlap checks](../archival/check_scans.py) found no reused image hashes among 5,607 earlier images or repeated source URLs among 5,096 earlier references. No new OCR or product output informed selection or transcription.

- Consistent with [collection 35](../banks35/README.md), six San Francisco zeros flanked by dashes count as numeric zeros. Standalone dashes and daggers stay text. Minneapolis leaves the 1957 Bills Discounted cell blank
- The two superscript asterisks on Minneapolis 1947 bills discounted identify foreign loans on gold. The references keep the numeric amounts without these footnote marks
- San Francisco 1945 prints `14,819,880,76`. The reference preserves that string. Only the arithmetic check reads the final comma as a decimal point
- Atlanta 1962 prints net additions of `$982,894` without a minus sign. The target is positive as printed. The arithmetic check deducts it from net earnings because deductions exceed additions

## Rebuild on macOS

Use Python 3.13, Poppler 26.12.0, and sips 316 from the project root. The first command works offline. The optional download fetches about 26 MB. Omit `--download` for saved reports and use a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks44/test_banks44.py
  python3.13 -IBS Tests/PublicFilings/banks44/test_banks44.py \
    --sources dist/banks44-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks44-test --sources dist/banks44-reports --work dist/banks44-test
  (cd dist/banks44-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier inputs, add `--prior dist/benchmarks` to the test command. Two builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `1e7c18f414225c379504c0c690ee252599ab32b2614e49a89f2d5fe5b87b9a95`.
