# Historical Census scans, collection 37

**14 public paper scans from 14 reports contain 666 numeric targets.** These [U.S. Census Bureau P-60 reports](https://www2.census.gov/prod2/popscan/) were published between 1976 and 1995. Each table includes its headings and one to seven numeric columns. The 167 rows of figures include 53 negatives in three reports. Another 18 rows contain section labels. Historical wording follows the sources.

## Selection and checks

We screened the first 12 PDF pages of the 21 numbered reports listed at 3.5 MB or less among issues 101–187. We also looked for threshold tables in appendices. We selected readable tables or sections, keeping the original skew, noise, and broken print. The [selection file](selection.txt) gives the issue, one-based PDF page, case suffix, and left, top, right, and bottom edges at 64 dpi. The [manifest](history-test.json) gives left, top, width, and height at 192 dpi. Each source page contains one full-page, one-bit image. Three are 200 ppi and eleven are 300 ppi.

Two agents independently read the figures without consulting recognition results. An ambiguous digit in report 139 was resolved by checking [detailed Table 1, PDF page 18](https://www2.census.gov/prod2/popscan/p60-139.pdf#page=18). Other checks include signed changes, rounded shares, and subtotals. In report 120, the printed poverty rates 32.6 and 13.9 differ from 30.6 and 14.0 calculated from the displayed counts. We retain the printed values.

- Counts, dollars, ratios, and percentages keep their printed scale. Years and footnotes remain in the headers or labels. A dash and the markers (B), (X), and (Z) stay text
- Spanning headings start at the first column of their span. We join wrapped body labels and omit decorative leaders. Placing vertically centered headers requires judgment
- Report 107 ends at the $10,000–$10,999 band. Reports 116 and 120 cover persons, 139 covers men, and 165 covers age and age of children. Reports 173 and 187 end after race and Hispanic origin
- No source URL or image digest matched earlier inputs. Checks against 4,970 earlier images and 4,459 reference grids found no matching sequence above 80% agreement among equal-length sequences of nonzero values and no two distinct matching rows of multiple nonzero magnitudes
- Layouts recur across years. Reports 128 and 135 share a row of four 100% totals. The threshold tables use different years. These are selected excerpts from one publisher and some figures may recur elsewhere

## Reproduce

From the repository root, run `python3.13 -IBS Tests/PublicFilings/history37/test_history37.py`. Add `--prior dist/benchmarks` with the full prior input archive. Rebuilding requires Poppler. Only the download uses the network. The builder checks source, image, reference, and lock digests.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history37.XXXXXXXX)
mkdir "$work/reports"
while read -r issue rest
do
  url="https://www2.census.gov/prod2/popscan/p60-$issue.pdf"
  curl --proto '=https' --proto-redir '=https' -fsSL "$url" -o "$work/reports/census$issue.pdf"
done < Tests/PublicFilings/history37/selection.txt
python3.13 -IBS Tests/PublicFilings/history37/test_history37.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history37-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `3a678feaa0c6771ebfa51aa54df95b5380e845c5d76e6e658d5232e918a6d9e2`.

## Sources

| P-60 report | Published | PDF page | Figures |
|---|---:|---:|---:|
| [103. Money Income and Poverty Status of Families and Persons in the United States: 1975 and 1974 Revisions](https://www2.census.gov/prod2/popscan/p60-103.pdf#page=12) | 1976 | 12 | 51 |
| [107. Money Income and Poverty Status of Families and Persons in the United States: 1976](https://www2.census.gov/prod2/popscan/p60-107.pdf#page=7) | 1977 | 7 | 44 |
| [116. Money Income and Poverty Status of Families and Persons in the United States: 1977](https://www2.census.gov/prod2/popscan/p60-116.pdf#page=7) | 1978 | 7 | 56 |
| [120. Money Income and Poverty Status of Families and Persons in the United States: 1978](https://www2.census.gov/prod2/popscan/p60-120.pdf#page=10) | 1979 | 10 | 75 |
| [128. Characteristics of Households Receiving Noncash Benefits: 1980](https://www2.census.gov/prod2/popscan/p60-128.pdf#page=3) | 1981 | 3 | 44 |
| [135. Characteristics of Households Receiving Selected Noncash Benefits: 1981](https://www2.census.gov/prod2/popscan/p60-135.pdf#page=8) | 1982 | 8 | 44 |
| [139. Lifetime Earnings Estimates for Men and Women in the United States: 1979](https://www2.census.gov/prod2/popscan/p60-139.pdf#page=9) | 1983 | 9 | 50 |
| [140. Money Income and Poverty Status of Families and Persons in the United States: 1982](https://www2.census.gov/prod2/popscan/p60-140.pdf#page=35) | 1983 | 35 | 13 |
| [141. Characteristics of Households Receiving Selected Noncash Benefits: 1982](https://www2.census.gov/prod2/popscan/p60-141.pdf#page=7) | 1983 | 7 | 60 |
| [149. Money Income and Poverty Status of Families and Persons in the United States: 1984](https://www2.census.gov/prod2/popscan/p60-149.pdf#page=9) | 1985 | 9 | 35 |
| [154. Money Income and Poverty Status of Families and Persons in the United States: 1985](https://www2.census.gov/prod2/popscan/p60-154.pdf#page=39) | 1986 | 39 | 13 |
| [165. Earnings of Married-Couple Families: 1987](https://www2.census.gov/prod2/popscan/p60-165.pdf#page=6) | 1989 | 6 | 48 |
| [173. Child Support and Alimony: 1989](https://www2.census.gov/prod2/popscan/p60-173.pdf#page=11) | 1991 | 11 | 58 |
| [187. Child Support for Custodial Mothers and Fathers: 1991](https://www2.census.gov/prod2/popscan/p60-187.pdf#page=7) | 1995 | 7 | 75 |
