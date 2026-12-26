# Public paper scans, collection 32

This [independent test](scans-test.json) contains **64 excerpts from 32 previously unused annual reports**. Its 417 rows of amounts contain 872 numeric targets, including 33 negatives. Each issuer contributes two pages from one report in [McGill University’s Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports).

| Coverage | Excerpts |
| --- | ---: |
| Income or operations | 25 |
| Assets | 24 |
| Funds or changes in financial position | 9 |
| Deficit, liabilities, expenses, securities, loans, or financial history | 6 |
| No column headings in the excerpt | 1 |
| One header row | 16 |
| Two to five header rows | 47 |
| Three to ten data columns | 6 |
| At least one negative amount | 12 |

**Interpretation.** Use paired comparisons and group uncertainty by issuer. Some figures repeat between pages. These are legible, upright English-language excerpts from one archive. Opening sections and subtotals are favored, 58 excerpts have two data columns, and 31 reports have catalogue dates between 1970 and 1980. This sample cannot establish typical accuracy on whole pages, modern screenshots, handwriting, or camera photos. There is no development split. Use new inputs for another blind comparison if these results inform changes.

## Selection

We fixed the [sampling plan](selection.md) and [candidate order](order.txt) before inspecting the new pages. The plan follows [collection 29](../scans29/selection.md), with two date ranges and exclusions through collection 31. We interleaved three later reports with one earlier report until we exhausted the earlier candidates. Many 1940s reports showed only one year with staggered subtotals. Only one selected report is from this period. Catalogue metadata can change, so the counts below describe the snapshot used for selection.

| Catalogue years | Records found | After name and title filters | In frozen order | Selected reports |
| --- | ---: | ---: | ---: | ---: |
| 1970–1980 | 1,836 | 123 | 120 | 31 |
| 1940–1949 | 1,253 | 34 | 34 | 1 |

We reached 32 eligible reports at line 75. The manifest uses zero-based indices. The line numbers below start at one. Where two reasons apply, the size limit takes precedence.

| Lines in order.txt | Reason |
| --- | --- |
| 5, 10, 27, 29, 38, 43, 58 | Original PDF exceeded 22 MB |
| 1, 7, 8, 17, 19, 23, 25, 26, 28, 30, 32, 33, 34, 36, 37, 44, 46, 52, 56, 57, 59, 62, 67, 71, 74 | Possible overlap by issuer, historical name, or affiliation, including earlier candidates |
| 4, 12, 16, 20, 40, 48, 60, 64, 65, 68, 72 | Fewer than two suitable English-language comparative schedules on different pages |

