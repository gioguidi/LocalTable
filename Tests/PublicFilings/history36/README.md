# Historical Census scans, collection 36

**Fourteen public paper scans from 14 reports contain 459 numeric targets.** The [Census P-60 archive](https://www2.census.gov/prod2/popscan/) supplies one page per report from 1951 to 1969. The 141 rows of figures include 18 negative changes and 40 amounts with printed dollar signs. There are also 13 standalone body labels and four `(X)` markers. The references reproduce historical terminology.

## Selection and limitations

We screened the first six PDF pages, or all pages of shorter reports, of 33 issues. These were the files listed at 2.0 MB or below among issues 1–72 after excluding reports used in earlier grids. We also screened the remaining pages of issue 67 for tables of changes. [Collection 34](../history34/README.md) screened some of the same issues. No selected report contributed a previous benchmark grid.

We chose upright, legible tables or coherent sections with one label column, one to six numeric columns, and at least three data rows. We chose the men's section in issue 16 and Table E in issue 20 to avoid treating a parenthesized footnote as a negative amount. Issues 38, 40, and 50 show sections of the left panel under a page-wide title. Issue 55 ends at the first section boundary. No recognition results informed the selection or transcription.

These are readable excerpts from one publisher. Layouts recur across years, especially in issues 38 and 40. Issue 20 contributes 60 figures, and all 18 negatives come from issue 67. Document-level comparisons are important. These checks cannot rule out individual statistics repeated in other publications.

## Reference checks

- [Selection](selection.txt) records the issue, one-based PDF page, case suffix, and left, top, right, and bottom edges at 64 dpi. The [manifest](history-test.json) uses the same bounds at 192 dpi as left, top, width, and height. The source pages each have one full-page, one-bit image. Four are 200 ppi and ten are 300 ppi. The reader receives only the unenhanced PNG crops
- We checked each crop at higher magnification. A second agent read the numeric cells independently on all 14 images. No disagreements remained. Lines in multirow titles and headings retain their order. Vertically centered words can sit between lines and their row placement requires judgment. Spanning headings start at the first column of their span. We join wrapped body labels and omit decorative leaders
- We keep the printed scale when a heading indicates thousands or percentages. Following collection 34, the 14 ratios in issue 46 receive a leading zero for numeric scoring (e.g., `.54` becomes `0.54`). Years in that table are labels. The `(X)` entries in issue 50 stay text
- The [tests](test_history36.py) compare totals, ratios, signed changes, and rounded shares. In issue 65, income bands add to 61,804,000 households while the table prints 61,805,000. The $10,000–$14,999 share is printed as 21.8, although the printed counts give 21.7 to one decimal place. We retain both printed figures
- No URL or image hash matched the prior collection of 4,850 images and 4,339 structured references. No earlier grid had more than 80% agreement on an equal-length sequence of nonzero values or shared two different rows of multiple nonzero magnitudes. Within this set, issues 20 and 55 share a row of six totals of 100 percent

## Reproduce

Run the offline checks from the repository root with Python 3.13. Pass `--prior dist/benchmarks` if you have the full earlier input archive.

```sh
python3.13 -IBS Tests/PublicFilings/history36/test_history36.py
```

The optional rebuild uses Poppler (tested with 26.12.0). Only downloading the public PDFs needs network access. The [builder](../archival/rebuild.py) checks each PDF and image digest, the transcription, and the final lock. Keep the reports and images outside Git.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history36.XXXXXXXX)
mkdir "$work/reports"
for issue in 008 014 016 020 023 032 038 040 046 050 055 058 065 067
do
  url="https://www2.census.gov/prod2/popscan/p60-$issue.pdf"
  curl --proto '=https' --proto-redir '=https' -fsSL "$url" -o "$work/reports/census$issue.pdf"
done
python3.13 -IBS Tests/PublicFilings/history36/test_history36.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history36-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `584013d9184b5ff80476699b3d4642d11552e1f2b29045066a581091478ff229`.

## Public sources

| P-60 report | Published | PDF page | Figures |
|---|---:|---:|---:|
| [8. American Children: Economic Characteristics of Their Families](https://www2.census.gov/prod2/popscan/p60-008.pdf#page=3) | 1951 | 3 | 15 |
| [14. Income of Persons in the United States: 1952](https://www2.census.gov/prod2/popscan/p60-014.pdf#page=1) | 1953 | 1 | 18 |
| [16. Income of Persons in the United States: 1953](https://www2.census.gov/prod2/popscan/p60-016.pdf#page=3) | 1955 | 3 | 15 |
| [20. Family Income in the United States: 1954 and 1953](https://www2.census.gov/prod2/popscan/p60-020.pdf#page=5) | 1955 | 5 | 60 |
| [23. Income of Persons in the United States: 1955](https://www2.census.gov/prod2/popscan/p60-023.pdf#page=4) | 1956 | 4 | 32 |
| [32. Slight Rise in Family Income in 1958](https://www2.census.gov/prod2/popscan/p60-032.pdf#page=1) | 1959 | 1 | 11 |
| [38. Average Family Income Increases in 1961](https://www2.census.gov/prod2/popscan/p60-038.pdf#page=3) | 1962 | 3 | 39 |
| [40. Average Family Income Up 4 Percent in 1962](https://www2.census.gov/prod2/popscan/p60-040.pdf#page=3) | 1963 | 3 | 33 |
| [46. Income of the Elderly in 1963](https://www2.census.gov/prod2/popscan/p60-046.pdf#page=3) | 1965 | 3 | 42 |
| [50. Median Income of Persons Up in 1965](https://www2.census.gov/prod2/popscan/p60-050.pdf#page=3) | 1966 | 3 | 44 |
| [55. Family Income Advances, Poverty Reduced in 1967](https://www2.census.gov/prod2/popscan/p60-055.pdf#page=3) | 1968 | 3 | 48 |
| [58. Year-Round Workers with Low Earnings in 1966](https://www2.census.gov/prod2/popscan/p60-058.pdf#page=4) | 1969 | 4 | 51 |
| [65. Household Income in 1968 and Selected Social and Economic Characteristics of Households](https://www2.census.gov/prod2/popscan/p60-065.pdf#page=1) | 1969 | 1 | 24 |
| [67. Socioeconomic Trends in Poverty Areas 1960 to 1968](https://www2.census.gov/prod2/popscan/p60-067.pdf#page=11) | 1969 | 11 | 27 |
