# Canadian paper scans, collection 43

The [20 reference grids](scans-test.json) cover **371 amounts in 166 numeric rows** from five public reports and 17 distinct scanned pages. They include 23 negatives and 16 printed dashes. Group results by report. Three pages supply two disjoint schedules each, and some values recur across statements.

| Original McGill scan | PDF pages | Printed periods and units |
|---|---|---|
| [Conference Board of Canada](https://archive.org/download/McGillLibrary-634176-32899/634176.pdf) | 17 twice, 18 | May 31, 1994–1992. Thousands of Canadian dollars |
| [International Thomson Organisation](https://archive.org/download/McGillLibrary-634814-40330/634814.pdf) | 28 twice, 29, 30, 33 | December 31, 1980 and 1979. Millions of pounds sterling |
| [John Labatt](https://archive.org/download/McGillLibrary-635802-40978/635802.pdf) | 45 twice, 46, 47 | April 30, 1994 and 1993. Millions |
| [Versatile](https://archive.org/download/McGillLibrary-634245-50864/634245.pdf) | 32–35 | December 31, 1981 and 1980. Thousands of dollars |
| [Canada Cement Lafarge](https://archive.org/download/McGillLibrary-637701-29087/637701.pdf) | 25, 26, 28, 29 | December 31, 1981 and 1980, plus 1979 except for assets. Thousands of Canadian dollars |

## Selection

We revisited the three-year comparison and unused candidates in [collection 42](../scans42/order.txt) lines 4, 11, and 12. The [candidate list](order.txt) continues with [collection 38](../scans38/order.txt) lines 35, 36, 50, 111, and 153, and [collection 39](../scans39/order.txt) lines 9, 61, and 69. The [plan](selection.md) raised the size limit to 40 MB. We kept candidates 1, 3, 5, 9, and 10. We had seen the Conference Board page while screening collection 42. Its three comparative schedules had never entered a benchmark. A separate interest note from Thomson supplied the twentieth grid.

- [Westmin](https://archive.org/download/McGillLibrary-633145-51629/633145.pdf) disclosed an indirect Brascan controlling interest. [Hudson Bay Mining](https://archive.org/download/McGillLibrary-631221-39254/631221.pdf) consolidated Francana Oil & Gas. We skipped it for a possible link to [Francana Development](https://archive.org/details/McGillLibrary-635640-37810), which we could not confirm
- [VIA Rail](https://archive.org/metadata/McGillLibrary-634258-50900) and the [Royal Trust report](https://archive.org/metadata/McGillLibrary-638528-46504) exceeded 40 MB
- [Rogers](https://about.rogers.com/our-story/) acquired both Maclean Hunter and Canadian Cablesystems. The [United Grain Growers catalogue](https://archive.org/details/McGillLibrary-634011-50666) records an acquisition by Saskatchewan Wheat Pool. Both links involve earlier issuers

We retained Labatt because Brascan [sold its minority stake in 1993](https://www.upi.com/amp/Archives/1993/02/12/Labatts-top-stockholder-bows-out-opening-up-possible-Anheuser-Busch-merger/1414729493200/), before the 1994 reporting year. The comparative column covers part of that earlier ownership period. The affiliation screen cannot exclude every historical relationship. The sample favors legible English schedules with printed totals and spans only three distinct report years.

## Reading and verification

Numbers keep their printed scales. The Conference Board’s common unit heading sits outside the separate schedules. The Thomson interest note and tighter Versatile crops also omit the scale. The Board’s revenue grid has a separate note column. Versatile separates section and detail labels. Wrapped captions occupy one cell. Spanning headings start in their first column. Only the arithmetic checks count dashes as zero.

One reader transcribed the grids from unenhanced 160 dpi crops, then re-entered the numeric columns from separate 200 dpi renders in reverse schedule order. Both passes agreed on all 387 entries, including signs, decimal places, and dashes. Existing archive search text helped locate schedules. No new OCR or LocalTable output informed the grids.

The [tests](test_scans43.py) include 97 arithmetic checks. Every source matched the archive file digest. Each selected page contains a single 200 ppi scan without searchable text. The [overlap checks](../archival/check_scans.py) found no matches against 5,447 earlier images and 4,936 structured references.

## Reproduce

Save the five PDFs above under their six-digit filenames in `dist/scans43-reports`. [McGill also serves the originals](https://digital.library.mcgill.ca/images/hrcorpreports/pdfs/6/634176.pdf). From the repository root, use Python 3.13, Poppler 26.12.0, and a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans43/test_scans43.py --sources dist/scans43-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans43-test --sources dist/scans43-reports --work dist/scans43-test
  (cd dist/scans43-test && shasum -a 256 -c LOCK.sha256)
)
```

Omit `--sources` for manifest-only tests. Add `--prior dist/benchmarks` with the full earlier archive. Two builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `252a74a16c41b089574d5c8dcbe84f72b3f55f82af17e288795685193d793e87`.
