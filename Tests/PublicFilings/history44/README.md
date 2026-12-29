# Government paper scans, collection 44

Forty paper excerpts from **29 public reports** contain 1,034 numeric targets in 231 rows. Seventeen figures have minus signs. Each page contributes one crop. Eighteen reports contribute one page each, and eleven contribute two.

| Series | Reports | Crops | Figures | Content |
|---|---:|---:|---:|---|
| [NCHS, Series 11](https://www.cdc.gov/nchs/products/series/series11.htm) | 9 | 13 | 399 | Survey counts, measurements, rates, and differences |
| [Census, Current Population Reports P-25](https://www2.census.gov/library/publications/1975/demographics/) | 10 | 12 | 303 | Population by date and age, household estimates, and projections |
| [USGS, Water-Supply Papers 581–590](https://pubs.usgs.gov/wsp/0581/report.pdf) | 10 | 15 | 332 | Monthly streamflow statistics for different stations |

## How to interpret this sample

We chose these excerpts by looking at page images before recognition. We sought nonfinancial tables with legible figures and variation in ruling, column count, indentation, decimal precision, and headings. Twenty-six excerpts include column headings. Fourteen show only a body section, as a user might copy a few rows. Some retain only the left columns of a wider table. We retained speckles, broken rules, uneven printing, and tilt.

These are deliberately selected U.S. publications with two to nine numeric columns. Survey periods overlap, Census reports repeat formats, and the USGS volumes share one series design. Group results by report and show the three series separately. The sample offers little evidence about negative amounts, handwriting, photos, or complex accounting formats.

## Reading the references

The [manifest](history-test.json) gives a public PDF link and SHA-256 digest for every report, plus the page, raster geometry, crop, headings, cell grid, and image digest for every table. All pages are single one-bit scans at 300 or 400 ppi. Some Census PDFs also contain one-pixel inline stencils. Poppler renders the original MediaBox at 192 dpi. Only the crop goes to the reader.

We joined wrapped words, removed leader dots and superscript notes, added leading zeros to decimals, and kept percentages on the printed scale. Dates, age bands, and income brackets are labels. Asterisks, dashes, and `(NA)` remain text. Merged headings are anchored at the upper left. Section rows retain blank numeric positions.

The following key supplies context outside the 14 body crops. Column descriptions run left to right.

| Crop suffix | Measures |
|---|---|
| [pressure](https://www.cdc.gov/nchs/data/series/sr_11/sr11_005.pdf#page=14) | Women, mean blood pressure in mm Hg. Systolic then diastolic, white then Black adults within each pair |
| [severity](https://www.cdc.gov/nchs/data/series/sr_11/sr11_015.pdf#page=18) | Women with osteoarthritis in thousands. Overall, then mild and moderate/severe groups, each with a total and hand, foot, and combined sites |
| [near](https://www.cdc.gov/nchs/data/series/sr_11/sr11_025.pdf#page=18) | Near vision with usual correction, rates per 100. Actual and expected for men, then women |
| [medians](https://www2.census.gov/library/publications/1968/demographics/P25-385.pdf#page=7) | Median age in years. Total, male, female, white, and three unavailable cells for Black adults and children combined, males, and females |
| [pacific](https://www2.census.gov/library/publications/1975/demographics/P25-539.pdf#page=2) | July 1974 residents in thousands. Total, under 5, 5–17, 18–44, 45–64, 65+, 14+, 18+, 21+ |
| [south](https://www2.census.gov/library/publications/1975/demographics/P25-539.pdf#page=3) | July 1973 residents in thousands. Total and under 5 |
| [northeast](https://www2.census.gov/library/publications/1975/demographics/P25-544.pdf#page=5) | Households in 1974, 1973, 1970, and 1960, then change from 1970 to 1974 in number and percent |
| [early](https://www2.census.gov/library/publications/1975/demographics/P25-542.pdf#page=2), [annual](https://www2.census.gov/library/publications/1985/demographics/P25-964.pdf#page=2) | Population in thousands including armed forces overseas, resident population, and civilian population |
| [penobscot](https://pubs.usgs.gov/wsp/0581/report.pdf#page=26), [roanoke](https://pubs.usgs.gov/wsp/0582/report.pdf#page=23), [menominee](https://pubs.usgs.gov/wsp/0584/report.pdf#page=25) | Maximum, minimum, and mean discharge in cubic feet per second, discharge per square mile, and runoff in inches |
| [colorado](https://pubs.usgs.gov/wsp/0589/report.pdf#page=26), [soda](https://pubs.usgs.gov/wsp/0590/report.pdf#page=28) | Maximum, minimum, and mean discharge in cubic feet per second, then runoff in acre-feet |

## Verification

A second reader checked 34 crops independently from pixels. The other six have arithmetic checks for counts, rounded percentages, and signed differences. A magnified recheck resolved Canyon Creek's July minimum as 23.8. The short mark to the left of Roanoke's July minimum is treated as stray ink. The [July 31 observation](https://pubs.usgs.gov/wsp/0582/report.pdf#page=23) confirms 3,440, consistent with the annual minimum of 2,160. Figures stay as printed when totals differ through rounding. For example, California’s five age groups sum to 20,909 thousand against a printed total of 20,907 thousand.

The offline tests check pins, spans, source separation, target counts, numeric row signatures, and selected arithmetic. With `--prior dist/benchmarks` they also check 5,607 earlier image hashes and 5,096 reference grids.

## Rebuild

Run `python3.13 -IBS Tests/PublicFilings/history44/test_history44.py` from the project root for the offline checks. The [selection file](selection.txt) lists the report key, one-based PDF page, crop suffix, and left, top, right, and bottom edges at 64 dpi. To reproduce the images, use Python 3.13, curl, shasum, and Poppler (verified with 26.12.0). Only fetching the public PDFs requires a network connection.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history44.XXXXXXXX)
mkdir "$work/reports"
while read -r key rest
do
  test -f "$work/reports/$key.pdf" && continue
  case "$key" in
    sr*) url="https://www.cdc.gov/nchs/data/series/sr_11/sr11_${key#sr}.pdf" ;;
    c*) year=$(printf '%s' "$key" | cut -c2-5)
        number=$(printf '%s' "$key" | cut -c6-)
        url="https://www2.census.gov/library/publications/$year/demographics/P25-$number.pdf" ;;
    wsp*) url="https://pubs.usgs.gov/wsp/${key#wsp}/report.pdf" ;;
    *) exit 1 ;;
  esac
  curl --proto '=https' --proto-redir '=https' --retry 3 --retry-all-errors -fsSL "$url" -o "$work/reports/$key.pdf"
done < Tests/PublicFilings/history44/selection.txt
python3.13 -IBS Tests/PublicFilings/history44/test_history44.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history44-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `5bbd985533162b2c1d09f5c994ff760197c5d759d21f6e6281d1393e7bc6996d`.
