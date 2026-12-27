# Public paper scans, collection 35

This [holdout](scans-test.json) contains **32 scanned excerpts from 16 additional issuers** in [McGill University’s Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports). Each issuer contributes two pages of one report. The 237 rows of figures contain 534 amounts, including 22 printed negatives.

| Coverage | Excerpts |
| --- | ---: |
| Income, revenue, or operations | 16 |
| Assets or liabilities | 12 |
| Changes in financial position, net assets, or reserve | 4 |
| Two amount columns | 29 |
| Three amount columns | 1 |
| Nine amount columns | 2 |
| Two to five header rows | 29 |
| Seven or eight header rows | 3 |
| At least one negative amount | 6 |

The reports span 1954 to 1994. Expect colored paper, faded text, long wrapped labels, ruled columns, and multi-line dates and units. These are selected upright, legible English-language excerpts, mostly opening sections with subtotals. They give little evidence about entire pages, handwriting, or camera photos.

**Group comparisons by issuer.** The two C.I. Mutual Funds schedules account for 92 of 534 amounts and 11 of 22 negatives. A single difficult layout can move the pooled results substantially. Some amounts also repeat between pages. Use paired results and report how many issuers improved. There is no development split. If these results inform changes, use fresh cases for the next blind comparison.

## Selection

