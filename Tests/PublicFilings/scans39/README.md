# Historical Canadian paper scans, collection 39

The [reference grids](scans-test.json) cover **490 amounts in 235 rows** across 32 scanned pages from [McGill University’s Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports). The 11 companies are new to this benchmark. Their reports date from 1943 to 1988.

**Group results by company.** Ten reports contribute three different schedules each, and SHL Systemhouse contributes two. Layouts and figures can recur within a report. This sample covers fewer issuers than the previous collection and favors upright, legible English-language excerpts with printed subtotals. Only 11 amounts are negative.

## Selection

We aimed for two pages each from 16 companies. The [first plan](selection.md) yielded seven. Many candidates were related to earlier issuers or printed only one year of figures. The [reserve plan](reserve.md) added three companies and the [final extension](alternates.md) added one. We fixed each list before transcribing its cases. The final list specifically targeted other editions for companies screened out on size, language, or page coverage. Following the extension rule, we took one more comparative schedule from each of the first ten qualifying reports to reach 32 pages.

The table gives one screening reason per candidate, numbered consecutively across the [original list](order.txt) (1–191), [reserve](reserve.txt) (192–312), and [alternate editions](alternates.txt) (313–324). Manifest indices start at zero.

| Outcome | Reports | Candidate numbers |
| --- | ---: | --- |
| Selected for transcription | 11 | 1, 20, 22, 62, 99, 107, 166, 202, 213, 276, 316 |
| Original PDF exceeded 22 MB | 30 | 9, 26, 58, 61, 69, 93, 113, 192, 200, 212, 225, 229, 237, 238, 242, 244, 253, 257–261, 266, 274, 286, 320–324 |
| Could not identify two English-language schedules in a French report | 14 | 2, 4, 5, 31, 32, 38, 40, 53, 106, 203, 232, 256, 315, 317 |
| Agency, association, exchange, foundation, or fund series outside the sample | 19 | 7, 13, 18, 19, 46, 100, 121, 122, 193, 196, 197, 204, 230, 235, 236, 280, 283, 288, 295 |
| Could not identify two eligible comparative schedules on different pages | 18 | 44, 47, 126, 130, 131, 139, 140, 150, 152, 159, 171–173, 184–186, 190, 299 |
| Earlier issuer, name variant, possible affiliate, predecessor, or successor | 232 | 3, 6, 8, 10–12, 14–17, 21, 23–25, 27–30, 33–37, 39, 41–43, 45, 48–52, 54–57, 59, 60, 63–68, 70–92, 94–98, 101–105, 108–112, 114–120, 123–125, 127–129, 132–138, 141–149, 151, 153–158, 160–165, 167–170, 174–183, 187–189, 191, 194, 195, 198, 199, 201, 205–211, 214–224, 226–228, 231, 233, 234, 239–241, 243, 245–252, 254, 255, 262–265, 267–273, 275, 277–279, 281, 282, 284, 285, 287, 289–294, 296–298, 300–314, 318, 319 |

