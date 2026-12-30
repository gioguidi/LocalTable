# Government paper scans, collection 46

Eight new public reports contribute **275 figures in 65 rows**, including four negatives. Each crop contains the full grid with two or three heading rows and two to six numeric columns.

| Source | Tables | Figures |
|---|---|---:|
| National Center for Health Statistics | [Ear conditions](https://www.cdc.gov/nchs/data/series/sr_11/sr11_032.pdf#page=13), [periodontal index](https://www.cdc.gov/nchs/data/series/sr_11/sr11_033.pdf#page=17), [blood pressure](https://www.cdc.gov/nchs/data/series/sr_11/sr11_034.pdf#page=11), [parity](https://www.cdc.gov/nchs/data/series/sr_11/sr11_038.pdf#page=12) | 124 |
| Census Bureau | [Household projections in thousands](https://www2.census.gov/library/publications/1968/demographics/P25-394.pdf#page=4), [state estimates](https://www2.census.gov/library/publications/1975/demographics/P25-548.pdf#page=5) | 96 |
| Geological Survey | Monthly discharge at [High Point](https://pubs.usgs.gov/wsp/0562/report.pdf#page=27) and [Clarksburg](https://pubs.usgs.gov/wsp/0563/report.pdf#page=29) | 55 |

We chose readable, ruled tables before recognition. The series share layouts with earlier collections. These scans offer limited evidence about unruled pages, photographs, or financial statements. Two agents independently read the figures from the scans. Checks cover differences, totals, rounding, and discharge per square mile. The periodontal table prints 499 for both sexes despite subgroup counts of 225 and 244. The reference keeps all three as printed.

The [manifest](history-test.json) uses the top left cell for spanning headings. Wrapped labels are joined, leaders and superscript notes omitted, and leading decimal zeros restored. Year and age labels stay in the first column. Percentages retain the printed scale. The [selection file](selection.txt) gives the report key, one-based PDF page, case suffix, and left, top, right, and bottom edges at 64 dpi. Poppler renders the original one-bit scans at 192 dpi.

## Reproduce

Run `python3.13 -IBS Tests/PublicFilings/history46/test_history46.py` offline. With earlier inputs available, add `--prior dist/benchmarks` to check 6,003 image hashes and 5,492 grids through collection 45.

To rebuild from the repository root, use Python 3.13, curl, shasum, and Poppler (tested with 26.12.0). Only the PDF downloads use the network.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history46.XXXXXXXX)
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
done < Tests/PublicFilings/history46/selection.txt
python3.13 -IBS Tests/PublicFilings/history46/test_history46.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history46-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `5f1ab772c3ed57515787bf098e263d29d83104cebf5c50195622e40aac2c0e17`.
