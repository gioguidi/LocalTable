# Public paper scans, collection 33

This [replication set](scans-test.json) contains **32 excerpts from 16 additional issuers**. Its 215 rows of amounts contain 434 numeric targets, including 22 negatives. Each issuer contributes two pages from one report in [McGill University’s Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports).

| Coverage | Excerpts |
| --- | ---: |
| Income or operations | 14 |
| Assets | 11 |
| Funds or changes in financial position | 5 |
| Insurance by region or line of business | 2 |
| One header row | 4 |
| Two to seven header rows | 28 |
| Three to five data columns | 6 |
| At least one negative amount | 8 |

**Interpretation.** Report this small replication separately from [collection 32](../scans32/README.md). Use paired comparisons and group uncertainty by issuer. Some figures repeat between pages. This tests additional issuers from the same historical archive and sampling process. Fifteen of the 16 reports have catalogue dates between 1970 and 1980. There are 26 excerpts with two data columns. Selection favors upright, legible English-language excerpts, opening sections, and printed subtotals. Results cannot establish typical accuracy on whole pages, modern screenshots, handwriting, or camera photos. There is no development split. If these cases inform changes, use fresh inputs for a new blind comparison.

## Selection

We fixed the [sampling plan](selection.md) before transcription and continued the [previously frozen order](../scans32/order.txt) from line 76, immediately after collection 32 reached its target. The remaining [79 entries](order.txt) contain 63 reports from the 1970–1980 window and 16 from 1940–1949. We reached 16 eligible issuers at line 47 of this shorter list. The manifest uses zero-based indices. The line numbers here start at one.

| Lines in order.txt | Reason |
| --- | --- |
| 43 | Original PDF exceeded 22 MB |
| 2, 3, 8, 12, 13, 14, 15, 16, 18, 19, 20, 21, 22, 25, 28, 29, 38, 39, 40, 41, 44, 45, 46 | Possible overlap by issuer, historical name, or affiliation, including previous candidates |
| 1, 5, 17, 32, 33, 34, 37 | Fewer than two suitable English-language comparative schedules on different pages |