We checked catalogue histories, printed company names, group structure, and apparent historical links. For example, [XL Food Systems](https://archive.org/details/McGillLibrary-631175-51965) was a later name of L.K. Resources. [Agropur](https://archive.org/download/McGillLibrary-631873-24139/631873.pdf#page=24) reported an investment in Coopérative Fédérée. [Prenor](https://digital.library.mcgill.ca/images/hrcorpreports/pdfs/6/639613.pdf#page=2) included Canadian Provident companies. We excluded XL Food Systems, Agropur, and Canadian Provident Group and retained L.K. Resources.

We treated possible ownership links conservatively. A commercial relationship or a joint venture alone did not establish common ownership. For example, [GSW and Canadian General Electric](https://archive.org/download/McGillLibrary-635303-38605/635303.pdf#page=14) both invested in Camco. No separate Camco schedule is included. This screen cannot rule out every historical link.

## Reading the grids

- The figures keep the printed scales, including thousands and Agnew-Surpass’s cents. The Rio Algom and GSW liabilities pages continue balance sheets without repeating the scale
- L.K. Resources has a catalogue year of 1983. All three printed statements compare September 1984 with September 1983. Desjardins prints 1980 before 1981
- Gunnar staggers current balances and subtotals across columns. The rightmost column contains the comparisons for 1956. Its income statement compares the full year 1957 with ten months in 1956
- SHL Systemhouse shows five amount columns. Its 1985 heading spans continuing operations, a gain on discontinued operations, and their total
- Wrapped labels occupy one cell. Spanning captions start in their first column. The grids omit decorative leaders and preserve blanks separately from the 19 dash placeholders. Blanks and dashes count as zero only in arithmetic checks

## Verification

Two agents independently read all 490 amounts from the scans and agreed on signs, decimals, and positions. Existing archive search text helped locate schedules. We used no new OCR or LocalTable output for selection or transcription. The [tests](test_scans39.py) include 150 arithmetic checks across all 32 tables, including the debenture detail in Gunnar and the 1985 totals in SHL Systemhouse.

The [historical checks](../archival/check_scans.py) compared against 5,210 earlier images and 4,699 structured cases. No image hash or source URL matched. No equal-length sequence matched over 80% of nonzero values in order, and no grid shared two distinct rows with multiple nonzero magnitudes.

Each source PDF matched its archive file metadata. Each selected page contains one 200 ppi scan and no extractable text. Poppler rendered unenhanced crops at 160 dpi. Two builds produced identical files.

## Reproduce

From the repository root, use Python 3.13 and Poppler 26.12.0. Download the [11 PDFs](#source-pdfs) under their six-digit filenames into `dist/scans39-reports/` (137 MB). McGill also hosts the original PDFs, e.g., [639200.pdf](https://digital.library.mcgill.ca/images/hrcorpreports/pdfs/6/639200.pdf).

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans39/test_scans39.py --sources dist/scans39-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans39-test --sources dist/scans39-reports --work dist/scans39-test
  (cd dist/scans39-test && shasum -a 256 -c LOCK.sha256)
)
```

Omit `--sources` from the test command to run without PDFs. Add `--prior dist/benchmarks` with the earlier input archive. The expected SHA-256 digest of `LOCK.sha256` is `53c739f3ab76245c4704b05a4e0f16fff25abc6f1d70ed9fffb594aa97e17660`.

## Source PDFs

Page numbers start at the first page of each PDF and follow manifest order.

| Report | Archive year | Pages |
| --- | ---: | --- |
| [Rio Algom Limited](https://archive.org/download/McGillLibrary-639200-45845/639200.pdf) | 1985 | 19, 20, 21 |
| [L.K. Resources Ltd.](https://archive.org/download/McGillLibrary-639934-41143/639934.pdf) | 1983 | 16, 17, 14 |
| [Circo Craft Co. Inc.](https://archive.org/download/McGillLibrary-638879-32650/638879.pdf) | 1988 | 18, 19, 20 |
| [Cara Operations Limited](https://archive.org/download/McGillLibrary-636265-32275/636265.pdf) | 1983 | 22, 23, 20 |
| [Echo Bay Mines Ltd.](https://archive.org/download/McGillLibrary-633833-35360/633833.pdf) | 1984 | 30, 29, 31 |
| [Gunnar Mines Limited](https://archive.org/download/McGillLibrary-635248-38749/635248.pdf) | 1957 | 13, 10, 11 |
| [Agnew-Surpass Shoe Stores, Limited](https://archive.org/download/McGillLibrary-631850-24028/631850.pdf) | 1943 | 8, 6, 7 |
| [La Caisse centrale Desjardins du Québec](https://archive.org/download/McGillLibrary-631081-28691/631081.pdf) | 1981 | 12, 15, 14 |
| [Canadian Tire Corporation, Limited](https://archive.org/download/McGillLibrary-638472-31795/638472.pdf) | 1979 | 6, 7, 8 |
| [GSW Inc.](https://archive.org/download/McGillLibrary-635303-38605/635303.pdf) | 1981 | 10, 11, 9 |
| [SHL Systemhouse Inc.](https://archive.org/download/McGillLibrary-632965-49219/632965.pdf) | 1987 | 29, 28 |
