# Historical bank scans, collection 34

These [28 excerpts](banks-test.json) cover 14 annual reports from all 12 Federal Reserve districts. They contain **447 printed numeric targets** across 187 rows of amounts, including 15 negatives. The [Federal Reserve Bank of St. Louis archive](https://fraser.stlouisfed.org/) provides the original scans. The reports date from 1926 to 1961.

| Subject | Excerpts |
| --- | ---: |
| Income, earnings, and expenses | 12 |
| Assets and liabilities | 12 |
| Operating volumes | 2 |
| Securities holdings and member bank statistics | 2 |

## What this sample measures

Use this group to test reading **printed financial tables at fixed positions**. It includes faded print, fine ruling, wrapped labels, colored backgrounds, section breaks, and signed changes. Twenty-three excerpts have two numeric columns, three have three, and two have five. All but one have multiple header rows. Only three excerpts contain negative numbers.

Compare the same images across versions and group uncertainty by district. The banks use similar terminology and some share formats. This is a small, deliberately chosen sample of upright English-language excerpts. It cannot establish typical performance on full pages, phone photos, handwriting, or modern screenshots. Report separately from the [Canadian corporate scans](../scans33/README.md). Use fresh examples for independent validation after using these cases to make changes.

## Selection and checks

We fixed the [plan](selection.md) and [candidate order](order.txt) before transcription. The first 14 reports qualified, so entries 15–20 were unused. Each report contributes two separate PDF pages. Dallas and Kansas City each contribute two reports. St. Louis published its 1956 operations report in its Review series. The [January 1970 Bulletin](../scans22/signed-held.json) in a previous sample came from the same archive but a different publication.

We retained continuous blocks of three to ten numeric rows. The Atlanta 1951 earnings and Dallas 1947 bank statistics excerpts extend one row beyond the preferred range to keep the printed blocks complete. Kansas City 1953 uses its volume schedule because the earnings page has multiple image layers. The [source checks](verify_sources.py) verify PDF hashes and a full-page raster within 1% of each page dimension. Three pages also contain one-pixel stencil markers.

- We transcribed the printed grids visually. A second agent checked the 28 crops against the transcriptions, including all 447 figures and three printed dashes. This was a second visual check with access to the first transcription. Neither selection nor transcription used new OCR or LocalTable results
- We kept title lines, units, and dates in printed order. Shared headings occupy the first cell of their span. Section rows after the column headers remain in the body. Wrapped labels and column headings occupy one cell. We normalized spacing and omitted decorative leaders
- Every grid has one label column. Dates and numbers in headers or labels stay outside the amount targets. A printed dash differs from both zero and a blank. Explicit signs determine negatives. Dallas 1947 gives percentage units in column headings only, so the body keeps the printed values (e.g., 50.7)
- Before locking, we screened the image hashes against 4,490 earlier inputs and compared 3,979 structured references. No source URL, crop digest, or nonzero numeric sequence matched. We also screened for more than 80% agreement by position in equal-length sequences and at least two shared distinct rows of multiple nonzero magnitudes. Neither check flagged a pair. This cannot rule out every similarity between schedules

### Printed discrepancies

Archive search text helped locate schedules and flag possible errors. Five transcribed numbers had digit sequences absent from the corresponding page’s search text. Both readers checked those figures against the scans. They are Cleveland’s 1957 expenses and net earnings (12,362,162 and 54,132,429), Dallas’s 1947 Treasury bonds (2,853), San Francisco’s 1926 loan earnings (1,867,134.26), and Kansas City’s 1928 other deposits (547,698.25 in the 1929 report).

Two totals visibly disagree with their components. The [tests](test_banks34.py) preserve the printed figures and check the differences explicitly.

| Source | Printed total | Sum of printed components |
| --- | ---: | ---: |
| [San Francisco 1926, p. 22](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1926_frb_sanfrancisco.pdf#page=22), earnings | 4,544,860.03 | 4,554,860.03 |
| [Kansas City 1953, p. 36](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1953_frb_kansascity.pdf#page=36), government securities | 1,103,420,000 | 1,103,380,000 |

## Reproduce the inputs

Run from the repository root on macOS with Python 3.13, Poppler 26.12.0, and sips 316. The first command runs offline using only tracked files. The optional `--download` flag uses curl to fetch missing original PDFs from FRASER (about 110 MB total). Omit that flag if the PDFs are already in the source directory. Use a new output directory for each build. These commands do not run OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks34/test_banks34.py
  python3.13 -IBS Tests/PublicFilings/banks34/verify_sources.py \
    --sources dist/banks34-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks34-test --sources dist/banks34-reports --work dist/banks34-test
  (cd dist/banks34-test && shasum -a 256 -c LOCK.sha256)
)
```

With the earlier input manifests and references available, repeat the extended [overlap checks](../archival/check_scans.py) with `python3.13 -IBS Tests/PublicFilings/banks34/test_banks34.py --prior dist/benchmarks`.

The [manifest](banks-test.json) records each original PDF hash, one-based PDF page, native width and height in pixels, and effective resolution on both axes. The crop is the left and top offsets, width, and height in native pixels. The builder extracts the underlying scans with `pdfimages` and crops them with `sips`. The two Kansas City 1953 pages use full-page one-bit stencils. For these, `pdftoppm` uses the recorded page dimensions in points to preserve the original scale and print polarity. There is no contrast adjustment or other enhancement. The resulting images contain no searchable text layer. The builder checks PNG hashes, all reference cells, and the final lock. Keep all PDFs and images outside Git.

## Source PDFs

Page numbers below count from the first PDF page. The manifest uses zero-based indices into the candidate list.

| Report | Local filename | Pages |
| --- | --- | --- |
| [Boston 1953](https://fraser.stlouisfed.org/files/docs/historical/frbbos/1953_frbboston_annualreport.pdf) | `bos1953.pdf` | 24, 25 |
| [New York 1949](https://fraser.stlouisfed.org/files/docs/historical/frbny/1949_frb_newyork.pdf) | `ny1949.pdf` | 48, 51 |
| [Philadelphia 1955](https://fraser.stlouisfed.org/files/docs/historical/frbphi/1955_frb_philadelphia.pdf) | `phi1955.pdf` | 40, 41 |
| [Cleveland 1957](https://fraser.stlouisfed.org/files/docs/historical/frbclev/Annual_Report_1957.pdf) | `cle1957.pdf` | 22, 23 |
| [Richmond 1954](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1954_frb_richmond.pdf) | `ric1954.pdf` | 30, 31 |
| [Atlanta 1951](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1951_frbatl_annualreport.pdf) | `atl1951.pdf` | 45, 46 |
| [Chicago 1954](https://fraser.stlouisfed.org/files/docs/historical/frbchi/frbchi_annual_1954.pdf) | `chi1954.pdf` | 32, 35 |
| [St. Louis 1956](https://fraser.stlouisfed.org/files/docs/historical/frbsl_history/annualreports/1956_frbstl_annualreport_review.pdf) | `stl1956.pdf` | 2, 3 |
| [Minneapolis 1952](https://fraser.stlouisfed.org/files/docs/historical/frbminn/1952_frb_minneapolis.pdf) | `min1952.pdf` | 23, 24 |
| [Kansas City 1953](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1953_frb_kansascity.pdf) | `kc1953.pdf` | 34, 36 |
| [Dallas 1961](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1961_frb_dallas.pdf) | `dal1961.pdf` | 2, 3 |
| [San Francisco 1926](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1926_frb_sanfrancisco.pdf) | `sf1926.pdf` | 20, 22 |
| [Kansas City 1929](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1929_frb_kansascity.pdf) | `kc1929.pdf` | 10, 11 |
| [Dallas 1947](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1947_frb_dallas.pdf) | `dal1947.pdf` | 16, 18 |
