# Historical Canadian paper scans, collection 36

The [reference manifest](scans-test.json) covers **32 excerpts from 16 additional issuers** in [McGill University’s Canadian corporate reports collection](https://digital.library.mcgill.ca/hrcorpreports/home.htm). The reports span 1953 to 1991. Each issuer contributes two separate scanned pages. The 224 rows of figures contain 453 amounts, including 11 printed negatives.

| Coverage | Excerpts |
| --- | ---: |
| Income, revenue, or operations | 15 |
| Assets or liabilities | 14 |
| Changes in financial position, surplus, or retained earnings | 3 |
| Two amount columns | 28 |
| Three amount columns | 2 |
| Four amount columns | 2 |
| One or two header rows | 8 |
| Three to five header rows | 22 |
| Six or seven header rows | 2 |
| At least one negative amount | 4 |

**Compare by issuer as well as by figure.** MLW-Worthington has 42 targets, including three negatives. Two adjacent pages from the same issuer can share a layout. The sample favors legible opening sections, mostly with two comparative columns. It covers colored paper, faded text, wrapped labels, split dates, and a bilingual statement. It offers little evidence about entire pages or very degraded scans. Use fresh cases for any subsequent blind comparison once these examples inform changes.

## Selection

We fixed the [sampling plan](selection.md) and [candidate list](order.txt) before transcription. The order continues at [line 49 of collection 35](../scans35/order.txt#L49). We reached the sixteenth eligible issuer at line 50. Line numbers below start at one. The manifest uses zero-based indices.

| Lines in order.txt | Reason for exclusion |
| --- | --- |
| 7, 9, 11, 16, 17, 26, 44, 47, 49 | Original PDF exceeded 22 MB |
| 1, 2, 3, 4, 5, 20, 21, 22, 24, 27, 28, 30, 31, 34, 36, 37, 42, 46 | Possible name, issuer, or affiliation overlap |
| 6, 14, 19, 29, 33, 39 | Could not identify two readable comparative financial schedules on distinct pages |
| 45 | Could not identify two English-language schedules in the [French report](https://archive.org/download/McGillLibrary-637452-36266/637452.pdf) |

We screened apparent affiliations across periods. For example, [Telesat](https://archive.org/download/McGillLibrary-633133-49484/633133.pdf#page=23) and [Newfoundland Telephone](https://archive.org/download/McGillLibrary-639156-43613/639156.pdf#page=19) both reported Bell Canada ownership. [Giant Reef](https://archive.org/download/McGillLibrary-635672-38167/635672.pdf#page=9) identified Westburne as its parent group. [Fraser](https://archive.org/download/McGillLibrary-635637-37897/635637.pdf#page=28) reported a Noranda connection. We skipped [Canadian International Power](https://archive.org/download/McGillLibrary-630588-30814/630588.pdf#page=4) after finding common directors and officers with [International Power](https://archive.org/download/McGillLibrary-635087-40318/635087.pdf#page=4). We removed both draft Viau excerpts after confirming a later [link to Imasco](https://archives.uwaterloo.ca/index.php/grissol), an issuer in [collection 26](../scans26/scans-test.json).

A research grant or a passive portfolio holding alone did not establish common control. [Canadian Enterprise Development](https://archive.org/download/McGillLibrary-636439-30428/636439.pdf#page=3) describes its investment policy. Its statements cover the corporation, not the underlying financial statements of each portfolio company. This screening cannot exclude every historical relationship.

## Reference checks

- We transcribed the printed grids visually. Existing archival search text helped locate pages and review eligibility. A second reviewer independently checked all 453 figures and the blank and dash positions against the scans. Preparation used no new recognition or LocalTable results
- We kept titles, date lines, and unit captions on separate rows where printed separately. We placed shared headings in the first cell of their span. We joined wrapped body labels and omitted decorative leaders. Captions in a separate side panel, including Canada Malting’s scale in thousands, fall outside the cropped table. All targets retain their printed scale
- Both Canadian Institute of International Affairs schedules keep the English and French labels side by side. Walter M. Lowney prints separate detail and total columns for each year. Numbers embedded in descriptions and headings fall outside the targets
- Parentheses indicate printed negatives. Eleven dashes remain text placeholders. Blanks and dashes count as zero only in the [arithmetic checks](test_scans36.py). Every excerpt has a printed subtotal or result. Canada Malting’s income excerpt extends to ten rows of amounts to finish a tax subtotal
- United Steel contributes the comparative asset and liability schedules on separate pages. Its [income statement](https://archive.org/download/McGillLibrary-638222-50717/638222.pdf#page=10) uses asterisks and footnotes for losses, which the scorer cannot represent faithfully
- We checked image hashes, source URLs, and numeric sequences against earlier benchmark inputs. Each source page contains a single 200 dpi raster and no extractable text. All crops use Poppler at 160 dpi without enhancement

## Reproduce the inputs

From the repository root, use Python 3.13 and Poppler 26.12.0. Download the [16 original PDFs](#source-pdfs) under their six-digit filenames into `dist/scans36-reports/` (111 MB). We checked each PDF against its Internet Archive metadata, including copies retrieved directly from McGill. The manifest pins SHA-256 for each downloaded PDF, crop, and the complete reference set. Choose a new work directory for each build. These checks do not run the reader.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans36/test_scans36.py
  python3.13 -IBS Tests/PublicFilings/scans36/verify_sources.py \
    --sources dist/scans36-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans36-test --sources dist/scans36-reports --work dist/scans36-test
  (cd dist/scans36-test && shasum -a 256 -c LOCK.sha256)
)
```

With the earlier inputs available, add `--prior dist/benchmarks` to the test command. The check covers 4,850 earlier image hashes and 4,339 references with structured headers.

## Source PDFs

Page numbers count from the first PDF page. Some reports were catalogued under a later or parent name. We used the issuer printed on the financial statements.

| Report | Archive year | Pages |
| --- | ---: | --- |
| [MLW-Worthington Limited](https://archive.org/download/McGillLibrary-637289-42592/637289.pdf) | 1976 | 4, 6 |
| [Langley’s Limited](https://archive.org/download/McGillLibrary-632932-41461/632932.pdf) | 1953 | 9, 8 |
| [Finning Tractor & Equipment Company Limited](https://archive.org/download/McGillLibrary-637416-36296/637416.pdf) | 1980 | 12, 10 |
| [The Quaker Oats Company of Canada Limited](https://archive.org/download/McGillLibrary-630103-45344/630103.pdf) | 1981 | 8, 10 |
| [Canadian Institute of International Affairs](https://archive.org/download/McGillLibrary-630589-30811/630589.pdf) | 1991 | 23, 22 |
| [Canada Malting Co. Limited](https://archive.org/download/McGillLibrary-636187-29264/636187.pdf) | 1984 | 5, 4 |
| [International Power Company Limited](https://archive.org/download/McGillLibrary-635087-40318/635087.pdf) | 1960 | 10, 8 |
| [Crown Cork and Seal Company Limited](https://archive.org/download/McGillLibrary-636156-33763/636156.pdf) | 1960 | 6, 4 |
| [D.H. Howden & Co. Limited](https://archive.org/download/McGillLibrary-635584-39248/635584.pdf) | 1985 | 10, 9 |
| [Dale-Ross Holdings Limited](https://archive.org/download/McGillLibrary-638833-33928/638833.pdf) | 1965 | 9, 6 |
| [Prenor Group Ltd.](https://archive.org/download/McGillLibrary-639617-45257/639617.pdf) | 1984 | 7, 8 |
| [Bluesky Oil & Gas Ltd.](https://archive.org/download/McGillLibrary-631262-27320/631262.pdf) | 1982 | 17, 18 |
| [Walter M. Lowney Company Limited](https://archive.org/download/McGillLibrary-633170-51212/633170.pdf) | 1960 | 8, 9 |
| [United Steel Corporation Limited](https://archive.org/download/McGillLibrary-638222-50717/638222.pdf) | 1960 | 8, 9 |
| [Rockwell International of Canada Ltd.](https://archive.org/download/McGillLibrary-632488-46255/632488.pdf) | 1981 | 6, 4 |
| [Canadian Enterprise Development Corporation Limited](https://archive.org/download/McGillLibrary-636439-30428/636439.pdf) | 1981 | 9, 8 |
