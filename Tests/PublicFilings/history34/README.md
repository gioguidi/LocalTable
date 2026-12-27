# Historical Census scans, collection 34

These 28 excerpts from 19 [U.S. Census Bureau P-60 reports](https://www2.census.gov/prod2/popscan/) span 1948–1970. They contain 979 printed numbers across 286 rows, with 23 negative values and 55 amounts with printed dollar signs. The tables cover household counts, incomes, poverty, and sampling uncertainty. Some headings use the historical terminology of the reports.

## Scope and selection

We screened every third issue from 3 through 72, then issues 4, 7, 10, 13, 16, 19, 22, 25, and 28. We chose legible upright grids with at least three numeric rows and six numbers, one label column, and one to six numeric columns. We kept at most two separate pages per report. The selection favors complete small tables and coherent sections over dense foldouts, uncertain footnotes, or competing grids. Repeated layouts across years mean 28 excerpts from one publisher offer fewer than 28 independent layout examples. This sample measures cropped printed tables.

[selection.txt](selection.txt) fixes the choices made before transcription. Each row gives the issue, one-based PDF page, case suffix, and left, top, right, and bottom edges in a 64 dpi preview. The [manifest](history-test.json) uses the same bounds at 192 dpi as left, top, width, and height. The scan field records original raster width and height in pixels and effective horizontal and vertical resolution in ppi. All 28 pages have one full-page, one-bit scan. Poppler cropped the visible page without deskewing, filtering, or adding noise.

Five crops isolate a panel under a page-wide caption. P-60 issues 36 and 63 use the right panel and issue 42 uses the left. Other excerpts end at a row or section boundary, including the first seven income bands in issue 18, the men's panel in issue 30, and the 1965–1956 rows in issue 51.

## Reference checks

- We transcribed the crops visually and rechecked the figures at higher magnification. A second agent compared all 28 images with the transcription. Selection, transcription, and corrections preceded any LocalTable test on these images
- Seven pages have searchable text. We used the archive text to help locate tables and cross-check digit strings. Two values in [issue 45](https://www2.census.gov/prod2/popscan/p60-045.pdf) were absent from the searchable tokens. The printed 8,833 on PDF page 3 and 15.9 on page 6 are preserved
- Captions, unit lines, and column headings inside each crop stay in printed line order. Shared headings occupy the first column of their span. Vertically centered words can sit between lines, especially in issues 9, 12, 30, and 48. Their exact header row is a transcription choice. Section rows remain in the body. Wrapped body labels are joined, decorative leaders are omitted, and numbers in labels or headings are outside the amount targets
- Signs and currency marks are explicit. Percent units and thousands in headings leave the body's values at the printed scale. Ratios in issue 51 gain a leading zero for numeric scoring (e.g., `.55` becomes `0.55`). Dashes, ellipses, and `(X)` stay text
- The [tests](test_history34.py) check signed changes, ratios, totals, and rounding. In [issue 72, page 1](https://www2.census.gov/prod2/popscan/p60-072.pdf#page=1), the rows sum to 62,873,000 households and 99.9 points. The printed totals remain 62,874,000 and 100.0

We screened all 4,490 earlier input hashes and 3,979 available reference grids through 2.10. No source URL or crop digest matched. No equal-length sequence of nonzero values agreed at more than 80% of positions, and no pair shared two distinct rows of multiple nonzero magnitudes. These screens cannot detect every similarity.

## Reproduce

Run from the repository root with Python 3.13. The offline checks use tracked files only. Add `--prior dist/benchmarks` with the full earlier input archive to repeat the historical overlap checks.

```sh
python3.13 -IBS Tests/PublicFilings/history34/test_history34.py
```

The optional rebuild needs Poppler (tested with 26.12.0). Only the download step uses the network. The source checks verify PDF hashes and page rasters. The [builder](../archival/rebuild.py) verifies the PNGs and grids before moving them to the destination. Leave PDFs and crops outside Git.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history34.XXXXXXXX)
mkdir "$work/reports"
for issue in 003 007 009 012 015 018 019 024 027 030 036 042 045 048 051 054 057 063 072
do
  url="https://www2.census.gov/prod2/popscan/p60-$issue.pdf"
  if [ "$issue" = 009 ]; then
    url="https://www2.census.gov/library/publications/1952/demographics/p60-09.pdf"
  fi
  curl --proto '=https' -fsSL "$url" -o "$work/reports/census$issue.pdf"
done
python3.13 -IBS Tests/PublicFilings/history34/test_history34.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history34-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `b5d0e8cd7a5ae419b0396a623ae07905d9993a95fed6b4eb22f6500104476a1d`.

## Public sources

| P-60 report | Published | PDF pages |
| --- | ---: | --- |
| [3. Income of the Nonfarm Population, 1946](https://www2.census.gov/prod2/popscan/p60-003.pdf) | 1948 | 9 |
| [7. Income of Families and Persons in the United States, 1949](https://www2.census.gov/prod2/popscan/p60-007.pdf) | 1951 | 4, 5 |
| [9. Income of Families and Persons in the United States, 1950](https://www2.census.gov/library/publications/1952/demographics/p60-09.pdf) | 1952 | 1, 4 |
| [12. Family Income in the United States, 1951](https://www2.census.gov/prod2/popscan/p60-012.pdf) | 1953 | 2 |
| [15. Family Income in the United States, 1952](https://www2.census.gov/prod2/popscan/p60-015.pdf) | 1954 | 2 |
| [18. Family Income Equals 1953 Level, Up 7 Percent Over 1952](https://www2.census.gov/prod2/popscan/p60-018.pdf) | 1955 | 2 |
| [19. Income of Persons in the United States, 1954](https://www2.census.gov/prod2/popscan/p60-019.pdf) | 1955 | 4 |
| [24. Family Income in the United States, 1955](https://www2.census.gov/prod2/popscan/p60-024.pdf) | 1957 | 6 |
| [27. Income of Families and Persons in the United States, 1956](https://www2.census.gov/prod2/popscan/p60-027.pdf) | 1958 | 3, 7 |
| [30. Income of Families and Persons in the United States, 1957](https://www2.census.gov/prod2/popscan/p60-030.pdf) | 1958 | 5 |
| [36. Average Income of Families Up Slightly in 1960](https://www2.census.gov/prod2/popscan/p60-036.pdf) | 1961 | 3 |
| [42. Income of Families and Persons at Record High in 1963](https://www2.census.gov/prod2/popscan/p60-042.pdf) | 1964 | 3, 4 |
| [45. Low-Income Families and Unrelated Individuals in the United States, 1963](https://www2.census.gov/prod2/popscan/p60-045.pdf) | 1965 | 3, 6 |
| [48. Income in 1964 of Families and Unrelated Individuals by Metropolitan-Nonmetropolitan Residence](https://www2.census.gov/prod2/popscan/p60-048.pdf) | 1966 | 4, 10 |
| [51. Income in 1965 of Families and Persons in the United States](https://www2.census.gov/prod2/popscan/p60-051.pdf) | 1967 | 5, 7 |
| [54. The Extent of Poverty in the United States, 1959 to 1966](https://www2.census.gov/prod2/popscan/p60-054.pdf) | 1968 | 4, 12 |
| [57. Household Income in 1967 by Selected Characteristics of the Head](https://www2.census.gov/prod2/popscan/p60-057.pdf) | 1968 | 1 |
| [63. Average Family Income Up 8 Percent in 1968](https://www2.census.gov/prod2/popscan/p60-063.pdf) | 1969 | 3, 5 |
| [72. Household Income in 1969 and Selected Social and Economic Characteristics of Households](https://www2.census.gov/prod2/popscan/p60-072.pdf) | 1970 | 1 |
