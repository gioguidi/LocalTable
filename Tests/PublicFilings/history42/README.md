# Ruled historical tables, collection 42

Seven paper scans from two U.S. agencies contain **311 figures in 64 numeric rows**. We chose the excerpts by visual inspection before running recognition, one per report, requiring visible vertical column rules, a ruled header, and legible printed values. We included two to ten numeric columns, headings that span several columns, dotted leaders, decimals, and integer counts. Each PDF page contains one full-page, one-bit scan at 400 ppi (USGS) or 300 ppi (BLS). We rendered crops at 192 dpi without enhancement.

| PDF page | Figures | Excerpt and units |
|---|---:|---|
| [USGS 170, p. 20](https://pubs.usgs.gov/wsp/0170/report.pdf#page=20) | 45 | Escanaba discharge and runoff, April to December 1905 |
| [USGS 609, p. 17](https://pubs.usgs.gov/wsp/0609/report.pdf#page=17) | 52 | Glenwood Springs discharge and acre-feet, including the year ending September 1925 |
| [USGS 334, p. 20](https://pubs.usgs.gov/wsp/0334/report.pdf#page=20) | 60 | Table 3, Ohio stations 1 to 10, daily and total rainfall in inches |
| [USGS 85, p. 200](https://pubs.usgs.gov/wsp/0085/report.pdf#page=200) | 36 | Spokane discharge, acre-feet, and runoff, January to June 1902 |
| [BLS 565, p. 14](https://fraser.stlouisfed.org/files/docs/publications/bls/bls_0565_1932.pdf#page=14) | 36 | Table 3, city counts, park acreage, and percentage increases |
| [BLS 560, p. 10](https://fraser.stlouisfed.org/files/docs/publications/bls/bls_0560_1932.pdf#page=10) | 60 | Table 2, Alabama through Idaho, counts, hours, and dollar earnings |
| [BLS 567, p. 3](https://fraser.stlouisfed.org/files/docs/publications/bls/bls_0567_1932.pdf#page=3) | 22 | Table 1, plants and workers by department, including totals |

Two independent visual readings covered the numbers. The daily series above the Glenwood crop confirms the December maximum of 995. We preserved two discrepancies. Monthly volumes add to 1,773,200 acre-feet against a rounded annual 1,770,000. The park groups add to 279,252.46 acres against a printed 279,257.79, an unexplained difference of 5.33 acres.

The [reference grid](history-test.json) anchors each header span at its upper left, joins wrapped headings, strips leaders and rainfall footnote letters, and adds a leading zero to decimals below one. Station IDs, station names, and the standalone 1902 heading are labels. Percentage figures keep their printed scale. Only the image goes to the reader.

The overlap checks cover 5,408 earlier images and 4,897 earlier grids. These seven deliberately selected reports have no negative amounts, three share similar river layouts, and none provides a matched unruled control. Treat comparisons as descriptive and group by report and publisher.

## Reproduce

Run `python3.13 -IBS Tests/PublicFilings/history42/test_history42.py` offline, adding `--prior dist/benchmarks` with the full earlier archive. [Selection](selection.txt) records the PDF key, one-based page, suffix, and left, top, right, and bottom edges at 64 dpi. Rebuilding requires Poppler. Only the download uses the network.

```sh
(
set -eu
mkdir -p dist
work=$(mktemp -d dist/history42.XXXXXXXX)
mkdir "$work/reports"
while read -r key rest
do
  case "$key" in
    wsp*) url="https://pubs.usgs.gov/wsp/${key#wsp}/report.pdf" ;;
    bls*) url="https://fraser.stlouisfed.org/files/docs/publications/bls/bls_${key#bls}.pdf" ;;
    *) exit 1 ;;
  esac
  curl --proto '=https' --proto-redir '=https' -fsSL "$url" -o "$work/reports/$key.pdf"
done < Tests/PublicFilings/history42/selection.txt
python3.13 -IBS Tests/PublicFilings/history42/test_history42.py --sources "$work/reports"
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set history42-test \
  --sources "$work/reports" --work "$work/history-test"
(cd "$work/history-test" && shasum -a 256 -c LOCK.sha256)
printf 'Verified %s/history-test\n' "$work"
)
```

The SHA-256 digest of `LOCK.sha256` is `691621e3268dfa2e33932ea11c3763aae0d19e11321cf3aac9f504255a94e517`.
