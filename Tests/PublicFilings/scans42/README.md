# Canadian paper scans, collection 42

[Eight schedules](scans-test.json) cover 95 amounts, one printed dash, and no negative amounts. Group results by **four source reports**. Each report supplies one crop with a statement title and a different schedule starting at the year headings. The pairs differ in content, so they cannot isolate the effect of titles. The two Bureau schedules occupy separate parts of the same page and repeat the same totals.

| Original McGill scan | PDF pages, title first | Columns and units |
|---|---|---|
| [Western Canada Lottery Corporation](https://archive.org/download/McGillLibrary-632714-51521/632714.pdf) | 16 income, 17 assets | 1992, 1991 in thousands of dollars |
| [Bureau of Municipal Research](https://archive.org/download/McGillLibrary-638592-28538/638592.pdf) | 18 revenue and expenditure | 1955, 1954 in dollars and cents |
| [Toronto Stock Exchange](https://archive.org/download/McGillLibrary-634607-49790/634607.pdf) | 42 income, 43 assets | 1981, 1980 in thousands of dollars |
| [Acrofund](https://archive.org/download/McGillLibrary-636291-23959/636291.pdf) | 4 assets, 5 income | 1982, 1981 in dollars |

## Selection and validation

The [candidate list](order.txt) draws unused reports from [collection 38](../scans38/order.txt) lines 8, 28, 30, 34, and 131, [39](../scans39/order.txt) lines 13, 18, 19, 46, and 122, and [37](../scans37/order.txt) lines 22, 32, and 34. We applied the [plan's](selection.md) preference for two-year schedules as a selection criterion before transcription. We used reports 1, 5, 9, and 10.

- Archive search text helped locate schedules. We could not locate two eligible schedules for candidates 2, 3, or 7. Candidate 4 presented three years under one heading
- We skipped candidates 6 and 8 for possible ties to previous issuers GBC Capital and A.G.F. Management. We stopped at four reports
- The archive lists Western Canada Lottery as a foundation. The report names the corporation and describes games shared with other lotteries on PDF page 19. Historical affiliations can be difficult to identify

Two readers independently transcribed the amounts without running OCR or seeing predictions. Rechecking Acrofund's 1981 column at 300 dpi resolved a faint final digit in 33,971 and a dash below it. The two readings then agreed on every amount and dash. Several 1955 thousands separators look like dots. References use commas and preserve the printed digits and cents, consistent with the 1954 column and both totals. Average costs in Acrofund's investment description stay in the label. Spanning headings start in their first column. Only the arithmetic checks treat the dash as zero.

All 20 arithmetic checks passed. The [archive checks](../archival/check_scans.py) found no overlap against 5,408 earlier images and 4,897 structured references. This small, selected sample emphasizes two-year schedules with printed totals.

## Reproduce

Save the four PDFs above under their six-digit filenames in `dist/scans42-reports`. Use Python 3.13 and Poppler 26.12.0 from the project root and a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans42/test_scans42.py --sources dist/scans42-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans42-test --sources dist/scans42-reports --work dist/scans42-test
  (cd dist/scans42-test && shasum -a 256 -c LOCK.sha256)
)
```

Omit `--sources` for manifest-only tests. Add `--prior dist/benchmarks` with the full earlier archive. Each of the seven pages contains a single 200 ppi scan without searchable text. Two unenhanced 160 dpi builds matched byte for byte. The SHA-256 digest of `LOCK.sha256` is `3883ac1352bc19b07c9383f357da3c60a322000f733ad5c685c949b0515227c1`.