The affiliation check excluded a draft for line 12 because of the [Seaway Multi-Corp and Levy Industries connection](https://publications.gc.ca/collections/collection_2017/statcan/61-517/CS61-517-1980.pdf#page=188). Other exclusions included [Westcoast Petroleum](https://digital.library.mcgill.ca/hrcorpreports/search/detail.php?ID=1255&company=Westcoast+Petroleum+Ltd.), [Foodcorp](https://www.recipeunlimited.com/en/about/timeline.html), and [Island Telephone](https://digital.library.mcgill.ca/hrcorpreports/search/detail.php?ID=977&company=Island+Telephone+Company+Limited). The [tests](test_scans33.py) check for reused report IDs, issuer names, PDF hashes, and crop hashes against earlier paper collections. Screening cannot rule out every historical ownership link.

## Reference checks

- We transcribed the printed grids visually and inspected all 32 final crops. Existing archival search text helped locate pages and flag figures for closer inspection. We verified PDF sizes and hashes against archive metadata. We used no new OCR or LocalTable results during preparation. There was no second independent annotator
- Each grid has three to nine rows of amounts. We kept visible caption, date, and unit lines in the headers. Shared headings occupy the first cell of their span. Section labels inside the body retain their own rows. We joined wrapped body labels and omitted decorative leaders. Captions, header numbers, and numbers embedded in labels are outside the amount targets
- Blanks and printed dashes stay distinct and count as zero only in arithmetic checks. Explicit signs and accounting parentheses determine negatives. Monetary scales and percentages given only in headers leave the displayed numbers unchanged. For Royal Insurance, the printed Mid-West result of minus point one has a leading zero in the numeric reference. The premiums excerpt has two label columns
- We kept component columns separate from adjacent totals for Livingston, Dalhousie, Canadian Vickers, and Fireco. Clarion compares a year with one month. Its archive creator is Clarcan Petroleum Corporation, while its report title and pages say Clarion Petroleums Ltd. We kept both names in the metadata
- The [tests](test_scans33.py) check arithmetic on every excerpt, including regional insurance ratios, offset subtotals, and repeated amounts across Mitel pages. Sums alone can miss offsetting errors. For example, magnified inspection of [Banner Fund, PDF page 3](https://archive.org/download/McGillLibrary-636646-26600/636646.pdf#page=3) corrected two draft amounts to 12,133 and 13,582 before locking, even though their combined total had been correct
- Before locking we compared the crop hashes against 4,410 earlier benchmark images, including the primary 3.10 sample. We also screened 3,899 structured references for identical nonzero amount sequences, more than 80% agreement by position in equal-length sequences, or at least two shared distinct rows of multiple nonzero magnitudes. No matches surfaced. These checks cannot exclude all similar layouts or partial reuse

## Reproduce the inputs

Run the offline tests with Python 3.13 from the repository root. To audit and rebuild, put the [original PDFs](#source-pdfs) in `dist/scans33-reports/` under their six-digit filenames, totaling about 160 MB. Use Poppler 26.12.0 as on the original Mac and a fresh output directory. None of these commands runs OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans33/test_scans33.py
  python3.13 -IBS Tests/PublicFilings/scans33/verify_sources.py \
    --sources dist/scans33-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans33-test --sources dist/scans33-reports --work dist/scans33-test
  (cd dist/scans33-test && shasum -a 256 -c LOCK.sha256)
)
```

The [source audit](verify_sources.py) uses the [McGill page checks](../scans27/verify_sources.py) to verify each PDF hash, one raster covering at least 97.5% of each selected page in both dimensions, and no extractable text. The `scan` field gives raster width and height in pixels and effective horizontal and vertical resolution in the PDF, both 200 ppi. The `crop` field gives left and top offsets, width, and height in pixels at 160 dpi. [Rebuilding](../archival/rebuild.py) renders original colors with `pdftoppm` without enhancement, then checks the references, PNGs, and final lock. The repository stores the metadata and references. All source PDFs and PNGs stay outside Git.

To repeat the full overlap check with all historical input manifests available, run `python3.13 -IBS Tests/PublicFilings/scans33/test_scans33.py --prior dist/benchmarks`. The default tests need only the tracked files.

## Source PDFs

Page numbers refer to one-based PDF positions in manifest order. The [manifest](scans-test.json) pins SHA-256 digests for every source and rendered crop.

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [Royal Insurance Canada](https://archive.org/download/McGillLibrary-638531-46477/638531.pdf) | 1979 | 12, 18 |
| [Livingston Industries Limited](https://archive.org/download/McGillLibrary-639937-41710/639937.pdf) | 1979 | 10, 13 |
| [Mitel Corporation](https://archive.org/download/McGillLibrary-637288-42577/637288.pdf) | 1979 | 6, 7 |
| [International Bronze Powders Limited](https://archive.org/download/McGillLibrary-635751-40120/635751.pdf) | 1949 | 9, 6 |
| [Dalhousie Oil Company, Limited](https://archive.org/download/McGillLibrary-638782-33940/638782.pdf) | 1980 | 6, 4 |
| [Canadian General Electric Company Limited](https://archive.org/download/McGillLibrary-637457-30620/637457.pdf) | 1978 | 12, 13 |
| [Logistec Corporation](https://archive.org/download/McGillLibrary-639123-41788/639123.pdf) | 1980 | 14, 12 |
| [Canadian Vickers, Limited](https://archive.org/download/McGillLibrary-636957-31843/636957.pdf) | 1973 | 5, 6 |
| [Banner Fund](https://archive.org/download/McGillLibrary-636646-26600/636646.pdf) | 1980 | 6, 3 |
| [The Steel Company of Canada, Limited](https://archive.org/download/McGillLibrary-640512-48859/640512.pdf) | 1979 | 24, 26 |
| [United Canso Oil & Gas Ltd.](https://archive.org/download/McGillLibrary-635041-50462/635041.pdf) | 1980 | 21, 22 |
| [Sunlite Oil Company Limited](https://archive.org/download/McGillLibrary-630723-49156/630723.pdf) | 1980 | 14, 15 |
| [Clarion Petroleums Ltd.](https://archive.org/download/McGillLibrary-638875-32668/638875.pdf) | 1980 | 26, 24 |
| [Westgrowth Petroleums Ltd.](https://archive.org/download/McGillLibrary-633157-51569/633157.pdf) | 1980 | 14, 13 |
| [Interprovincial Steel and Pipe Corporation Ltd.](https://archive.org/download/McGillLibrary-638036-40654/638036.pdf) | 1980 | 17, 16 |
| [Fireco Sales Limited](https://archive.org/download/McGillLibrary-630751-36314/630751.pdf) | 1979 | 16, 14 |
