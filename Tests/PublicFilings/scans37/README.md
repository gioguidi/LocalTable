# Historical Canadian paper scans, collection 37

The [reference grids](scans-test.json) cover **513 amounts in 259 rows** from 32 original paper scans. The 16 companies are new to this benchmark. All reports come from [McGill University’s Canadian corporate reports collection](https://archive.org/details/canadian-corporate-reports) and date from 1977 to 1993.

Each report contributes an earnings or operations statement and a separate financial position or funds statement. Compare results by company as well as by figure. Pages from the same company can share layouts. The set favors readable opening sections, and 31 of 32 excerpts have two amount columns. Only eight excerpts include negatives. Ivaco alone accounts for seven of the 21 negative amounts.

## Selection

We fixed the [sampling plan](selection.md) and [candidate list](order.txt) before transcription, continuing at [line 51 of collection 36](../scans36/order.txt#L51). We reached the sixteenth eligible company at line 37. Manifest indices start at zero.

| Lines in order.txt | Reason for exclusion |
| --- | --- |
| 6, 15 | Transportation commission or foundation, outside the company sample |
| 9, 22, 32, 34 | Original PDF exceeded 22 MB |
| 1, 2, 3, 5, 10, 13, 17, 19, 24, 26, 29, 30, 31, 35, 36 | Same or possibly related issuer, predecessor, or successor |

We screened company names, archive descriptions, and apparent affiliations across periods. For example, [Traders Group](https://archive.org/download/McGillLibrary-635959-49904/635959.pdf#page=20) included Guaranty Trust as a subsidiary. [Discovery West](https://archive.org/details/McGillLibrary-631982-34205) incorporated Midcon, and [United Asbestos](https://archive.org/details/McGillLibrary-635048-50450) merged with GM Resources. [Rangeco](https://archive.org/details/McGillLibrary-639018-45560) became Elan, already selected at line 25. We excluded [Hollinger](https://digital.library.mcgill.ca/images/hrcorpreports/pdfs/6/635869.pdf#page=11) for its historical ties to Labrador Mining, [Montreal Trust](https://web2.gov.mb.ca/laws/statutes/private/c06397.php) for its later acquisition by the Bank of Nova Scotia, and [Electrohome](https://crtc.gc.ca/eng/archive/1997/db97-527.htm) for its joint broadcasting interests with Baton. The screen cannot rule out every historical relationship.

## Reading the grids

- Every table preserves the comparative periods in order. Hyal’s operations include three years. Dominion-Scottish uses September 30 and Ontario Lottery uses March 31. Both print the dates in a separate panel outside the table
- Canadian Northstar, Elan, Sico, and Ivaco report in thousands. D. A. Stuart specifies U.S. currency. Figures keep the printed scale. Sintra and Ontario Lottery place the dollar symbols on their own header row
- DRG uses parallel English and French labels. Acklands and Ivaco separate some section headings from detail labels in another column. Wrapped labels occupy one cell. Spanning captions appear at the start of their span. We omit decorative leaders
- Parentheses indicate losses or deductions. Fourteen dashes remain text placeholders and count as zero only for subtotal checks. Numbers in explanatory labels, such as the investment costs in Canadian General’s statement, stay outside the amount columns
- We kept complete groups through printed totals or net results. Seven excerpts extend to ten or twelve rows of figures

## Verification

Two agents independently transcribed and compared all 513 amounts against the scans. They agreed on the figures and their placement. We used existing archive search text for navigation. Preparation used no new recognition or LocalTable results.

Each PDF matched the archive file metadata. Each selected page contains one 200 ppi scan and no extractable text. We rendered unenhanced crops at 160 dpi with Poppler. Two builds produced identical files. The [tests](test_scans37.py) check printed totals, periods, units, and the locked references. The [overlap checks](../archival/check_scans.py) compared 4,970 earlier image hashes and 4,459 earlier references. No crop hash or source URL matched. No equal-length sequence matched over 80% of nonzero values in order. No pair of grids shared two distinct rows with multiple nonzero magnitudes.

## Reproduce

From the repository root, use Python 3.13 and Poppler 26.12.0. Download the [16 PDFs](#source-pdfs) under their six-digit filenames into `dist/scans37-reports/` (169 MB). For a slow download, McGill also serves the originals under [its six-digit report path](https://digital.library.mcgill.ca/images/hrcorpreports/pdfs/6/637473.pdf). The source check enforces the same SHA-256 digest for either copy. Choose an unused build directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/scans37/test_scans37.py --sources dist/scans37-reports
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set scans37-test --sources dist/scans37-reports --work dist/scans37-test
  (cd dist/scans37-test && shasum -a 256 -c LOCK.sha256)
)
```

Omit `--sources` from the test command to run the reference checks without PDFs. Add `--prior dist/benchmarks` with the earlier input archive. The expected SHA-256 digest of `LOCK.sha256` is `d9dfc1aadda6637a94fea0bd57822826a450c3671a8e25e01987d7cb18de1d29`.

## Source PDFs

Page numbers start at the first page of each PDF and follow manifest order.

| Report | Archive year | Pages |
| --- | ---: | --- |
| [Canadian General Investments Limited](https://archive.org/download/McGillLibrary-637473-30712/637473.pdf) | 1988 | 7, 6 |
| [D. A. Stuart Oil Co., Limited](https://archive.org/download/McGillLibrary-633988-48988/633988.pdf) | 1984 | 6, 7 |
| [Bralorne Resources Limited](https://archive.org/download/McGillLibrary-637730-27440/637730.pdf) | 1981 | 30, 31 |
| [Canadian Northstar Corporation](https://archive.org/download/McGillLibrary-636806-31156/636806.pdf) | 1987 | 7, 6 |
| [AGF Management Limited](https://archive.org/download/McGillLibrary-631836-23986/631836.pdf) | 1983 | 10, 8 |
| [Rio Alto Exploration Ltd.](https://archive.org/download/McGillLibrary-634304-45869/634304.pdf) | 1982 | 17, 18 |
| [DRG Inc.](https://archive.org/download/McGillLibrary-637008-34814/637008.pdf) | 1981 | 12, 13 |
| [Sintra Ltd.](https://archive.org/download/McGillLibrary-635975-47950/635975.pdf) | 1983 | 10, 12 |
| [Dominion-Scottish Investments Limited](https://archive.org/download/McGillLibrary-636670-34760/636670.pdf) | 1982 | 5, 4 |
| [Acklands Limited](https://archive.org/download/McGillLibrary-636285-23944/636285.pdf) | 1987 | 12, 11 |
| [McGraw-Hill Ryerson Limited](https://archive.org/download/McGillLibrary-640386-42364/640386.pdf) | 1985 | 10, 8 |
| [Elan Energy, Inc.](https://archive.org/download/McGillLibrary-633799-35447/633799.pdf) | 1992 | 32, 31 |
| [Sico Inc.](https://archive.org/download/McGillLibrary-633230-47848/633230.pdf) | 1989 | 16, 18 |
| [Ontario Lottery Corporation](https://archive.org/download/McGillLibrary-634748-44657/634748.pdf) | 1977 | 20, 19 |
| [Hyal Pharmaceutical Corporation](https://archive.org/download/McGillLibrary-639850-39356/639850.pdf) | 1991 | 12, 11 |
| [Ivaco Inc.](https://archive.org/download/McGillLibrary-638248-40714/638248.pdf) | 1993 | 26, 25 |
