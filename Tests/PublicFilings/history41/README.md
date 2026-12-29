# Historical Census scans, collection 41

Seven [U.S. Census Bureau P-60 reports](https://www2.census.gov/prod2/popscan/) contribute **284 numeric targets in 54 rows**, including 16 negatives. Each page contains one full-page, one-bit paper scan at 200 or 300 ppi. We rendered the excerpts at 192 dpi without enhancement.

| PDF page | Figures | Excerpt and units |
|---|---:|---|
| [098, p. 11, Table H](https://www2.census.gov/prod2/popscan/p60-098.pdf#page=11) | 24 | All races, age 65 and over. Counts and standard errors in thousands, then percentages |
| [109, p. 4, Table B](https://www2.census.gov/prod2/popscan/p60-109.pdf#page=4) | 40 | Household income bands before cumulative distributions. Households in thousands, mean in dollars, aggregate in billions, and shares in percent |
| [115, p. 9, Table A](https://www2.census.gov/prod2/popscan/p60-115.pdf#page=9) | 32 | First eight rows of poverty counts and changes in thousands, then percent change |
| [119, p. 10, Table B](https://www2.census.gov/prod2/popscan/p60-119.pdf#page=10) | 42 | Renter-occupied units. Counts in thousands, poverty rates, and shares by housing arrangement |
| [124, p. 11, Table B](https://www2.census.gov/prod2/popscan/p60-124.pdf#page=11) | 60 | Family size section. Counts in thousands, shares in percent, and mean size in people |
| [138, p. 8, Table A](https://www2.census.gov/prod2/popscan/p60-138.pdf#page=8) | 42 | First seven rows of poverty counts in thousands, rates in percent, and differences in each |
| [143, p. 8, Table C](https://www2.census.gov/prod2/popscan/p60-143.pdf#page=8) | 44 | Full table of noncash benefits. Household totals in thousands, remaining figures in percent |

## Checks and limitations

Two visual readings agreed on the printed figures. We selected readable excerpts with varied headings before any recognition run. We excluded issue 080's opening table because issue 078 already covers the same breakdown. No source or image digest, repeated pair of distinct multi-value rows, or equal-length nonzero sequence with over 80% agreement matched the available archive of 5,369 images and 4,858 reference grids. These seven documents share a publisher and repeat familiar layouts. Treat reports as groups when comparing results.

The [manifest](history-test.json) uses inclusive Excel ranges for `headerSpans`, anchored at the upper left. The reader receives only images. We joined wrapped headings and removed decorative leaders and significance stars. Percentages retain their printed scale. Ellipses remain text. In issue 109 the displayed bands sum to 74,141 thousand households against a printed total of 74,142. The reference preserves both.

## Reproduce

Run `python3.13 -IBS Tests/PublicFilings/history41/test_history41.py` offline, adding `--prior dist/benchmarks` with the full earlier archive. The [selection file](selection.txt) lists the report, one-based PDF page, case suffix, and left, top, right, and bottom edges at 64 dpi. Rebuilding requires Poppler. Only the download uses the network.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history41.XXXXXXXX)
mkdir "$work/reports"
while read -r issue rest
do
  url="https://www2.census.gov/prod2/popscan/p60-$issue.pdf"
  curl --proto '=https' --proto-redir '=https' -fsSL "$url" -o "$work/reports/census$issue.pdf"
done < Tests/PublicFilings/history41/selection.txt
python3.13 -IBS Tests/PublicFilings/history41/test_history41.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history41-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `f20a372d96c19a4aba6cd73fe16d2ac4a6b6c85ee752a3922e44e0e24ddf6549`.
