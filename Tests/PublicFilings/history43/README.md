# Government paper scans, collection 43

Twenty public reports contribute **602 numeric targets in 155 rows**, including 16 negatives. Sixteen reports come from the [National Center for Health Statistics, Series 10](https://www.cdc.gov/nchs/products/series/series10.htm). Four come from the Treasury's *Statistics of Income* series. Each report supplies one table or section.

## Selection and scope

Before recognition, we selected legible paper excerpts with two to seven numeric columns, including tiered headers, wrapped labels, a triangular distribution, and signed changes. We visually selected 11 titled crops, eight with column headings alone, and one region section without its column headings. We excluded a second four-column percentage distribution with an identical row of four 100s.

These documents share survey periods and typography. For example, 462.7 days per 100 children appears both in the school table and as a comparison value in a later report. Treat reports as groups and report the two series separately. This sample favors ruled tables and cannot establish performance on arbitrary photos or papers.

| PDF page | Figures | Excerpt |
|---|---:|---|
| [NCHS 36, p. 16](https://www.cdc.gov/nchs/data/series/sr_10/sr10_036.pdf#page=16) | 20 | Table G, region rows only. Injuries per 100 persons per year, July 1963 to June 1965. Columns are total, at work, home, moving motor vehicle, and other |
| [NCHS 37, p. 17](https://www.cdc.gov/nchs/data/series/sr_10/sr10_037.pdf#page=17) | 54 | Table 7, school days lost in thousands and per 100 children |
| [NCHS 39, p. 16](https://www.cdc.gov/nchs/data/series/sr_10/sr10_039acc.pdf#page=16) | 25 | Table E, medicine purchases by price, percent |
| [NCHS 40, p. 15](https://www.cdc.gov/nchs/data/series/sr_10/sr10_040acc.pdf#page=15) | 24 | Table J, days per person per year |
| [NCHS 41, p. 10](https://www.cdc.gov/nchs/data/series/sr_10/sr10_041acc.pdf#page=10) | 24 | Table C, health spending in dollars and shares |
| [NCHS 42, p. 10](https://www.cdc.gov/nchs/data/series/sr_10/sr10_042acc.pdf#page=10) | 15 | Table C, insurance coverage, percent |
| [NCHS 44, p. 10](https://www.cdc.gov/nchs/data/series/sr_10/sr10_044acc.pdf#page=10) | 12 | Table C, disability days per 100 people and percent changes |
| [NCHS 45, p. 10](https://www.cdc.gov/nchs/data/series/sr_10/sr10_045acc.pdf#page=10) | 22 | Table C, mobility aids in thousands and percentage breakdowns |
| [NCHS 46, p. 11](https://www.cdc.gov/nchs/data/series/sr_10/sr10_046.pdf#page=11) | 54 | Table C, visual impairments per 1,000 people |
| [NCHS 47, p. 14](https://www.cdc.gov/nchs/data/series/sr_10/sr10_047acc.pdf#page=14) | 30 | Table D, adjusted and unadjusted days per person per year |
| [NCHS 48, p. 8](https://www.cdc.gov/nchs/data/series/sr_10/sr10_048.pdf#page=8) | 28 | Table A, prevalence in thousands and rates per 1,000 |
| [NCHS 50, p. 10](https://www.cdc.gov/nchs/data/series/sr_10/sr10_050.pdf#page=10) | 56 | Table C, both sexes, hospital days per person hospitalized |
| [NCHS 51, p. 9](https://www.cdc.gov/nchs/data/series/sr_10/sr10_051acc.pdf#page=9) | 10 | Table B, chronic conditions per person |
| [NCHS 53, p. 12](https://www.cdc.gov/nchs/data/series/sr_10/sr10_053acc.pdf#page=12) | 20 | Table C, corrective lenses, cumulative percentages |
| [NCHS 55, p. 10](https://www.cdc.gov/nchs/data/series/sr_10/sr10_055.pdf#page=10) | 48 | Table C, visits and discharges per person or per 100 |
| [NCHS 59, p. 7](https://www.cdc.gov/nchs/data/series/sr_10/sr10_059.pdf#page=7) | 20 | Table A, smoking status by year and sex, percent |
| [1934 taxes, p. 10](https://www.irs.gov/pub/irs-soi/34soireppt1ar.pdf#page=10) | 32 | Returns, income in thousands of dollars, and shares |
| [1935 taxes, p. 10](https://www.irs.gov/pub/irs-soi/35soireppt1ar.pdf#page=10) | 20 | Exemptions in thousands of dollars and shares |
| [1937 taxes, p. 11](https://www.irs.gov/pub/irs-soi/37soireppt1ar.pdf#page=11) | 40 | Income and deductions in thousands of dollars and shares, left page |
| [1954 taxes, p. 13](https://www.irs.gov/pub/irs-soi/54inar.pdf#page=13) | 48 | Table A, returns, thousands of dollars, signed differences, and percent changes |

## Reference checks

All source pages contain one-bit 300 ppi scans. Seven NCHS pages store the raster in horizontal strips. The [manifest](history-test.json) records the total raster dimensions and strip count. Poppler renders each crop at 192 dpi without enhancement. Only the image goes to the reader.

Two independent visual readings agreed on the NCHS figures. We rechecked Treasury figures at higher resolution and tested totals and year-over-year changes. We preserved displayed values even where components differ from totals. For example, 1935 credits add to 12,995,794 thousand dollars against a printed subtotal of 12,995,793. In NCHS 41, expenses add to $452 against the printed $453.

We joined wrapped labels and removed leaders and superscript footnote marks. The first cell of each heading span holds its text. Decimals below one gain a leading zero. Percentage figures keep their printed scale, and asterisks and ellipses remain text. Overlap checks compare 5,447 earlier image hashes and 4,936 grids, including sources and numeric row signatures.

## Reproduce

Run `python3.13 -IBS Tests/PublicFilings/history43/test_history43.py` offline, adding `--prior dist/benchmarks` with the full earlier archive. [Selection](selection.txt) records the PDF key, one-based page, suffix, and left, top, right, and bottom edges at 64 dpi. Rebuilding requires Poppler. Only the download uses the network.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history43.XXXXXXXX)
mkdir "$work/reports"
while read -r key rest
do
  case "$key" in
    sr*) url="https://www.cdc.gov/nchs/data/series/sr_10/sr10_${key#sr}.pdf" ;;
    irs*) url="https://www.irs.gov/pub/irs-soi/${key#irs}.pdf" ;;
    *) exit 1 ;;
  esac
  curl --proto '=https' --proto-redir '=https' --retry 3 --retry-all-errors -fsSL "$url" -o "$work/reports/$key.pdf"
done < Tests/PublicFilings/history43/selection.txt
python3.13 -IBS Tests/PublicFilings/history43/test_history43.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history43-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `b78f60224c2b6d8e0d7fb74deecd17d9cb684c7ed0a1d1577bcdd71eea8d49fb`.