We fixed the [sampling plan](selection.md) and [candidate order](order.txt) before transcription. The list continues at [line 68 of collection 34](../scans34/order.txt#L68). We reached 16 eligible issuers at line 48 of this list. The [manifest](scans-test.json) uses zero-based indices. The following lines start at one.

| Lines in order.txt | Reason for exclusion |
| --- | --- |
| 1 | [Canadian Futurity Oils](https://archive.org/download/McGillLibrary-636393-30503/636393.pdf#page=14) had extractable text on its statement pages |
| 2, 11, 17, 39, 43, 45 | Original PDF exceeded 22 MB |
| 5, 7, 8, 9, 12, 13, 18, 20, 21, 23, 24, 28, 29, 31, 42, 44 | Possible issuer, historical name, or affiliation overlap |
| 6, 10, 14, 15, 22, 34, 38, 46 | Could not identify two suitable comparative financial schedules for the issuer on separate pages |
| 47 | [LavalinTech](https://archive.org/download/McGillLibrary-639571-41539/639571.pdf#page=10) printed the schedules at an angle and had a possible group overlap |

We checked page language even where catalogue names were in French. [Montreal Tramways](https://archive.org/download/McGillLibrary-634066-42838/634066.pdf#page=10) had English statements but lacked the two required comparative schedules. [GBC](https://archive.org/download/McGillLibrary-633442-38074/633442.pdf#page=10) included a ten-year summary. Its individual investees’ financial tables do not count as additional schedules for the fund.

We screened for apparent links across years. Examples include [Javelin](https://digital.library.mcgill.ca/hrcorpreports/search/detail.php?ID=428&company=Canadian+Javelin+Limited), [Dominion Glass](https://digital.library.mcgill.ca/hrcorpreports/search/detail.php?ID=234&company=Domglas+Ltd.), [Consolidated-Bathurst](https://digital.library.mcgill.ca/hrcorpreports/search/detail.php?ID=213&company=Consolidated-Bathurst+Limited), [Majestic Wiley](https://digital.library.mcgill.ca/images/hrcorpreports/pdfs/6/639587.pdf#page=20), [Bow Valley](https://archive.org/download/McGillLibrary-637756-27401/637756.pdf#page=25), [ATCO](https://www.atco.com/en-ca/about-us/history.html), and [Trans-Canada Air Lines](https://publications.gc.ca/collections/collection_2016/statcan/CS51-501-1986-eng.pdf#page=32). We dropped two draft Peyto excerpts before locking after finding its [acquisition by Westburne](https://digital.library.mcgill.ca/hrcorpreports/search/detail.php?ID=1212&company=Westburne+International+Industries+Ltd.), an issuer in [collection 25](../scans25/scans-dev.json). We also skipped Canron because [Disher Steel](https://digital.library.mcgill.ca/hrcorpreports/search/detail.php?ID=158&company=Disher+Steel+Construction+Company+Limited) was already selected. Separate government agencies, neighboring mines, or joint projects alone do not establish issuer overlap. Screening cannot exclude every historical relationship.

## Reference checks

- We transcribed the printed grids visually. Existing archive search text helped locate pages and flag digits for closer inspection. A second agent checked the 32 images against the draft references. This was a review of the drafts, without a separate human transcription. Preparation used no new OCR or LocalTable results
- We kept titles, dates, and units on separate header rows when printed on separate lines. Shared captions use the first cell of their span. We joined wrapped body labels, kept intervening section rows and empty subtotal labels, and omitted decorative leaders. Nu-West has a separate note column, Atomic Energy has two label columns, and Costain keeps both label columns and a note column. Dates, note references, and numbers embedded in labels fall outside the amount targets
- We kept printed parentheses, dollar amounts, and scales as shown. A dash, including a group of dashes or a dash with a detached currency symbol, counts as a text placeholder. The 30 placeholders act as zero only in arithmetic checks. We did not infer signs from financial meaning
- The [tests](test_scans35.py) check printed subtotals or net results on every excerpt. Four groups run to 10–13 numeric rows to include the related totals. Each C.I. row also adds across the seven sectors to its 1994 total, separate from the 1993 comparison. The Van Der Hout net loss agrees across both pages. We verified draft corrections against the scans, including [Lumonics’ 1,740,162](https://archive.org/download/McGillLibrary-639456-41920/639456.pdf#page=22), [Nu-West’s 30,305](https://archive.org/download/McGillLibrary-640091-44384/640091.pdf#page=18), and [Costain’s 94,629](https://archive.org/download/McGillLibrary-637841-33544/637841.pdf#page=18)
- The [overlap checks](../archival/check_scans.py) found no reused image hashes among 4,730 prior images and no matching grids among 4,219 structured references. We also screened each excerpt against the other 31 here and the other 88 new inputs. The screen flags more than 80% positional agreement between equal-length nonzero amount sequences or at least two shared distinct rows containing multiple nonzero magnitudes. No pair triggered either rule. These checks cannot rule out every partial reprint

## Reproduce the inputs

Run the offline tests with Python 3.13 from the repository root. To audit and rebuild, put the [original PDFs](#source-pdfs) in `dist/scans35-reports/` under their six-digit filenames, totaling about 171 MB. Use Poppler 26.12.0 as on the original Mac and a fresh output directory. None of these commands runs OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans35/test_scans35.py
  python3.13 -IBS Tests/PublicFilings/scans35/verify_sources.py \
    --sources dist/scans35-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans35-test --sources dist/scans35-reports --work dist/scans35-test
  (cd dist/scans35-test && shasum -a 256 -c LOCK.sha256)
)
```

The [source audit](verify_sources.py) uses the [McGill page checks](../scans27/verify_sources.py) to verify each PDF hash, one raster covering at least 97.5% of each selected page in both dimensions, and no extractable text. The `scan` field gives raster width and height in pixels and effective horizontal and vertical resolution in the PDF, both 200 ppi. The `crop` field gives left and top offsets, width, and height in pixels at 160 dpi. [Rebuilding](../archival/rebuild.py) renders original colors with `pdftoppm` without enhancement, then checks the references, PNGs, and final lock. The repository stores the metadata and references. All source PDFs and PNGs stay outside Git.

To repeat the full overlap check with all historical input manifests available, run `python3.13 -IBS Tests/PublicFilings/scans35/test_scans35.py --prior dist/benchmarks`. The default tests need only the tracked files.

## Source PDFs

Page numbers refer to one-based PDF positions in manifest order. The [manifest](scans-test.json) pins SHA-256 digests for every source and rendered crop.

| Report | Archive year | PDF pages |
| --- | ---: | --- |
| [C.I. Mutual Funds](https://archive.org/download/McGillLibrary-631782-28649/631782.pdf) | 1994 | 53, 54 |
| [Lumonics Inc.](https://archive.org/download/McGillLibrary-639456-41920/639456.pdf) | 1980 | 23, 22 |
| [Union Oil Company of Canada Limited](https://archive.org/download/McGillLibrary-639729-50282/639729.pdf) | 1979 | 22, 20 |
| [Western Quebec Mines Inc.](https://archive.org/download/McGillLibrary-632280-51533/632280.pdf) | 1992 | 7, 6 |
| [LASMO Canada Inc.](https://archive.org/download/McGillLibrary-632915-41515/632915.pdf) | 1987 | 24, 23 |
| [Canadian Tax Foundation](https://archive.org/download/McGillLibrary-631654-31675/631654.pdf) | 1958 | 5, 4 |
| [Civil Service Co-operative Credit Society, Limited](https://archive.org/download/McGillLibrary-638900-32665/638900.pdf) | 1990 | 10, 11 |
| [Disher Steel Construction Company, Limited](https://archive.org/download/McGillLibrary-631992-34238/631992.pdf) | 1954 | 6, 5 |
| [Harris Steel Group Inc.](https://archive.org/download/McGillLibrary-631332-38935/631332.pdf) | 1979 | 14, 12 |
| [Nu-West Group Limited](https://archive.org/download/McGillLibrary-640091-44384/640091.pdf) | 1986 | 18, 17 |
| [Alberta Opportunity Company](https://archive.org/download/McGillLibrary-630818-24262/630818.pdf) | 1990 | 21, 20 |
| [Costain Limited](https://archive.org/download/McGillLibrary-637841-33544/637841.pdf) | 1980 | 17, 18 |
| [Atomic Energy of Canada Limited](https://archive.org/download/McGillLibrary-632022-26171/632022.pdf) | 1987 | 18, 19 |
| [Manitoba Lotteries Commission](https://archive.org/download/McGillLibrary-639597-42121/639597.pdf) | 1976 | 8, 7 |
| [Corrida Oils Ltd.](https://archive.org/download/McGillLibrary-637186-33529/637186.pdf) | 1983 | 17, 16 |
| [Van Der Hout Associates Limited](https://archive.org/download/McGillLibrary-639259-50756/639259.pdf) | 1980 | 4, 5 |
