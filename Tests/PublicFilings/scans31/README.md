# Public paper scans, collection 31

This [independent test](scans-test.json) contains **80 excerpts from 40 previously unused annual reports**. Its 538 rows of figures contain 1,225 numeric targets, including 78 negatives. Each issuer contributes two pages from one report in [McGill University’s Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports).

| Coverage | Excerpts |
| --- | ---: |
| Income or operations | 34 |
| Funds or changes in financial position | 16 |
| Assets | 13 |
| Other schedules including taxes, equity, segments, and summaries | 17 |
| No column headings in the excerpt | 4 |
| One header row | 19 |
| Two to five header rows | 57 |
| Three to ten data columns | 20 |
| At least one negative amount | 23 |

**Interpretation.** Use paired comparisons and group uncertainty by issuer. Some figures repeat between pages. These are legible, upright English-language excerpts from one historical archive. Opening sections and subtotals are favored, 60 excerpts have two data columns, and 21 reports have catalogue dates in the 1980s. The sample includes uneven backgrounds, faded print, long labels, offset totals, and changing fiscal periods. It cannot establish typical accuracy on whole pages, modern screenshots, handwriting, or camera photos. There is no development split. Use new inputs for another blind comparison if these results inform changes.

## Selection

We fixed the [sampling plan](selection.md) and [candidate order](order.txt) before transcribing the new pages. The plan follows [collection 29](../scans29/selection.md), with an additional 1960s search and exclusions through collection 30. The table records the search snapshot, since catalogue metadata can change.

| Catalogue years | Records found | After name and title filters | In frozen order | Selected reports |
| --- | ---: | ---: | ---: | ---: |
| 1960–1969 | 562 | 5 | 5 | 2 |
| 1989–1998 | 541 | 21 | 21 | 8 |
| 1970–1980 | 1,836 | 171 | 48 | 14 |
| 1950–1959 | 813 | 21 | 21 | 5 |
| 1981–1988 | 2,076 | 31 | 31 | 11 |

We reached 40 eligible reports at line 97. The manifest uses zero-based indices. The line numbers below start at one. Where two reasons apply, the size limit takes precedence.

| Lines in order.txt | Reason |
| --- | --- |
| 2, 7, 26, 30, 37, 38, 41, 46, 54, 55, 59, 81, 82, 86 | Original PDF exceeded 22 MB |
| 3, 5, 8, 13, 14, 16, 17, 18, 19, 20, 21, 22, 24, 27, 32, 33, 36, 48, 51, 58, 61, 70, 72, 76, 80, 83, 85, 88, 89, 91, 93, 94, 95 | Possible overlap by issuer, historical name, or affiliation |
| 1, 29, 40, 43, 45, 52, 60, 64, 68, 84 | Fewer than two suitable English-language schedules on distinct pages |

An extra affiliation check before locking excluded the drafts for lines 21 and 48. We continued in order to lines 96 and 97. The [tests](test_scans31.py) check for reused report IDs, issuer names, PDF hashes, and crop hashes against earlier paper collections. Screening cannot rule out every historical ownership link. For Reynolds, we used pages 9 and 11 because page 10 had extractable text. The manifest keeps catalogue metadata separate from the printed issuer and dates. For example, Henry Morgan’s 1951 catalogue entry has January 1952 and January 1951 columns. Consumers Distributing compares thirteen months through January 1976 with twelve through December 1974.

## Reference checks

