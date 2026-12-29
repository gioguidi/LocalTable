# Historical Census scans, collection 40

Seven [U.S. Census Bureau P-60 reports](https://www2.census.gov/prod2/popscan/) contribute **361 numeric targets across 62 rows**, including nine negative changes. All seven pages contain a single one-bit scan. Report 071 was scanned at 200 ppi and the other six at 300 ppi. We rendered each excerpt at 192 dpi without preprocessing. The cases have one to five header rows and two to nine numeric columns.

## Sources and interpretation

The links use one-based PDF page numbers. Amounts retain the printed scale. For example, a poverty rate printed as 29.4 under a percent heading has the numeric target 29.4. A count printed as 18,310 under a thousands heading has the target 18,310.

| Report and PDF page | Figures | Headings, periods, and units |
|---|---:|---|
| [033, p. 6, Table E](https://www2.census.gov/prod2/popscan/p60-033.pdf#page=6) | 75 | Occupational medians in dollars for 1958, 1950, and 1939, then changes in percent over each stated interval |
| [039, p. 5, Table D](https://www2.census.gov/prod2/popscan/p60-039.pdf#page=5) | 49 | 1961 distribution in percent by income bracket and educational attainment |
| [056, p. 13, Table F](https://www2.census.gov/prod2/popscan/p60-056.pdf#page=13) | 52 | Lifetime income from age 18 to death, in constant 1966 dollars, across six years. The parenthesized column numbers are headings |
| [061, p. 3, Table D](https://www2.census.gov/prod2/popscan/p60-061.pdf#page=3) | 36 | Counts in thousands and poverty rates in 1967 and 1960, then percent changes. The row labelled “Percent of total” contains shares of each count |
| [062, p. 2, Table B](https://www2.census.gov/prod2/popscan/p60-062.pdf#page=2) | 20 | Right half only. Median and mean income in dollars within each of four sections. The page identifies 1967 outside the crop, so the grid contains no year |
| [071, p. 6, Table 5](https://www2.census.gov/prod2/popscan/p60-071.pdf#page=6) | 81 | Metropolitan totals for 1969, people as of March 1970. Each population group has a total in thousands, count below poverty in thousands, and rate in percent |
| [090, p. 10, Table B](https://www2.census.gov/prod2/popscan/p60-090.pdf#page=10) | 48 | Distributions in percent for 1972 and 1952, each split between all families and those with incomes of at least $15,000 in 1972 dollars |

## Annotation and independence

- We screened previously unused reports 001, 002, 004, 010, 017, 033, 037, 039, 056, 061, 062, 069, 071, and 090. We selected readable excerpts with varying header depths, section labels, and number formats before running any reader. We dropped a sampling table from issue 001 and Table A from issue 033 after finding repeated figures from earlier reports 003 and 032
- Two independent readings initially agreed on 360 of 361 figures. Enlarging page 13 of report 056 confirmed **229,290** in the 1963 column for eight years of elementary school. We also verified changes, ratios, and rounded shares against the printed values. The six percentages in report 039 for incomes of $3,000 to $4,999 sum to 98. We kept each printed value
- In the [manifest](history-test.json), each `headerSpans` entry is an inclusive Excel range relative to the reference grid. The upper left cell holds the heading. The remaining cells in the range are blank. Tests check that header ranges and single cells cover the heading area exactly once. The existing scorer receives the ordinary cells and header count, **without** span annotations
- We join wrapped lines, omit decorative leader dots and caption separators, and retain the labels and historical terminology as printed. In report 033 the five parenthesized superscript 2s refer to a footnote about missing data. We encode them as `[²]` because the scorer would otherwise normalize them to negative twos. Other unavailable entries retain `(X)` and `(NA)`
- The seven reports share one publisher with earlier samples. Treat each report as a group. The optional prior check compared 5,330 earlier image digests and 4,819 reference grids. No prior image or source matched, no same-length nonzero sequence exceeded 80% agreement, and no earlier grid shared two distinct multi-value rows of nonzero magnitudes. Similar layouts and individual values may recur

## Rebuild and verify

The [selection file](selection.txt) lists the report number, one-based PDF page, case suffix, and left, top, right, and bottom edges in pixels at 64 dpi. The manifest uses left, top, width, and height at 192 dpi.

From the repository root, run `python3.13 -IBS Tests/PublicFilings/history40/test_history40.py` for offline checks. Add `--prior dist/benchmarks` with the full earlier archive. The following rebuild also requires Poppler. Only the download uses the network.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history40.XXXXXXXX)
mkdir "$work/reports"
while read -r issue rest
do
  url="https://www2.census.gov/prod2/popscan/p60-$issue.pdf"
  curl --proto '=https' --proto-redir '=https' -fsSL "$url" -o "$work/reports/census$issue.pdf"
done < Tests/PublicFilings/history40/selection.txt
python3.13 -IBS Tests/PublicFilings/history40/test_history40.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history40-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `b030d32bff88c293d5ea03717c58aa085980761a78b2b304793c5faa43b195a9`.
