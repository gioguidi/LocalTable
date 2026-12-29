# Historical Census scans, collection 39

**14 public paper scans from 14 reports contain 857 numeric targets.** These [U.S. Census Bureau P-60 reports](https://www2.census.gov/prod2/popscan/) were published between 1969 and 1990. The excerpts include 176 rows of figures, 16 section labels, and 36 negative values in five reports. Tables range from three to ten numeric columns.

## Selection and checks

We screened the first 12 PDF pages of 22 previously unused issues numbered 1–187 with listed file sizes above 5 MB and up to 8.4 MB. We also checked some later pages. We chose readable tables or sections, keeping the original skew, noise, and broken print. We replaced report 104 because the scan exceeded the PDF page dimensions by more than 1%. Its replacement, report 121, shows a similar table for a different year.

The [selection file](selection.txt) gives the issue, one-based PDF page, case suffix, and left, top, right, and bottom edges at 64 dpi. The [manifest](history-test.json) gives left, top, width, and height at 192 dpi. Each source page contains a single one-bit scan. Four are 200 ppi and ten are 300 ppi.

Two agents read the figures separately without consulting recognition results. Tests check signed changes, ratios, counts, and rounding. In report 75, the share of women working in sales changes by −2.5 percentage points as printed, versus −2.6 from the displayed percentages. In report 117, the change in aggregate income from revised 1974 to 1975 is printed as −1.2%, versus −1.3% from the displayed totals. We retain both published figures.

- Counts, dollars, ratios, and percentages keep their printed scale. Numeric references omit significance stars and retain signs. Dashes, ellipses, (NA), (X), and (Z) stay text
- Spanning headings start at the first column of their span. We join wrapped body labels and omit decorative leaders. Placing vertically centered headers requires judgment. Historical terms follow the sources
- Report 74 covers the group aged 25 and over. Report 76 shows the first two population groups. Report 121 ends before cumulative distributions, 133 after metropolitan status, and 161 after type of family. A sliver of the next label is visible at the lower left of report 133 because of the page skew
- No source URL or image digest matched earlier inputs. Checks against 5,210 earlier images and 4,699 reference grids found no matching sequence above 80% agreement among equal-length sequences of nonzero values and no two distinct matching rows of multiple nonzero magnitudes
- These excerpts from one publisher share layouts across years. Treat each report as a group when assessing accuracy. Individual figures can recur elsewhere

## Reproduce

From the repository root, run `python3.13 -IBS Tests/PublicFilings/history39/test_history39.py`. Add `--prior dist/benchmarks` with the full prior input archive. Rebuilding requires Poppler. Only the download uses the network. The builder checks source, image, reference, and lock digests.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history39.XXXXXXXX)
mkdir "$work/reports"
while read -r issue rest
do
  url="https://www2.census.gov/prod2/popscan/p60-$issue.pdf"
  curl --proto '=https' --proto-redir '=https' -fsSL "$url" -o "$work/reports/census$issue.pdf"
done < Tests/PublicFilings/history39/selection.txt
python3.13 -IBS Tests/PublicFilings/history39/test_history39.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history39-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `054d66eb2223911b4156781e80276aa8c4500af586c16e838bb22fb1255732fe`.

## Sources

| P-60 report | Published | PDF page | Figures |
|---|---:|---:|---:|
| [066. Income in 1968 of Families and Persons in the United States](https://www2.census.gov/prod2/popscan/p60-066.pdf#page=7) | 1969 | 7 | 54 |
| [074. Annual Mean Income, Lifetime Income, and Educational Attainment of Men in the United States, for Selected Years, 1956 to 1968](https://www2.census.gov/prod2/popscan/p60-074.pdf#page=6) | 1970 | 6 | 88 |
| [075. Income in 1969 of Families and Persons in the United States](https://www2.census.gov/prod2/popscan/p60-075.pdf#page=12) | 1970 | 12 | 67 |
| [076. 24 Million Americans: Poverty in the United States, 1969](https://www2.census.gov/prod2/popscan/p60-076.pdf#page=11) | 1970 | 11 | 72 |
| [102. Characteristics of the Population Below the Poverty Level: 1974](https://www2.census.gov/prod2/popscan/p60-102.pdf#page=9) | 1976 | 9 | 60 |
| [117. Money Income in 1977 of Households in the United States](https://www2.census.gov/prod2/popscan/p60-117.pdf#page=6) | 1978 | 6 | 116 |
| [121. Money Income in 1978 of Households in the United States](https://www2.census.gov/prod2/popscan/p60-121.pdf#page=6) | 1980 | 6 | 40 |
| [126. Money Income of Households in the United States: 1979](https://www2.census.gov/prod2/popscan/p60-126.pdf#page=11) | 1981 | 11 | 48 |
| [133. Characteristics of the Population Below the Poverty Level: 1980](https://www2.census.gov/prod2/popscan/p60-133.pdf#page=9) | 1982 | 9 | 78 |
| [136. Characteristics of Households and Persons Receiving Selected Noncash Benefits: 1981](https://www2.census.gov/prod2/popscan/p60-136.pdf#page=11) | 1983 | 11 | 54 |
| [152. Characteristics of the Population Below the Poverty Level: 1984](https://www2.census.gov/prod2/popscan/p60-152.pdf#page=10) | 1986 | 10 | 33 |
| [158. Poverty in the United States: 1985](https://www2.census.gov/prod2/popscan/p60-158.pdf#page=10) | 1987 | 10 | 57 |
| [161. Money Income and Poverty Status in the United States: 1987 (Advance Data From the March 1988 Current Population Survey)](https://www2.census.gov/prod2/popscan/p60-161.pdf#page=11) | 1988 | 11 | 48 |
| [167. Trends in Income, by Selected Characteristics: 1947 to 1988](https://www2.census.gov/prod2/popscan/p60-167.pdf#page=10) | 1990 | 10 | 42 |