The affiliation review before locking excluded drafts for lines 23 and 30 because of [PWA’s acquisition of Wardair](https://digital.library.mcgill.ca/hrcorpreports/search/detail.php?ID=1247&company=Wardair+Inc.) and [Sobeys’ acquisition of Oshawa](https://www.empireco.ca/about/empire-history). The [tests](test_scans32.py) check for reused report IDs, issuer names, PDF hashes, and crop hashes against earlier paper collections. Screening cannot rule out every historical ownership link.

## Reference checks

- We transcribed the printed grids visually and inspected the crops. Existing archive search text helped locate schedules and flag amounts for closer inspection. We checked PDF sizes and hashes against archive metadata. We used no new OCR or LocalTable results during preparation. There was no second independent annotator
- Each grid has three to nine rows of amounts. The leading header count includes the visible captions, dates, and units above the body. Shared headings occupy the first cell of their span. Section labels inside the body retain their own rows. We joined wrapped labels and omitted decorative leaders. Dates or notes in row labels stay in the first column. Numbers in labels and headers are outside the amount targets
- We kept printed scales, grouping by commas or spaces, and currency symbols with the corresponding figures. Accounting parentheses and explicit minus signs indicate negatives. A loss printed without a sign stays positive. Blanks and printed dashes remain distinct and count as zero only in arithmetic checks
- The sample includes Canadian Celanese amounts with cents, faint white figures at Wall & Redekop, and a ten-column history at Dominion and Anglo. The [tests](test_scans32.py) check at least one printed subtotal per excerpt, along with selected net amounts and agreements across columns and pages. These checks cannot verify every digit, sign, label, or position
- Before locking, we compared crop hashes against 4,250 historical benchmark images, including collection 31. We also screened 3,739 structured references for identical nonzero amount sequences, more than 80% agreement by position in equal-length sequences, or at least two shared distinct rows of multiple nonzero magnitudes. No matches surfaced. These checks cannot exclude all similar layouts or partial reuse

## Reproduce the inputs

Run the offline tests with Python 3.13 from the repository root. To audit and rebuild, put the [original PDFs](#source-pdfs) in `dist/scans32-reports/` under their six-digit filenames, totaling about 256 MB. Use Poppler 26.12.0 as on the original Mac and a fresh output directory. None of these commands runs OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans32/test_scans32.py
  python3.13 -IBS Tests/PublicFilings/scans32/verify_sources.py \
    --sources dist/scans32-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans32-test --sources dist/scans32-reports --work dist/scans32-test
  (cd dist/scans32-test && shasum -a 256 -c LOCK.sha256)
)
```

The [source audit](verify_sources.py) uses the [McGill page checks](../scans27/verify_sources.py) to verify each PDF hash, one raster covering at least 97.5% of each selected page in both dimensions, and no extractable text. The `scan` field gives raster width and height in pixels and effective horizontal and vertical resolution in the PDF, both 200 ppi. The `crop` field gives left and top offsets, width, and height in pixels at 160 dpi. [Rebuilding](../archival/rebuild.py) renders original colors with `pdftoppm` without enhancement, then checks the references, PNGs, and final lock. The repository stores the metadata and references. All source PDFs and PNGs stay outside Git.

To repeat the full overlap check with all historical input manifests available, run `python3.13 -IBS Tests/PublicFilings/scans32/test_scans32.py --prior dist/benchmarks`. The default tests need only the tracked files.

## Source PDFs

Page numbers refer to one-based PDF positions in manifest order. The [manifest](scans-test.json) pins SHA-256 digests for every source and rendered crop.

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [Warrington Inc.](https://archive.org/download/McGillLibrary-635288-51254/635288.pdf) | 1980 | 7, 6 |
| [Craigmont Mines Limited](https://archive.org/download/McGillLibrary-637851-33562/637851.pdf) | 1979 | 8, 6 |
| [Northwest Nitro-Chemicals Ltd.](https://archive.org/download/McGillLibrary-639840-44270/639840.pdf) | 1976 | 6, 7 |
| [Canada Northwest Land Limited](https://archive.org/download/McGillLibrary-631901-29381/631901.pdf) | 1980 | 19, 20 |
| [Barbecon Inc.](https://archive.org/download/McGillLibrary-636629-26687/636629.pdf) | 1979 | 16, 18 |
| [Risby Tungsten Mines Ltd.](https://archive.org/download/McGillLibrary-639371-46129/639371.pdf) | 1979 | 7, 9 |
| [Dominion Dairies Limited](https://archive.org/download/McGillLibrary-633554-34505/633554.pdf) | 1978 | 6, 8 |
| [KAPS Transport Ltd.](https://archive.org/download/McGillLibrary-638296-40990/638296.pdf) | 1978 | 6, 9 |
| [Brilund Mines Limited](https://archive.org/download/McGillLibrary-631424-27743/631424.pdf) | 1973 | 4, 6 |
| [Canadian Homestead Oils Limited](https://archive.org/download/McGillLibrary-637478-30715/637478.pdf) | 1973 | 13, 14 |
| [Elks Stores Limited](https://archive.org/download/McGillLibrary-637040-35483/637040.pdf) | 1979 | 5, 6 |
| [Canadian Celanese Limited](https://archive.org/download/McGillLibrary-637126-30089/637126.pdf) | 1944 | 6, 8 |
| [Omega Hydrocarbons Ltd.](https://archive.org/download/McGillLibrary-634770-44588/634770.pdf) | 1977 | 5, 8 |
| [Canadian Industries Limited](https://archive.org/download/McGillLibrary-630613-30778/630613.pdf) | 1978 | 24, 25 |
| [Jefferson Lake Petrochemicals of Canada Ltd.](https://archive.org/download/McGillLibrary-635816-40861/635816.pdf) | 1970 | 13, 16 |
| [Robin Hood Multifoods Limited](https://archive.org/download/McGillLibrary-632482-46240/632482.pdf) | 1980 | 13, 15 |
| [Dalco Petroleum Ltd.](https://archive.org/download/McGillLibrary-638788-33925/638788.pdf) | 1980 | 26, 28 |
| [Silknit Limited](https://archive.org/download/McGillLibrary-633217-47887/633217.pdf) | 1979 | 17, 18 |
| [Wabasso Inc.](https://archive.org/download/McGillLibrary-640267-51137/640267.pdf) | 1979 | 8, 6 |
| [Sidbec](https://archive.org/download/McGillLibrary-633228-47854/633228.pdf) | 1980 | 12, 16 |
| [Ralston Purina Canada Inc.](https://archive.org/download/McGillLibrary-639026-45524/639026.pdf) | 1980 | 6, 8 |
| [Canadian Co-operative Credit Society Limited](https://archive.org/download/McGillLibrary-637114-30296/637114.pdf) | 1980 | 36, 37 |
| [Financial Collection Agencies](https://archive.org/download/McGillLibrary-637422-36269/637422.pdf) | 1977 | 14, 15 |
| [Wall & Redekop Corporation](https://archive.org/download/McGillLibrary-633204-51173/633204.pdf) | 1980 | 9, 10 |
| [Camel Oil & Gas Ltd.](https://archive.org/download/McGillLibrary-631064-28787/631064.pdf) | 1980 | 18, 19 |
| [York Lambton Inc.](https://archive.org/download/McGillLibrary-633576-52004/633576.pdf) | 1979 | 6, 10 |
| [Toromont Industries Ltd.](https://archive.org/download/McGillLibrary-632953-49721/632953.pdf) | 1980 | 14, 16 |
| [Canadian Investment Fund, Ltd.](https://archive.org/download/McGillLibrary-630592-30823/630592.pdf) | 1979 | 12, 13 |
| [Peoples Jewellers Limited](https://archive.org/download/McGillLibrary-639484-44957/639484.pdf) | 1979 | 6, 8 |
| [Alberta Eastern Gas Limited](https://archive.org/download/McGillLibrary-635827-24175/635827.pdf) | 1973 | 11, 12 |
| [Inglis Limited](https://archive.org/download/McGillLibrary-634140-39950/634140.pdf) | 1980 | 4, 6 |
| [Dominion and Anglo Investment Corporation Limited](https://archive.org/download/McGillLibrary-638626-34328/638626.pdf) | 1970 | 3, 4 |
