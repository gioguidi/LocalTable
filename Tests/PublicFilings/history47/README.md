# Government paper scans, collection 47

Eight previously unused U.S. reports contribute **279 figures in 74 numeric rows**, including three negatives. Six crops contain the full table grid. The other two isolate a five-year block and the men's deciles.

| Source | Tables | Figures |
|---|---|---:|
| Census Bureau | [Fertility, 1980–84](https://www2.census.gov/library/publications/1985/demographics/P25-971.pdf#page=7), [household growth](https://www2.census.gov/library/publications/1985/demographics/P25-974.pdf#page=2), [county growth](https://www2.census.gov/library/publications/1985/demographics/P25-976.pdf#page=16) | 59 |
| National Center for Health Statistics | [Hearing](https://www.cdc.gov/nchs/data/series/sr_11/sr11_031acc.pdf#page=14), [age distribution](https://www.cdc.gov/nchs/data/series/sr_11/sr11_019.pdf#page=13), [cholesterol deciles](https://www.cdc.gov/nchs/data/series/sr_11/sr11_022.pdf#page=18) | 134 |
| Geological Survey | [Menominee River](https://pubs.usgs.gov/wsp/0564/report.pdf#page=18), [St. Mary Canal](https://pubs.usgs.gov/wsp/0565/report.pdf#page=21) | 86 |

We selected readable tables before recognition, varying print density, visible titles, ruling, and heading depth. The series share layouts with earlier collections. Two grids alone contain 137 figures. This sample offers limited evidence about photographs or unruled financial statements.

Two agents independently transcribed the figures from pixels. Checks cover counts, percentages, signed changes, decile order, and discharge totals. The canal's monthly figures sum to 94,410 acre-feet. We kept the printed total of 94,400.

The [manifest](history-test.json) anchors each spanning heading at its top left. We joined wrapped labels, omitted leaders and superscript notes, added leading zeros to decimals, and kept percentages on the printed scale. Years, age groups, and deciles in the first column are labels. Asterisks and dashes remain text. The [selection file](selection.txt) gives the report key, one-based PDF page, case suffix, and left, top, right, and bottom edges at 64 dpi. Poppler renders the original one-bit scans at 192 dpi.

## Reproduce

Run `python3.13 -IBS Tests/PublicFilings/history47/test_history47.py` offline. With earlier inputs available, add `--prior dist/benchmarks` to check 6,051 image hashes and 5,540 grids through collection 46.

To rebuild from the repository root, use Python 3.13, curl, shasum, and Poppler (tested with 26.12.0). Only the PDF downloads use the network.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history47.XXXXXXXX)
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
done < Tests/PublicFilings/history47/selection.txt
python3.13 -IBS Tests/PublicFilings/history47/test_history47.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history47-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `25f18ad0f2bdf20d21bd7ea37bb0a761d052a016d17bffcc9943b1dea61f93c1`.