- We transcribed the printed grids visually and inspected the crops. Existing archive search text helped locate schedules and flag amounts for closer inspection. We checked PDF sizes and hashes against archive metadata. We used no new OCR or LocalTable results during preparation. There was no second independent annotator
- Each grid has three to nine numeric rows. The leading header count includes the visible caption, date, and unit lines above the body. Shared headings occupy the first cell of their span. Section labels inside the body retain their own rows. We joined wrapped labels and omitted decorative leaders. A label containing a date or note stays in the first column. Numbers in labels and headers are outside the amount targets
- Blanks and printed dashes remain separate. Only signed amounts and accounting parentheses contribute negative targets. A percent sign next to a number affects its numeric value. A percent sign only in a header leaves the displayed numbers unchanged. Henry Morgan has two pairs of component and total columns. Steep Rock has a ten-year comparison
- The tests check subtotals on 72 excerpts and use additional arithmetic and cross-page checks for the other eight. These checks cannot verify every digit, sign, label, or position. [Trimac, PDF page 18](https://archive.org/download/McGillLibrary-635360-50102/635360.pdf#page=18) prints net earnings that differ from pretax earnings less tax by +50, −3, and +20 thousand dollars in 1972, 1971, and 1970. The references preserve the printed figures
- Before locking, we compared crop hashes against all 4,050 previous benchmark images, including both collection 29 and the collection 30 follow-up. We also screened 3,539 structured references for identical nonzero amount sequences, more than 80% agreement by position in equal-length sequences, or at least two shared distinct rows of multiple nonzero magnitudes. No matches surfaced. These checks cannot exclude all similar layouts or partial reuse

## Reproduce the inputs

Run the offline tests with Python 3.13 from the repository root. To audit and rebuild, put the [original PDFs](#source-pdfs) in `dist/scans31-reports/` under their six-digit filenames, totaling about 438 MB. Use Poppler 26.12.0 as on the original Mac and a fresh output directory. None of these commands runs OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans31/test_scans31.py
  python3.13 -IBS Tests/PublicFilings/scans31/verify_sources.py \
    --sources dist/scans31-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans31-test --sources dist/scans31-reports --work dist/scans31-test
  (cd dist/scans31-test && shasum -a 256 -c LOCK.sha256)
)
```

The [source audit](verify_sources.py) uses the [McGill page checks](../scans27/verify_sources.py) to verify each PDF hash, one raster covering at least 97.5% of each selected page in both dimensions, and no extractable text. The `scan` field gives raster width and height in pixels and effective horizontal and vertical resolution in the PDF, both 200 ppi. The `crop` field gives left and top offsets, width, and height in pixels at 160 dpi. [Rebuilding](../archival/rebuild.py) renders original colors with `pdftoppm` without enhancement, then checks the references, PNGs, and final lock. The repository stores the metadata and references. All source PDFs and PNGs stay outside Git.

To repeat the full overlap check with all historical input manifests available, run `python3.13 -IBS Tests/PublicFilings/scans31/test_scans31.py --prior dist/benchmarks`. The default tests need only the tracked files.

## Source PDFs

Page numbers refer to one-based PDF positions in manifest order. The [manifest](scans-test.json) pins SHA-256 digests for every source and rendered crop.

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [Lake of the Woods Milling Company](https://archive.org/download/McGillLibrary-639093-41329/639093.pdf) | 1956 | 4, 5 |
| [Agra Vegetable Oil Products Ltd.](https://archive.org/download/McGillLibrary-631870-24061/631870.pdf) | 1968 | 10, 11 |
| [Canada Starch Co. Ltd.](https://archive.org/download/McGillLibrary-630141-29540/630141.pdf) | 1950 | 6, 8 |
| [American Barrick Resources Corporation](https://archive.org/download/McGillLibrary-636628-25183/636628.pdf) | 1986 | 24, 37 |
| [British Newfoundland Corporation Limited](https://archive.org/download/McGillLibrary-631421-27746/631421.pdf) | 1967 | 7, 8 |
| [Delrina Corporation](https://archive.org/download/McGillLibrary-638829-34160/638829.pdf) | 1994 | 25, 18 |
| [Noranda Inc.](https://archive.org/download/McGillLibrary-640076-43709/640076.pdf) | 1986 | 42, 43 |
| [Pembina Pipe Line Ltd.](https://archive.org/download/McGillLibrary-639495-44906/639495.pdf) | 1980 | 13, 16 |
| [Cooper Canada Limited](https://archive.org/download/McGillLibrary-637199-33241/637199.pdf) | 1981 | 8, 9 |
| [Henry Morgan and Company, Ltd.](https://archive.org/download/McGillLibrary-631302-39014/631302.pdf) | 1951 | 10, 12 |
| [Scarboro Resources Ltd.](https://archive.org/download/McGillLibrary-630410-47332/630410.pdf) | 1980 | 17, 18 |
| [ITT Canada Limited](https://archive.org/download/McGillLibrary-634579-40669/634579.pdf) | 1991 | 9, 15 |
| [Trimac Limited](https://archive.org/download/McGillLibrary-635360-50102/635360.pdf) | 1974 | 11, 18 |
| [Reynolds Aluminum Company of Canada Ltd.](https://archive.org/download/McGillLibrary-639218-45770/639218.pdf) | 1980 | 11, 9 |
| [AMCA International Limited](https://archive.org/download/McGillLibrary-637627-25180/637627.pdf) | 1989 | 21, 22 |
| [Cockshutt Farm Equipment Limited](https://archive.org/download/McGillLibrary-638895-32707/638895.pdf) | 1954 | 5, 9 |
| [Consumers Distributing Co. Ltd.](https://archive.org/download/McGillLibrary-638003-33094/638003.pdf) | 1976 | 6, 7 |
| [Biotech Electronics Ltd.](https://archive.org/download/McGillLibrary-631289-27245/631289.pdf) | 1988 | 12, 13 |
| [International Verifact Inc.](https://archive.org/download/McGillLibrary-634791-40432/634791.pdf) | 1993 | 18, 19 |
| [General Foods Inc.](https://archive.org/download/McGillLibrary-632194-38110/632194.pdf) | 1981 | 2, 5 |
| [Canadian Petrofina Limited](https://archive.org/download/McGillLibrary-638509-31441/638509.pdf) | 1955 | 2, 16 |
| [The SNC Group](https://archive.org/download/McGillLibrary-634366-47989/634366.pdf) | 1985 | 29, 35 |
| [Ulster Petroleums Ltd.](https://archive.org/download/McGillLibrary-633614-50246/633614.pdf) | 1990 | 32, 33 |
| [Steep Rock Iron Mines Limited](https://archive.org/download/McGillLibrary-634975-48874/634975.pdf) | 1977 | 8, 14 |
| [Allied Canada Inc.](https://archive.org/download/McGillLibrary-631777-24649/631777.pdf) | 1983 | 26, 33 |
| [Rothmans Inc.](https://archive.org/download/McGillLibrary-639135-46327/639135.pdf) | 1989 | 10, 12 |
| [Pamour Porcupine Mines, Limited](https://archive.org/download/McGillLibrary-639531-44834/639531.pdf) | 1973 | 6, 7 |
| [A. C. Nielsen Company](https://archive.org/download/McGillLibrary-630687-23147/630687.pdf) | 1983 | 20, 24 |
| [Brooke Bond Foods Limited](https://archive.org/download/McGillLibrary-630262-28253/630262.pdf) | 1974 | 6, 8 |
| [Guardian Short Term Money Fund](https://archive.org/download/McGillLibrary-635236-38707/635236.pdf) | 1983 | 5, 7 |
| [The Seagram Company Ltd.](https://archive.org/download/McGillLibrary-639408-47506/639408.pdf) | 1989 | 29, 23 |
| [Indusmin Limited](https://archive.org/download/McGillLibrary-634839-39821/634839.pdf) | 1979 | 3, 22 |
| [Union Bank of Switzerland (Canada)](https://archive.org/download/McGillLibrary-632846-50261/632846.pdf) | 1988 | 4, 6 |
| [Goldbelt Resources Ltd.](https://archive.org/download/McGillLibrary-634450-38206/634450.pdf) | 1994 | 10, 12 |
| [Revelstoke Companies Ltd.](https://archive.org/download/McGillLibrary-630205-45719/630205.pdf) | 1980 | 16, 17 |
| [Murphy Oil Company Ltd.](https://archive.org/download/McGillLibrary-630671-43171/630671.pdf) | 1980 | 23, 25 |
| [Resource Service Group Ltd.](https://archive.org/download/McGillLibrary-630200-45710/630200.pdf) | 1980 | 16, 17 |
| [Advocate Mines Limited](https://archive.org/download/McGillLibrary-631842-23962/631842.pdf) | 1978 | 12, 13 |
| [Steinberg Inc.](https://archive.org/download/McGillLibrary-634956-48901/634956.pdf) | 1980 | 16, 18 |
| [Radiomutuel Inc.](https://archive.org/download/McGillLibrary-639030-45512/639030.pdf) | 1988 | 14, 15 |
