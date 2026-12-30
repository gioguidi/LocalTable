# Government paper scans, collection 48

Eight previously unused U.S. reports contribute **318 printed figures in 78 numeric rows**, including 23 negatives. Seven crops contain the full table grid. The Census crop covers the total resident population section.

| Source | Tables | Figures |
|---|---|---:|
| National Center for Health Statistics | [Hearing levels](https://www.cdc.gov/nchs/data/series/sr_11/sr11_011acc.pdf#page=20), [glucose](https://www.cdc.gov/nchs/data/series/sr_11/sr11_021acc.pdf#page=15), [teeth](https://www.cdc.gov/nchs/data/series/sr_11/sr11_023.pdf#page=22), [hematocrit](https://www.cdc.gov/nchs/data/series/sr_11/sr11_024acc.pdf#page=15), [regional hearing differences](https://www.cdc.gov/nchs/data/series/sr_11/sr11_026acc.pdf#page=12) | 170 |
| Census Bureau | [Population change](https://www2.census.gov/library/publications/1968/demographics/P25-392.pdf#page=4) | 36 |
| Geological Survey | [Castor River](https://pubs.usgs.gov/wsp/0567/report.pdf#page=27), [Brazos River](https://pubs.usgs.gov/wsp/0568/report.pdf#page=27) | 112 |

We selected readable tables before recognition, varying print density, signs, section labels, and heading depth. The reports share layouts with earlier collections. Five come from one health statistics series. The sample gives little evidence about photographs or unruled financial statements.

Two agents independently transcribed the figures from pixels and agreed on all 318. Checks cover rounded population changes, dental totals, missing values, and monthly river discharge. We kept figures as printed, including the Brazos annual runoff of 1,100,000 acre-feet. The monthly figures sum to 1,099,610.

The [manifest](history-test.json) anchors each spanning heading at its top left. We joined wrapped labels, omitted leaders and superscript notes, added leading zeros to decimals, and kept percentages on the printed scale. Frequency, age, and parity in the first column are labels. Dashes remain text. The [selection file](selection.txt) gives the report key, one-based PDF page, case suffix, and left, top, right, and bottom edges at 64 dpi. Poppler renders the original one-bit scans at 192 dpi.

## Reproduce

Run `python3.13 -IBS Tests/PublicFilings/history48/test_history48.py` offline. With earlier inputs available, add `--prior dist/benchmarks` to check 6,099 image hashes and 5,588 grids through collection 47.

To rebuild from the repository root, use Python 3.13, curl, shasum, and Poppler (tested with 26.12.0). Only the PDF downloads use the network.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history48.XXXXXXXX)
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
done < Tests/PublicFilings/history48/selection.txt
python3.13 -IBS Tests/PublicFilings/history48/test_history48.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history48-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `93092876e24a84a14dc636377303945e68cfc4756a03e253fabb9ada5934edf7`.
