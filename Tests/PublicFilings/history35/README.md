# Historical Census scans, collection 35

This holdout contains **14 excerpts from 14 previously unused [Census P-60 reports](https://www2.census.gov/prod2/popscan/)** published from 1970 to 1975. The scans include 446 numbers in 143 data rows, 11 standalone body labels, two negative changes, nine dollar amounts with printed currency signs, and two nonnumeric markers. The references preserve historical terminology from the original reports.

## What this sample measures

Among issues 73–100, we screened the first eight PDF pages of the 15 files listed under 2.1 MB in the archive. We then screened the same pages of the 10 larger issues through 92. We chose upright, legible tables or coherent sections with one label column, up to six numeric columns, at least three data rows, and at least six numbers. We excluded crowded or sideways grids, unclear figures, and overlapping annotations. Our [selection](selection.txt) fixed the page and crop boundaries before transcription. No LocalTable output or fresh OCR informed these choices.

- Each report contributes one page. Issues 81, 86, 89, and 91 use the opening sections covering persons, 1971, age of head, and residence counts, respectively. Issue 99 ends at the $10,000–$11,999 band before later rows with shared amounts. Issues 83 and 87 use separate regional and occupational panels with their own headings under a wider caption
- This is a sample of readable excerpts from one publisher. Annual layouts recur, and national statistics can appear in more than one report. Issues 83 and 85 cover 1971 in an advance and a later release. The selected tables differ but share the $10,285 median. Issue 96 reuses three 1972 totals from issue 89 as comparison values. No two selected grids share an entire row of multiple nonzero figures
- We checked 4,730 previous image hashes and 4,219 earlier reference grids. No URL or image hash matched. No equal-length sequence of nonzero values agreed in more than 80% of positions, and no pair with an older case shared two distinct rows of multiple nonzero magnitudes. These checks cannot identify every common source statistic

## Verification

Each line of [selection.txt](selection.txt) records the issue, one-based PDF page, case suffix, and left, top, right, and bottom edges in a 64 dpi preview. The [manifest](history-test.json) uses the same bounds as left, top, width, and height at 192 dpi. Each source page contains one full-page, one-bit image with no separate mask. Two pages are 200 ppi and the other twelve are 300 ppi. One page also has searchable text. The reader receives only the unenhanced PNG crops.

We transcribed each grid visually and rechecked the printed figures at higher magnification. A second agent read the excerpts from issues 73, 83, 86, 87, 91, and 100, covering 244 numbers. The review caught one misread digit in [issue 83, page 4](https://www2.census.gov/prod2/popscan/p60-083.pdf#page=4). The Northeast share for all races is 63.8.

Titles and headings inside a crop retain their printed line order. Spanning headings use the first column in their span. Vertically centered words can sit between lines, so assigning their exact row requires judgment. Wrapped body labels are joined and decorative leaders omitted. Section labels and years remain outside the numeric targets. We retain printed signs, grouping spaces, and the text markers `(X)` and `(B)`. Headings specify percentages or units in thousands or billions. Numeric targets keep the printed scale.

The [tests](test_history35.py) check changes, shares, subtotals, and aggregate income. They preserve differences between printed values and arithmetic on rounded figures.

| Source | Printed figures | Calculation from other cells |
| --- | ---: | ---: |
| [Issue 79](https://www2.census.gov/prod2/popscan/p60-079.pdf), households | 64,374,000 | 64,375,000 |
| [Issue 84](https://www2.census.gov/prod2/popscan/p60-084.pdf), households | 66,676,000 | 66,675,000 |
| Issue 84, $1,000–$1,999 share | 6.0 | 6.1 |
| [Issue 91, page 8](https://www2.census.gov/prod2/popscan/p60-091.pdf#page=8), above the low-income level in thousands | 181,544 | 181,543 |

## Reproduce

From the repository root, run the offline tests with Python 3.13. Add `--prior dist/benchmarks` with the full earlier input archive to repeat the historical overlap checks.

```sh
python3.13 -IBS Tests/PublicFilings/history35/test_history35.py
```

The optional rebuild uses Poppler (tested with 26.12.0). Only the PDF download needs network access. The source checks verify PDF hashes and page rasters. The [builder](../archival/rebuild.py) verifies the PNGs, references, and dataset lock before moving the files into place. Keep all PDFs and rendered images outside Git.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history35.XXXXXXXX)
mkdir "$work/reports"
for issue in 073 078 079 081 083 084 085 086 087 089 091 096 099 100
do
  url="https://www2.census.gov/prod2/popscan/p60-$issue.pdf"
  curl --proto '=https' -fsSL "$url" -o "$work/reports/census$issue.pdf"
done
python3.13 -IBS Tests/PublicFilings/history35/test_history35.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history35-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `abd810ba3b1fdf15fc087453a1468335469804d7385ec73e976fba3dcb6e632b`.

## Public sources

| P-60 report | Published | PDF page |
| --- | ---: | ---: |
| [73. Occupation and Earnings of Family Heads in 1969, 1965, and 1959](https://www2.census.gov/prod2/popscan/p60-073.pdf#page=7) | 1970 | 7 |
| [78. Median Family Income Up in 1970](https://www2.census.gov/prod2/popscan/p60-078.pdf#page=1) | 1971 | 1 |
| [79. Household Income in 1970 and Selected Social and Economic Characteristics of Households](https://www2.census.gov/prod2/popscan/p60-079.pdf#page=1) | 1971 | 1 |
| [81. Characteristics of the Low-Income Population, 1970](https://www2.census.gov/prod2/popscan/p60-081.pdf#page=8) | 1971 | 8 |
| [83. Money Income in 1971 of Families and Persons in the United States (advance data)](https://www2.census.gov/prod2/popscan/p60-083.pdf#page=4) | 1972 | 4 |
| [84. Household Money Income in 1971 and Selected Social and Economic Characteristics of Households](https://www2.census.gov/prod2/popscan/p60-084.pdf#page=1) | 1972 | 1 |
| [85. Money Income in 1971 of Families and Persons in the United States](https://www2.census.gov/prod2/popscan/p60-085.pdf#page=7) | 1972 | 7 |
| [86. Characteristics of the Low-Income Population, 1971](https://www2.census.gov/prod2/popscan/p60-086.pdf#page=6) | 1972 | 6 |
| [87. Money Income in 1972 of Families and Persons in the United States (advance data)](https://www2.census.gov/prod2/popscan/p60-087.pdf#page=4) | 1973 | 4 |
| [89. Household Money Income in 1972 and Selected Social and Economic Characteristics of Households](https://www2.census.gov/prod2/popscan/p60-089.pdf#page=5) | 1973 | 5 |
| [91. Characteristics of the Low-Income Population, 1972](https://www2.census.gov/prod2/popscan/p60-091.pdf#page=8) | 1973 | 8 |
| [96. Household Money Income in 1973 and Selected Social and Economic Characteristics of Households](https://www2.census.gov/prod2/popscan/p60-096.pdf#page=5) | 1974 | 5 |
| [99. Money Income and Poverty Status of Families and Persons in the United States, 1974 (advance report)](https://www2.census.gov/prod2/popscan/p60-099.pdf#page=5) | 1975 | 5 |
| [100. Household Money Income in 1974 and Selected Social and Economic Characteristics of Households](https://www2.census.gov/prod2/popscan/p60-100.pdf#page=3) | 1975 | 3 |
