# Government paper scans, collection 45

Sixteen previously unused public reports contribute one crop each. The 125 numeric rows hold **605 figures**, including 16 negatives.

| Series | Crops | Figures |
|---|---:|---:|
| [NCHS, Series 11](https://www.cdc.gov/nchs/products/series/series11.htm) | 8 | 328 |
| [Census, Current Population Reports P-25](https://www2.census.gov/library/publications/1968/demographics/) | 5 | 175 |
| [USGS, Water-Supply Papers](https://pubs.usgs.gov/wsp/0575/report.pdf) | 3 | 102 |

## Selection and checks

We selected readable paper excerpts before recognition, varying the ruling, indentation, number of numeric columns (2–10), precision, and heading depth. A two-column NCHS table shared two short numeric rows with an earlier sample. We replaced it with a height distribution from the same PDF. These series share survey periods and page designs with earlier collections. Report them separately. This sample favors legible U.S. government tables and gives limited evidence about photos or accounting formats.

Two agents independently read each crop from pixels and compared the numbers before the set was locked. The [manifest](history-test.json) records public PDF links and hashes, scan dimensions, crop hashes, and the reference grid. We joined wrapped labels, removed leaders and superscript notes, added leading zeros to decimals, and kept percentages on the printed scale. Dates and age bands are labels. Dashes remain text. Headings occupy the top left of each span.

Twelve crops include column headings. The other four retain the following order.

| Excerpt | Numeric columns, left to right |
|---|---|
| [Projection](https://www2.census.gov/library/publications/1968/demographics/P25-388.pdf#page=6) | July 1 U.S. population in thousands including overseas Armed Forces, projection series A through D |
| [Migration](https://www2.census.gov/library/publications/1975/demographics/P25-545.pdf#page=3) | Net growth, natural increase, births, deaths, and net civilian immigration per 1,000 |
| [Coronary disease](https://www.cdc.gov/nchs/data/series/sr_11/sr11_010.pdf#page=23) | Counts in thousands, then rates per 100. Each group gives both sexes, men, and women |
| [Vision](https://www.cdc.gov/nchs/data/series/sr_11/sr11_028.pdf#page=23) | Rates per 100 women. Trouble seeing with glasses, then two pairs of columns (saw a doctor, did not see a doctor) for the past year and earlier or unknown, then no trouble |

Checks cover arithmetic, signed differences, heading spans, and duplicate reports. Printed rounding stays intact. For example, Tacoma's monthly runoff adds to 372,900 acre-feet and the [printed year](https://pubs.usgs.gov/wsp/0572/report.pdf#page=28) reads 373,000. With `--prior dist/benchmarks` the tests also check 5,907 prior image hashes and 5,396 grids through collection 44.

## Reproduce

From the repository root, run `python3.13 -IBS Tests/PublicFilings/history45/test_history45.py` offline. To rebuild, use Python 3.13, curl, shasum, and Poppler (verified with 26.12.0). The [selection file](selection.txt) lists the report key, one-based PDF page, suffix, and left, top, right, and bottom edges at 64 dpi. Poppler renders at 192 dpi from one-bit scans at 300 or 400 ppi. Four NCHS scans use horizontal strips. Only the download uses the network.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history45.XXXXXXXX)
mkdir "$work/reports"
while read -r key rest
do
  case "$key" in
    sr*) url="https://www.cdc.gov/nchs/data/series/sr_11/sr11_${key#sr}.pdf" ;;
    c*) year=$(printf '%s' "$key" | cut -c2-5)
        number=$(printf '%s' "$key" | cut -c6-)
        url="https://www2.census.gov/library/publications/$year/demographics/P25-$number.pdf" ;;
    wsp*) url="https://pubs.usgs.gov/wsp/${key#wsp}/report.pdf" ;;
    *) exit 1 ;;
  esac
  curl --proto '=https' --proto-redir '=https' --retry 3 --retry-all-errors -fsSL "$url" -o "$work/reports/$key.pdf"
done < Tests/PublicFilings/history45/selection.txt
python3.13 -IBS Tests/PublicFilings/history45/test_history45.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history45-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `e63f2c1435aa41bc806c837919b328b66a1e8c634cd15efc988182e178a6eaa3`.
