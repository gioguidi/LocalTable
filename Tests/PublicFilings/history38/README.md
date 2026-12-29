# Historical Census scans, collection 38

**14 public paper scans from 14 reports contain 603 numeric targets.** These [U.S. Census Bureau P-60 reports](https://www2.census.gov/prod2/popscan/) were published between 1949 and 1982. The tables span one to eight numeric columns. There are 169 rows with figures, 19 section labels, and two rows with only missing-data markers. Two reports account for all 14 negatives.

## Selection and checks

We screened up to the first 12 PDF pages of 19 previously unused reports among issues 1–100 listed above 2 MB and up to 5 MB. We also considered three unused advance reports from the earlier search of issues 101–187. We chose readable tables or sections, keeping the original skew, noise, and broken print. The [selection file](selection.txt) gives the issue, one-based PDF page, case suffix, and left, top, right, and bottom edges at 64 dpi. The [manifest](history-test.json) gives left, top, width, and height at 192 dpi. Each source page contains a single one-bit scan at about 300 ppi.

Two agents read the figures separately without consulting recognition results. For report 60, [Table 1, PDF page 22](https://www2.census.gov/prod2/popscan/p60-060.pdf#page=22) confirms two faded medians in Table B, $3,346 and $3,518. In this table, five percentage differences deviate by 0.1 percentage points from the change calculated with the printed amounts. The tests preserve these discrepancies and check counts, shares, and signed changes in other tables.

- Counts, dollars, and percentages keep their printed scale. In report 127, we remove significance stars from the numeric references and keep the negative signs. A dash and the markers (B) and (NA) stay text
- Spanning headings start at the first column of their span. We join wrapped body labels and omit decorative leaders. Placing vertically centered headers requires judgment. Historical terms follow the sources
- Report 35 ends after family size and report 125 after the $22,500 to $24,999 band. Reports 35 and 41 share 11 observations from their 1947 comparison column, with different current years and changes. The two symmetric rows in report 5 repeat by design
- No source URL or image digest matched earlier inputs. Checks against 5,090 earlier images and 4,579 reference grids found no matching sequence above 80% agreement among equal-length sequences of nonzero values and no two distinct matching rows of multiple nonzero magnitudes
- These excerpts from one publisher share layouts across years. Treat each report as a group when assessing accuracy. Individual figures can recur elsewhere

## Reproduce

From the repository root, run `python3.13 -IBS Tests/PublicFilings/history38/test_history38.py`. Add `--prior dist/benchmarks` with the full prior input archive. Rebuilding requires Poppler. Only the download uses the network. The builder checks source, image, reference, and lock digests.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history38.XXXXXXXX)
mkdir "$work/reports"
while read -r issue rest
do
  url="https://www2.census.gov/prod2/popscan/p60-$issue.pdf"
  curl --proto '=https' --proto-redir '=https' -fsSL "$url" -o "$work/reports/census$issue.pdf"
done < Tests/PublicFilings/history38/selection.txt
python3.13 -IBS Tests/PublicFilings/history38/test_history38.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history38-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `0fb9d031d06a6d80c92ffa7203fb723631bb97e37cab0512bb99888d929aa537`.

## Sources

| P-60 report | Published | PDF page | Figures |
|---|---:|---:|---:|
| [005. Income of Families and Persons in the United States: 1947](https://www2.census.gov/prod2/popscan/p60-005.pdf#page=10) | 1949 | 10 | 48 |
| [006. Income of Families and Persons in the United States: 1948](https://www2.census.gov/prod2/popscan/p60-006.pdf#page=4) | 1950 | 4 | 18 |
| [011. Income of Persons in the United States: 1951](https://www2.census.gov/prod2/popscan/p60-011.pdf#page=4) | 1953 | 4 | 45 |
| [035. Income of Families and Persons in the United States: 1959](https://www2.census.gov/prod2/popscan/p60-035.pdf#page=6) | 1961 | 6 | 33 |
| [041. Income of Families and Persons in the United States: 1962](https://www2.census.gov/prod2/popscan/p60-041.pdf#page=9) | 1963 | 9 | 57 |
| [043. Income of Families and Persons in the United States: 1963](https://www2.census.gov/prod2/popscan/p60-043.pdf#page=11) | 1964 | 11 | 28 |
| [047. Income in 1964 of Families and Persons in the United States](https://www2.census.gov/prod2/popscan/p60-047.pdf#page=5) | 1965 | 5 | 24 |
| [053. Income in 1966 of Families and Persons in the United States](https://www2.census.gov/prod2/popscan/p60-053.pdf#page=9) | 1967 | 9 | 60 |
| [059. Income in 1967 of Families in the United States](https://www2.census.gov/prod2/popscan/p60-059.pdf#page=4) | 1969 | 4 | 67 |
| [060. Income in 1967 of Persons in the United States](https://www2.census.gov/prod2/popscan/p60-060.pdf#page=12) | 1969 | 12 | 48 |
| [064. Supplementary Report on Income in 1967 of Families and Persons in the United States](https://www2.census.gov/prod2/popscan/p60-064.pdf#page=7) | 1969 | 7 | 48 |
| [125. Money Income and Poverty Status of Families and Persons in the United States: 1979 (Advance Report)](https://www2.census.gov/prod2/popscan/p60-125.pdf#page=6) | 1980 | 6 | 66 |
| [127. Money Income and Poverty Status of Families and Persons in the United States: 1980 (Advance Data From the March 1981 Current Population Survey)](https://www2.census.gov/prod2/popscan/p60-127.pdf#page=6) | 1981 | 6 | 48 |
| [134. Money Income and Poverty Status of Families and Persons in the United States: 1981 (Advance Data From the March 1982 Current Population Survey)](https://www2.census.gov/prod2/popscan/p60-134.pdf#page=36) | 1982 | 36 | 13 |
